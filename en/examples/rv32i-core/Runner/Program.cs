using System.Collections.Immutable;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using CSharpHDL;
using CSharpHDL.Generators;
using CSharpHDL.Model;
using CSharpHDL.Runtime;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Diagnostics;

// Native transport only. The independent Python process interprets instructions.
try {
    if (args.Length is < 1 or > 2) throw new ArgumentException(
        "Runner EXAMPLES_ROOT [MUTATION_JSON]");
    string root = Path.GetFullPath(args[0]);
    var paths = JsonSerializer.Deserialize<string[]>(File.ReadAllText(Path.Combine(root,
        "rv32i-core/sources.json")))!;
    var sources = paths.ToDictionary(p => p,
        p => File.ReadAllText(Path.Combine(root, p)));
    if (args.Length == 2) {
        using var doc = JsonDocument.Parse(File.ReadAllText(args[1]));
        var mutation = doc.RootElement;
        if (mutation.TryGetProperty("subset", out var subset)) {
            var selected = subset.EnumerateArray().Select(p=>p.GetString()!).ToHashSet();
            if (selected.Any(p=>!sources.ContainsKey(p))) throw new ArgumentException(
                "Unknown source subset");
            sources=sources.Where(p=>selected.Contains(p.Key)).ToDictionary(p=>p.Key,
                p=>p.Value);
        }
        if (mutation.TryGetProperty("path", out _)) {
        string path = mutation.GetProperty("path").GetString()!;
        string from = mutation.GetProperty("from").GetString()!;
        if (!sources.ContainsKey(path) || sources[path].Split(from).Length != 2)
            throw new ArgumentException(
                "Mutation must match exactly one actual source region");
        sources[path] = sources[path].Replace(from,
            mutation.GetProperty("to").GetString(), StringComparison.Ordinal);
        }
    }
    var parse = new CSharpParseOptions(LanguageVersion.CSharp14);
    var references = ((string)AppContext.GetData("TRUSTED_PLATFORM_ASSEMBLIES")!).Split(
        Path.PathSeparator)
        .Select(p => MetadataReference.CreateFromFile(p)).Cast<MetadataReference>()
        .Append(
            MetadataReference.CreateFromFile(
            typeof(ModuleAttribute).Assembly.Location)).ToImmutableArray();
    var compilation = CSharpCompilation.Create("BookCore_"+Guid.NewGuid().ToString("N"),
        sources.Select(s => CSharpSyntaxTree.ParseText(s.Value, parse, s.Key,
        Encoding.UTF8)), references,
        new CSharpCompilationOptions(OutputKind.DynamicallyLinkedLibrary));
    GeneratorDriver driver = CSharpGeneratorDriver.Create(
        [new HardwareGenerator().AsSourceGenerator()], parseOptions:parse,
        optionsProvider:new Profile());
    driver.RunGeneratorsAndUpdateCompilation(compilation, out var generated,
        out var diagnostics);
    var errors = diagnostics.Concat(generated.GetDiagnostics()).Where(
        d => d.Severity==DiagnosticSeverity.Error).ToArray();
    if (errors.Length!=0) throw new InvalidOperationException(string.Join("\n",
        errors.Select(d => d.ToString())));
    using var output = new MemoryStream();
    var emitted = generated.Emit(output);
    if (!emitted.Success) throw new InvalidOperationException(string.Join("\n",
        emitted.Diagnostics));
    var assembly = Assembly.Load(output.ToArray());
    var catalog = (IReadOnlyList<ModelDescriptor>)assembly.GetType(
        "CSharpHDL.Generated.ModelCatalog", true)!
        .GetProperty("All", BindingFlags.Static|BindingFlags.NonPublic)!.GetValue(null)!;
    var loaded = new Dictionary<string,LoadedModel>();
    LoadedModel Load(string name) {
        if (loaded.TryGetValue(name, out var existing)) return existing;
        var descriptor = catalog.Single(d => d.Name==name);
        var ir = CanonicalIr.Deserialize(descriptor.CanonicalIr);
        var model = RuntimeLoader.Load(descriptor, ir.Sources.ToDictionary(f => f.Path,
            f => IrSourceFile.FromText(f.Path, sources[f.Path])), RuntimeLimits.ForM17());
        loaded.Add(name, model);return model;
    }
    Emit(new {type="ready",profile="m17-v1",models=catalog.Select(d=>d.Name),
        sourceHashes=sources.ToDictionary(p=>p.Key,
            p=>Convert.ToHexString(
            SHA256.HashData(Encoding.UTF8.GetBytes(p.Value))).ToLowerInvariant())});
    RuntimeSession? session=null;
    LoadedModel? active=null;
    Dictionary<string,IrStorage> cells=[];
    int ordinal=0;
    IrStorage Input(string name) {
        if (!cells.TryGetValue(name, out var cell)||cell.Kind!=IrStorageKind.Input)
            throw new ArgumentException("Not a root input: "+name);
        return cell;
    }
    object Frame(RuntimeObservation frame) {
        var samples=frame.Samples.ToDictionary(s=>s.Storage.Id, s=>s.Value.Bits);
        var values=cells.Where(p=>p.Value.Kind==IrStorageKind.Output).ToDictionary(
            p=>p.Key, p=>samples[p.Value.Id]);
        var registers=Enumerable.Range(0,
            32).Select(
            i=>active!.Model.Storage.SingleOrDefault(
            s=>s.Kind==IrStorageKind.Register&&s.Key.EndsWith(".Words["+i+"]",
            StringComparison.Ordinal)))
            .Where(s=>s is not null).Select(s=>samples[s!.Id]).ToArray();
        return new {values,registers,complete=frame.IsComplete,sourceMode=frame.Identity.SourceMode.ToString(),time=frame.Time.Femtoseconds.ToString()};
    }
    for (string? line;(line=Console.ReadLine()) is not null;) {
        using var doc=JsonDocument.Parse(line);var command=doc.RootElement;
        switch (command.GetProperty("command").GetString()) {
            case "start":
                session?.Dispose();active=Load(command.GetProperty("model").GetString()!);
                cells=active.Model.Storage.Where(
                    s=>s.Instance==active.Model.Root).ToDictionary(
                    s=>s.Key.Split('.').Last());
                var seeds=new Dictionary<string,RuntimeValue>();
                foreach(var input in command.GetProperty(
                    "inputs").EnumerateObject()) {var cell=Input(input.Name);seeds.Add(
                    cell.Id, new RuntimeValue(cell.Type, input.Value.GetString()!));}
                session=active.CreateSession(inputSeeds:seeds);
                Emit(
                    new {type="start",post=Frame(
                    session.Start().Last(
                    o=>o.Phase==RuntimePhase.StartupSettled))});break;
            case "step":
                if(session is null)throw new InvalidOperationException(
                    "No active native session");
                var time=new RuntimeTime(session.CurrentTime.Femtoseconds+5_000_000);
                var events=command.GetProperty("inputs").EnumerateObject().Select(
                    input=> {var cell=Input(input.Name);return new RuntimeInputEvent(
                    "input-"+(ordinal++), time, cell.Id, new RuntimeValue(cell.Type,
                    input.Value.GetString()!));}).ToArray();
                session.ScheduleFuture(events);var frames=session.Advance();
                var before=frames.LastOrDefault(o=>o.Phase==RuntimePhase.PreCommit);
                Emit(
                    new {type="step",pre=before is null?null:Frame(before),post=Frame(
                    frames.Last(o=>o.Phase==RuntimePhase.Settled))});break;
            case "finish":
                if(session is null||session.PendingEventCount!=0)throw new InvalidOperationException(
                    "Unconsumed native events");
                session.Complete();if(!session.ReadResult().IsSuccessful)throw new InvalidOperationException(
                    "Native session did not complete successfully");
                Emit(
                    new {type="finished",success=true});session.Dispose();session=null;break;
            case "quit":session?.Dispose();return;
            default:throw new ArgumentException("Unknown runner command");
        }
    }
    session?.Dispose();
} catch(Exception error){Emit(
    new {type="error",message=error.Message});Environment.ExitCode=1;}
static void Emit(object value)=>Console.WriteLine(JsonSerializer.Serialize(value));
sealed class Profile:AnalyzerConfigOptionsProvider {
    public override AnalyzerConfigOptions GlobalOptions=>new Values();

    public override AnalyzerConfigOptions GetOptions(SyntaxTree tree)=>new Values();

    public override AnalyzerConfigOptions GetOptions(AdditionalText text)=>new Values();

    sealed class Values:AnalyzerConfigOptions {public override bool TryGetValue(
        string key,
        out string value){value=key=="build_property.CSharpHdlProfile"?"m17-v1":null!;return value is not null;}}
}
