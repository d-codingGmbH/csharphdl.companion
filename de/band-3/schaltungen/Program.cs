using CSharpHDL.Verilog;
using CSharpHDL.Vhdl;
using CSharpHDL.Model;
using CSharpHDL.Runtime;
using System.IO.Compression;
using System.Text.Json;

var folder = AppContext.BaseDirectory;
var model = CSharpHDL.Generated.ModelCatalog.All.Single();
var sources = Directory.GetFiles(folder, "*.cs").ToDictionary(
    path => Path.GetFileName(path),
    path => IrSourceFile.FromText(Path.GetFileName(path), File.ReadAllText(path)));
var design = RuntimeLoader.Load(model, sources);
var ports = design.Model.Storage.Where(p => p.Instance == design.Model.Root &&
    p.Kind is IrStorageKind.Input or IrStorageKind.Output).ToArray();
var pins = ports.Where(p => p.Kind == IrStorageKind.Input)
    .ToDictionary(p => p.Key.Split('.').Last());
var outputs = ports.Where(p => p.Kind == IrStorageKind.Output)
    .ToDictionary(p => p.Key.Split('.').Last());

bool export = args.Length == 2 && args[0] == "--export";
if (!export && (args.Length > 1 || args.FirstOrDefault() == "--export"))
    throw new ArgumentException("Expected a vector file or --export NEW_DIRECTORY");
var path = args.Length == 1 ? args[0] : Path.Combine(folder, "cases.json.gz");
using var input = File.OpenRead(path);
using Stream stream = path.EndsWith(".gz")
    ? new GZipStream(input, CompressionMode.Decompress) : input;
var tests = JsonSerializer.Deserialize<Dictionary<string, string>[]>(stream)!;
if (outputs.Count == 0 || tests.Length < 2)
    throw new InvalidDataException("Missing outputs or vectors");

var seeds = pins.ToDictionary(p => p.Value.Id,
    p => new RuntimeValue(p.Value.Type, tests[0][p.Key]));
using var run = design.CreateSession(inputSeeds: seeds);
for (int i = 0; i < tests.Length; ++i) {
    var row = tests[i];
    if (row.Count != pins.Count + outputs.Count)
        throw new InvalidDataException($"Row {i} has unexpected columns");
    if (i > 0) {
        var time = new RuntimeTime((UInt128)i * 5000000);
        run.ScheduleFuture(pins.Select(p => new RuntimeInputEvent(
            $"{i}-{p.Key}", time, p.Value.Id,
            new RuntimeValue(p.Value.Type, row[p.Key]))));
    }
    var frame = i == 0
        ? run.Start().Single(f => f.Phase == RuntimePhase.StartupSettled)
        : run.Advance().Single(f => f.Phase == RuntimePhase.Settled);
    if (!frame.IsComplete) throw new InvalidDataException($"Incomplete row {i}");
    foreach (var (name, port) in outputs) {
        var actual = frame.Samples.Single(s => s.Storage.Id == port.Id).Value.Bits;
        if (row[name] != actual)
            throw new InvalidDataException(
                $"Row {i}, {name} expected {row[name]}, got {actual}");
    }
}
run.Complete();
Console.WriteLine($"PASS {sources.Keys.Single(n => n != "Widths.cs")} {tests.Length}");

if (export) {
    var root = args[1];
    if (Directory.Exists(root)) throw new IOException("Choose a new directory");
    var ir = CanonicalIr.Deserialize(model.CanonicalIr);
    var vr = VerilogNativeWire.Request(ir);
    var va = new VerilogAdmission().AdmitM17(ir, sources, vr);
    var ve = new VerilogEmitter().EmitM17(va, vr);
    var hr = VhdlNativeWire.Request(ir);
    var ha = new VhdlAdmission().AdmitM17(ir, sources, hr);
    var he = new VhdlEmitter().EmitM17(ha, hr);


    void Save(string language, string name, byte[] data) {
        var path = Path.Combine(root, language, name);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllBytes(path, data);
    }

    foreach (var file in ve.Files)
        Save("verilog", file.Path, file.GetBytes());
    foreach (var file in he.Files)
        Save("vhdl", file.Path, file.GetBytes());
    var meta = new {
        identity = new { modelHash = design.ContentHash, profile = ir.Profile.Id },
        verilog = new {
            top = va.Plan.ModuleName,
            files = ve.Files.Select(f => new { path = f.Path, sha256 = f.Hash })
        },
        vhdl = new {
            top = ha.Plan.EntityName,
            files = he.Files.Select(f => new { path = f.Path, sha256 = f.Hash })
        },
        ports = ports.ToDictionary(s => s.Key.Split('.').Last(), s => new {
            width = s.Type.Width,
            input = s.Kind == IrStorageKind.Input,
            verilog = va.Plan.Storage[s.Id].Name,
            vhdl = ha.Plan.Storage[s.Id].Name
        })
    };
    File.WriteAllText(Path.Combine(root, "export.json"), JsonSerializer.Serialize(meta));
}
