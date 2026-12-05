using System.Collections.Immutable;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using CSharpHDL;
using CSharpHDL.Generators;
using CSharpHDL.Model;
using CSharpHDL.Runtime;
using CSharpHDL.Verilog;
using CSharpHDL.Vhdl;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Diagnostics;

namespace Book.Practice;

// Book helper, not an additional SDK API. Description methods are never run.
public sealed class Design {
    public LoadedModel Loaded { get; }
    public IReadOnlyDictionary<string,string> Sources { get; }
    private readonly string profileName;

    private Design(LoadedModel loaded, Dictionary<string,string> sources,
        string profile) { Loaded = loaded; Sources = sources; profileName = profile; }

    public static Design Compile(string examplesRoot, JsonElement job) {
        var sources = job.GetProperty("sources").EnumerateArray().Select(
            x => x.GetString()!)
            .ToDictionary(p => p, p => File.ReadAllText(Path.Combine(examplesRoot, p)));
        if (job.TryGetProperty("replacements", out var replacements))
            foreach (var file in replacements.EnumerateObject())
                foreach (var change in file.Value.EnumerateObject()) {
                    if (!sources[file.Name].Contains(change.Name,
                        StringComparison.Ordinal))
                        throw new ArgumentException("Source configuration token missing");
                    sources[file.Name] = sources[file.Name].Replace(change.Name,
                        change.Value.GetString(), StringComparison.Ordinal);
                }
        var parse = new CSharpParseOptions(LanguageVersion.CSharp14);
        var references = ((string)AppContext.GetData(
            "TRUSTED_PLATFORM_ASSEMBLIES")!).Split(Path.PathSeparator)
            .Select(p => MetadataReference.CreateFromFile(p)).Cast<MetadataReference>()
            .Append(
                MetadataReference.CreateFromFile(
                typeof(ModuleAttribute).Assembly.Location)).ToImmutableArray();
        var compilation = CSharpCompilation.Create(
            "BookPractice_" + Guid.NewGuid().ToString("N"),
            sources.Select(s => CSharpSyntaxTree.ParseText(s.Value, parse, s.Key,
            Encoding.UTF8)), references,
            new CSharpCompilationOptions(OutputKind.DynamicallyLinkedLibrary));
        string profile = job.TryGetProperty("profile",
            out var selected) ? selected.GetString()! : "m17-v1";
        GeneratorDriver driver = CSharpGeneratorDriver.Create(
            [new HardwareGenerator().AsSourceGenerator()], parseOptions: parse,
            optionsProvider: new Profile(profile));
        driver.RunGeneratorsAndUpdateCompilation(compilation, out var output,
            out var diagnostics);
        var errors = diagnostics.Concat(output.GetDiagnostics()).Where(
            d => d.Severity == DiagnosticSeverity.Error).ToArray();
        if (errors.Length != 0) throw new InvalidOperationException(string.Join("\n",
            errors.Select(x => x.ToString())));
        using var bytes = new MemoryStream();
        var emitted = output.Emit(bytes);
        if (!emitted.Success) throw new InvalidOperationException(string.Join("\n",
            emitted.Diagnostics));
        var assembly = Assembly.Load(bytes.ToArray());
        var catalog = (IReadOnlyList<ModelDescriptor>)assembly.GetType(
            "CSharpHDL.Generated.ModelCatalog", true)!
            .GetProperty("All",
                BindingFlags.Static | BindingFlags.NonPublic)!.GetValue(null)!;
        var descriptor = catalog.Single(
            x => x.Name == job.GetProperty("model").GetString());
        var model = CanonicalIr.Deserialize(descriptor.CanonicalIr);
        var loaded = RuntimeLoader.Load(descriptor,
            model.Sources.ToDictionary(f => f.Path, f => IrSourceFile.FromText(f.Path,
            sources[f.Path])), RuntimeLimits.ForM17());
        return new(loaded, sources, profile);
    }

    public IrStorage Cell(string name) => Loaded.Model.Storage.Single(
        s => s.Instance == Loaded.Model.Root && s.Key.Split('.').Last() == name);

    public RuntimeValue Value(string name, ulong value) {
        var type = Cell(name).Type;
        if (type.Width < 64 && value >= (1UL << type.Width)) throw new ArgumentOutOfRangeException(
            nameof(value));
        return new(type, Convert.ToString((long)value, 2).PadLeft(type.Width, '0'));
    }

    public object Identity() => new { modelHash = Loaded.ContentHash,
        sourceHashes = Sources.ToDictionary(s => s.Key,
            s => Hash(s.Value)), profile = profileName,
        instances = Loaded.Model.Instances.Count, registers = Loaded.Model.Storage.Count(
            s => s.Kind == IrStorageKind.Register) };

