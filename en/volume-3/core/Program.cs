using System.Security.Cryptography;
using System.Text.Json;
using CSharpHDL.Architecture;
using CSharpHDL.Compiler;
using CSharpHDL.Model;
using CSharpHDL.Runtime;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

if (args.Length != 2) throw new ArgumentException("Exchange cases.json output-directory");
var cases = JsonSerializer.Deserialize<Case[]>(File.ReadAllText(args[0]))!;
var references = ((string)AppContext.GetData("TRUSTED_PLATFORM_ASSEMBLIES")!)
    .Split(Path.PathSeparator).Select(path => MetadataReference.CreateFromFile(path)).ToArray();
var designs = cases.Select(item => Load(item.Sources)).ToArray();
for (int i = 0; i < cases.Length; ++i) {
    var item = cases[i];
    if (item.Name is not ("LP-02" or "LP-02-A" or "LP-02-B" or "LP-02-C"))
        throw new InvalidDataException("Unknown controller");
    var design = designs[i];
    var plan = Plan(design, item.Decode, item.Pause);
    var trace = new ArchitectureTrace(item.ProgramId, [.. item.Events]);

    var exchange = ArchitectureExchange.Bind(design, plan, trace);
    var bytes = exchange.Write();
    var digest = Convert.ToHexStringLower(SHA256.HashData(bytes));
    var snapshot = ArchitectureExchange.ReadFrozen(bytes, digest);
    var current = ArchitectureExchange.Read(bytes, design);

    bool frozen = bytes.SequenceEqual(snapshot.Write());
    bool verified = bytes.SequenceEqual(current.Write());
    if (!verified || !frozen || !exchange.Unknowns.IsEmpty)
        throw new InvalidDataException("Incomplete exchange or round-trip mismatch");

    foreach (var other in designs.Where(other => other.ContentHash != design.ContentHash)) {
        Reject("StaleBinding", () => ArchitectureExchange.Read(bytes, other));
    }
    Reject("ArchiveMismatch", () => ArchitectureExchange.ReadFrozen(bytes, new string('0', 64)));
    Reject("EventOrder", () => ArchitectureExchange.Bind(design, plan,
        trace with { Events = [.. trace.Events.Reverse()] }));
    var report = new {
        nodes = exchange.Graph.Nodes.Count,
        edges = exchange.Graph.Edges.Length,
        events = exchange.Trace.Events.Length,
        unknowns = exchange.Unknowns.Length,
        modelSha256 = design.ContentHash,
        exchangeSha256 = digest,
        current = verified, frozen,
    };
    File.WriteAllBytes(Path.Combine(args[1], item.Name + ".json"), bytes);
    Console.WriteLine(JsonSerializer.Serialize(report));
}

LoadedModel Load(Dictionary<string, string> sources) {
    var parse = new CSharpParseOptions(LanguageVersion.CSharp14);
    var trees = sources.Select(p => CSharpSyntaxTree.ParseText(p.Value, parse, p.Key));
    var compilation = CSharpCompilation.Create("Book", trees, references,
        new CSharpCompilationOptions(OutputKind.DynamicallyLinkedLibrary));
    var result = CompilationFrontend.Analyze(compilation,
        new ElaborationOptions(profile: IrProfile.M17.Id));
    if (!result.Success)
        throw new InvalidDataException(string.Join("\n", result.Findings.Select(f => f.Message)
            .Concat(compilation.GetDiagnostics().Where(d => d.Severity == DiagnosticSeverity.Error)
                .Select(d => d.ToString()))));
    var model = result.Models.Single(m => m.Name == "Book.LP02.Hardware").Model;
    var ir = CanonicalIr.Serialize(model);
    var catalog = model.Sources.ToDictionary(f => f.Path,
        f => IrSourceFile.FromText(f.Path, sources[f.Path]));
    return RuntimeLoader.LoadCanonical(ir, IrIdentity.Hash(ir), catalog, RuntimeLimits.ForM17());
}

static string Port(LoadedModel design, string key) =>
    design.Model.Storage.Single(s => s.Instance == design.Model.Root &&
        s.Key.EndsWith("." + key, StringComparison.Ordinal)).Id;

static ArchitecturePlan Plan(LoadedModel design, int decode, int pause) {
    // Offsets start at execute. Reserve through the next fetch and decode.
    int simple = 3 + decode;
    int memory = simple + 1 + pause;
    int finish = 2 + pause;
    return new([
        new("compute", Port(design, "RetireData"), "compute", 0, 1, 1, simple,
            "core", simple),
        new("branch", Port(design, "RetireNextPC"), "branch", 0, 1, 1, simple,
            "core", simple, Commit: 1),
        new("load", Port(design, "BusReadData"), "load", 0, finish, finish, memory,
            "core", memory, VariableResponse: true),
        new("store", Port(design, "BusWriteData"), "store", 0, 1, finish, memory,
            "core", memory, Commit: 1, VariableResponse: true)
    ], [new("core", 1)], []);
}

static void Reject(string expected, Action test) {
    try {
        test();
    } catch (ArchitectureException error) when (error.Code == expected) {
        return;
    }
    throw new InvalidDataException("Missing rejection: " + expected);
}


record Case(string Name, int Decode, int Pause, Dictionary<string, string> Sources,
    TransactionEvent[] Events, string ProgramId = "EX-128");
