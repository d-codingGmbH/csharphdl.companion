using CSharpHDL.Model;
using CSharpHDL.Runtime;
using System.Text.Json;

string Read(string name) =>
    File.ReadAllText(Path.Combine(AppContext.BaseDirectory, name));

var inputs = new Dictionary<string, IrSourceFile> {
    ["Hardware.cs"] = IrSourceFile.FromText("Hardware.cs", Read("Hardware.cs"))
};
var model = CSharpHDL.Generated.ModelCatalog.All.Single();
var design = RuntimeLoader.Load(model, inputs);
var ports = design.Model.Storage.Where(p =>
    p.Instance == design.Model.Root &&
    p.Kind is IrStorageKind.Input or IrStorageKind.Output).ToArray();
var tests = JsonSerializer.Deserialize<Dictionary<string, string>[]>(
    Read("cases.json"))!;
if (tests.Length < 2) throw new InvalidDataException("Missing cases");
var pins = ports.Where(p => p.Kind == IrStorageKind.Input)
    .ToDictionary(p => p.Key.Split('.').Last());
var outputs = ports.Where(p => p.Kind == IrStorageKind.Output)
    .ToDictionary(p => p.Key.Split('.').Last());
if (outputs.Count == 0) throw new InvalidDataException("No outputs");
var seeds = pins.ToDictionary(p => p.Value.Id,
    p => new RuntimeValue(p.Value.Type, tests[0][p.Key]));
using var run = design.CreateSession(inputSeeds: seeds);
for (int i = 0; i < tests.Length; ++i) {
    var row = tests[i];
    if (row.Count != pins.Count + outputs.Count)
        throw new InvalidDataException($"Row {i} has unexpected columns");
    if (i > 0) {
        var time = new RuntimeTime((UInt128)(i * 10000000));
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
        Console.WriteLine($"{i,2} {name,-12} {actual}");
    }
}
run.Complete();
Console.WriteLine($"PASS {tests.Length}");