    public static string Hash(string value) => Convert.ToHexString(
        SHA256.HashData(Encoding.UTF8.GetBytes(value))).ToLowerInvariant();

    public void Export(string directory) {
        Directory.CreateDirectory(directory);
        var current = Loaded.Model.Sources.ToDictionary(f => f.Path,
            f => IrSourceFile.FromText(f.Path, Sources[f.Path]));
        bool reset = IrProfile.IsAsyncRegisterReset(Loaded.Model.Profile);
        bool fixedPoint = IrProfile.IsFixedPoint(Loaded.Model.Profile);
        var vr = reset ? VerilogWire.CreateAsyncRegisterResetRequest(Loaded.Model,
            Loaded.ContentHash)
            : fixedPoint ? VerilogWire.CreateFixedPointRequest(Loaded.Model,
                Loaded.ContentHash) : VerilogNativeWire.Request(Loaded.Model);
        var va = reset ? new VerilogAdmission().AdmitAsyncRegisterReset(Loaded.Model,
            current, vr)
            : fixedPoint ? new VerilogAdmission().AdmitFixedPoint(Loaded.Model, current,
                vr) : new VerilogAdmission().AdmitM17(Loaded.Model, current, vr);
        var ve = reset ? new VerilogEmitter().EmitAsyncRegisterReset(va, vr)
            : fixedPoint ? new VerilogEmitter().EmitFixedPoint(va,
                vr) : new VerilogEmitter().EmitM17(va, vr);
        var hr = reset ? VhdlWire.CreateAsyncRegisterResetRequest(Loaded.Model,
            Loaded.ContentHash)
            : fixedPoint ? VhdlWire.CreateFixedPointRequest(Loaded.Model,
                Loaded.ContentHash) : VhdlNativeWire.Request(Loaded.Model);
        var ha = reset ? new VhdlAdmission().AdmitAsyncRegisterReset(Loaded.Model,
            current, hr)
            : fixedPoint ? new VhdlAdmission().AdmitFixedPoint(Loaded.Model, current,
                hr) : new VhdlAdmission().AdmitM17(Loaded.Model, current, hr);
        var he = reset ? new VhdlEmitter().EmitAsyncRegisterReset(ha, hr)
            : fixedPoint ? new VhdlEmitter().EmitFixedPoint(ha,
                hr) : new VhdlEmitter().EmitM17(ha, hr);
        foreach (var file in ve.Files) Save(Path.Combine(directory, "verilog", file.Path),
            file.GetBytes());
        foreach (var file in he.Files) Save(Path.Combine(directory, "vhdl", file.Path),
            file.GetBytes());
        Save(Path.Combine(directory, "model.xml"),
            Encoding.UTF8.GetBytes(CanonicalIr.Serialize(Loaded.Model)));
        var ports = Loaded.Model.Storage.Where(
            s => s.Instance == Loaded.Model.Root && s.Kind is IrStorageKind.Input or IrStorageKind.Output).ToArray();
        var data = new { identity = Identity(), verilog = new { top = va.Plan.ModuleName, files = ve.Files.Select(
            f => new { path = f.Path, sha256 = f.Hash }), map = ve.Map.Identity },
            vhdl = new { top = ha.Plan.EntityName, files = he.Files.Select(
                f => new { path = f.Path, sha256 = f.Hash }), map = he.Map.Identity },
            ports = ports.ToDictionary(s => s.Key.Split('.').Last(),
                s => new { width = s.Type.Width, input = s.Kind == IrStorageKind.Input,
                verilog = va.Plan.Storage[s.Id].Name, vhdl = ha.Plan.Storage[s.Id].Name }) };
        File.WriteAllText(Path.Combine(directory, "export.json"),
            JsonSerializer.Serialize(data,
            new JsonSerializerOptions { WriteIndented = true }));
    }

    static void Save(string path,
        byte[] data) { Directory.CreateDirectory(
        Path.GetDirectoryName(path)!); File.WriteAllBytes(path, data); }

    sealed class Profile(string profile) : AnalyzerConfigOptionsProvider {
        public override AnalyzerConfigOptions GlobalOptions => new Values(profile);

        public override AnalyzerConfigOptions GetOptions(
            SyntaxTree tree) => new Values(profile);

        public override AnalyzerConfigOptions GetOptions(
            AdditionalText text) => new Values(profile);

        sealed class Values(
            string profile) : AnalyzerConfigOptions { public override bool TryGetValue(
            string key,
            out string value) { value = key == "build_property.CSharpHdlProfile" ? profile : null!; return value is not null; } }
    }
}
