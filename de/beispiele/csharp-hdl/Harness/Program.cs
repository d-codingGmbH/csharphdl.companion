using System.Collections.Immutable;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using CSharpHDL;
using CSharpHDL.Generators;
using CSharpHDL.Model;
using CSharpHDL.Runtime;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Diagnostics;

if (args.Length != 2) throw new ArgumentException("Use Harness EXAMPLES_ROOT CASE_FILE.");
string root = Path.GetFullPath(args[0]);
using var document = JsonDocument.Parse(File.ReadAllText(args[1]));
var job = document.RootElement;
string relative = job.GetProperty("source").GetString()!;
string modelName = job.GetProperty("model").GetString()!;
string profile = job.GetProperty("profile").GetString()!;
string original = File.ReadAllText(Path.Combine(root, relative));
string widths = File.ReadAllText(Path.Combine(root, "csharp-hdl/Widths.cs"));
int checks = 0, scenarios = 0, compiled = 0;
var cache = new Dictionary<string,LoadedModel>();
foreach (var scenario in job.GetProperty("cases").EnumerateArray()) {
    string source = original;
    if (scenario.TryGetProperty("replace", out var replacements))
        foreach(var replacement in replacements.EnumerateObject()) {
            if(!source.Contains(replacement.Name,
                StringComparison.Ordinal))throw new InvalidOperationException(
                "Missing configuration token: "+replacement.Name);
            source=source.Replace(replacement.Name, replacement.Value.GetString(),
                StringComparison.Ordinal);
        }
    if (scenario.TryGetProperty("initial", out var initials))
        foreach (var initial in initials.EnumerateObject()) {
            string pattern = "\\[Initial\\(\"[01XZ]+\"\\)\\](?=\\s+public\\s+Register<[^;]+>\\s+"+Regex.Escape(
                initial.Name)+";)";
            if (Regex.Matches(source,
                pattern).Count != 1) throw new InvalidOperationException(
                "Missing unique source initialization: "+initial.Name);
            source = Regex.Replace(source, pattern,
                "[Initial(\""+initial.Value.GetString()+"\")]");
        }
    if (job.TryGetProperty("mutation", out var mutation)) {
        string from=mutation.GetProperty("from").GetString()!,to=mutation.GetProperty(
            "to").GetString()!;
        if(!source.Contains(from,
            StringComparison.Ordinal))throw new InvalidOperationException(
            "Mutation target absent");
        source=source.Replace(from, to, StringComparison.Ordinal);
    }
    string sourceHash=Convert.ToHexString(
        SHA256.HashData(Encoding.UTF8.GetBytes(source)));
    if(!cache.TryGetValue(sourceHash, out var loaded)) {
        var sources=new Dictionary<string,string>{{relative,source},{"csharp-hdl/Widths.cs",widths}};
        var parse=new CSharpParseOptions(LanguageVersion.CSharp14);
        var refs=((string)AppContext.GetData("TRUSTED_PLATFORM_ASSEMBLIES")!).Split(
            Path.PathSeparator)
            .Select(p=>MetadataReference.CreateFromFile(p)).Cast<MetadataReference>()
            .Append(
                MetadataReference.CreateFromFile(
                typeof(ModuleAttribute).Assembly.Location)).ToImmutableArray();
        var compilation=CSharpCompilation.Create("Book_"+Guid.NewGuid().ToString("N"),
            sources.Select(p=>CSharpSyntaxTree.ParseText(p.Value, parse, p.Key,
            Encoding.UTF8)), refs,
            new CSharpCompilationOptions(OutputKind.DynamicallyLinkedLibrary));
        GeneratorDriver driver=CSharpGeneratorDriver.Create(
            [new HardwareGenerator().AsSourceGenerator()], parseOptions:parse,
            optionsProvider:new Options(profile));
        driver.RunGeneratorsAndUpdateCompilation(compilation, out var output,
            out var diagnostics);
        var errors=diagnostics.Concat(output.GetDiagnostics()).Where(
            d=>d.Severity==DiagnosticSeverity.Error).ToArray();
        if(errors.Length!=0)throw new InvalidOperationException(string.Join("\n",
            errors.Select(d=>d.ToString())));
        using var image=new MemoryStream();var emit=output.Emit(image);
        if(!emit.Success)throw new InvalidOperationException(string.Join("\n",
            emit.Diagnostics));
        var assembly=Assembly.Load(image.ToArray());
        var catalog=(IReadOnlyList<ModelDescriptor>)assembly.GetType(
            "CSharpHDL.Generated.ModelCatalog", true)!
            .GetProperty("All",
                BindingFlags.Static|BindingFlags.NonPublic)!.GetValue(null)!;
        var descriptor=catalog.Single(d=>d.Name==modelName);
        var ir=CanonicalIr.Deserialize(descriptor.CanonicalIr);
        loaded=RuntimeLoader.Load(descriptor, ir.Sources.ToDictionary(f=>f.Path,
            f=>IrSourceFile.FromText(f.Path, sources[f.Path])),
            limits:profile=="m31-v1"?RuntimeLimits.ForM31():profile=="m30-v1"?RuntimeLimits.ForM30():RuntimeLimits.ForM17());
        cache.Add(sourceHash, loaded);compiled++;
    }
    IrStorage Cell(string key) {
        var cells=loaded.Model.Storage.Where(s=>s.Instance==loaded.Model.Root).ToArray();
        var matches=cells.Where(s=>s.Key.EndsWith("."+key,
            StringComparison.Ordinal)).ToArray();
        if(matches.Length!=1)throw new InvalidOperationException(
            "Unknown cell "+key+"; available: "+string.Join(", ",
            cells.Select(s=>s.Key)));
        return matches[0];
    }
    RuntimeValue Value(string key, string bits) {
        var type=Cell(key).Type;
        return type.Domain is IrDomain.StdLogic9 or IrDomain.Binary2 ? RuntimeValue.CreateM31(
            type, bits) : new(type, bits);
    }
    var seeds=new Dictionary<string,RuntimeValue>();
    foreach(var p in scenario.GetProperty("inputs").EnumerateObject())seeds.Add(
        Cell(p.Name).Id, Value(p.Name, p.Value.GetString()!));
    var events=new List<RuntimeInputEvent>();
    if(scenario.TryGetProperty("steps", out var steps))
        foreach(var step in steps.EnumerateArray())
            foreach(var p in step.GetProperty("set").EnumerateObject())
                events.Add(new RuntimeInputEvent("event-"+events.Count,
                    new((UInt128)step.GetProperty("time").GetInt32()), Cell(p.Name).Id,
                    Value(p.Name, p.Value.GetString()!)));
    using var session=loaded.CreateSession(events, seeds);
    void Compare(IReadOnlyList<RuntimeObservation> observations, JsonElement expected,
        RuntimePhase? phase=null) {
        var frame=observations.Last(
            o=>phase.HasValue ? o.Phase==phase.Value : o.Phase is RuntimePhase.StartupSettled or RuntimePhase.Settled);
        if(!frame.IsComplete)throw new InvalidOperationException(
            "Incomplete observation");
        foreach(var p in expected.EnumerateObject()) {
            string actual=frame.Samples.Single(
                s=>s.Storage.Id==Cell(p.Name).Id).Value.Bits;
            if(actual!=p.Value.GetString())throw new InvalidOperationException(
                $"BOOK_EXPECTATION_MISMATCH {job.GetProperty(
                "id").GetString()} case {scenarios} time {frame.Time}: {p.Name}: {actual}, expected {p.Value}");
            checks++;
        }
    }
    var start=session.Start();
    if(scenario.TryGetProperty("expect", out var startExpected))Compare(start,
        startExpected);
    if(scenario.TryGetProperty("steps", out steps))
        foreach(var step in steps.EnumerateArray()) {
            var observations=session.Advance();
            if(observations.Last().Time.Femtoseconds!=(UInt128)step.GetProperty(
                "time").GetInt32())throw new InvalidOperationException(
                "Unexpected timestamp");
            if(step.TryGetProperty("before", out var before))Compare(observations, before,
                RuntimePhase.PreCommit);
            if(step.TryGetProperty("expect",
                out var expected))Compare(observations, expected);
        }
    if(session.PendingEventCount!=0)throw new InvalidOperationException(
        "Unconsumed stimuli");
    session.Complete();if(!session.ReadResult().IsSuccessful)throw new InvalidOperationException(
        "Incomplete native execution");
    scenarios++;
}
Console.WriteLine(
    JsonSerializer.Serialize(
    new{schema="book.csharp-hdl.native-check.v1",id=job.GetProperty(
    "id").GetString(),profile,
    status="pass",scenarios,checks,compiledSourceConfigurations=compiled,currentSourceVerified=true,hdlInvocations=0,deviceActions=0}));

sealed class Options(string profile):AnalyzerConfigOptionsProvider {
    public override AnalyzerConfigOptions GlobalOptions=>new Values(profile);

    public override AnalyzerConfigOptions GetOptions(SyntaxTree tree)=>new Values(null);

    public override AnalyzerConfigOptions GetOptions(
        AdditionalText text)=>new Values(null);

    sealed class Values(string? profile):AnalyzerConfigOptions {
        public override bool TryGetValue(string key, out string value) {
            value=key=="build_property.CSharpHdlProfile"?profile!:null!;return value is not null;
        }
    }
}
