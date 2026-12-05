using System.Text.Json;
using Book.Practice;
using CSharpHDL.Runtime;

if (args.Length == 3 && args[0] == "boundary") {
    Boundary.Run(Path.GetFullPath(args[1]), args[2]);
    return;
}
if (args.Length != 1) throw new ArgumentException("Expected lab work directory");
var root = Path.GetFullPath(args[0]);
using var job = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "job.json")));
var design = Design.Compile(root, job.RootElement);
design.Export(Path.Combine(root, "export"));
var seeds = new[] { "Clock", "Reset", "Put", "Take", "Data" }.ToDictionary(
    name => design.Cell(name).Id, name => design.Value(name, 0));
using var session = design.Loaded.CreateSession([], seeds);
session.Start();
ulong time = 0;
foreach (var row in job.RootElement.GetProperty("rows").EnumerateArray()) {
    var inputs = new[] { "Reset", "Put", "Take", "Data" }.Select(
        name => (name, row.GetProperty(name).GetUInt64())).ToArray();
    Drive(inputs);
    var edge = Drive([("Clock", 1)]);
    foreach (var name in new[] { "Count", "Result" }) {
        if (!row.TryGetProperty(name, out var wanted)) continue;
        var bits = edge.Samples.Single(
            s => s.Storage.Id == design.Cell(name).Id).Value.Bits;
        var expected = Convert.ToString(wanted.GetInt64(), 2).PadLeft(bits.Length, '0');
        if (bits != expected) {
            Console.Error.WriteLine(
                $"{name} at {time} fs: expected {expected}, observed {bits}");
            Environment.ExitCode = 2;
            return;
        }
    }
    Drive([("Clock", 0)]);
}
session.Complete();
if (!session.ReadResult().IsSuccessful) throw new InvalidOperationException(
    "Native simulation failed");

RuntimeObservation Drive((string name, ulong value)[] inputs) {
    time += 1_000_000;
    var events = inputs.Select(p => new RuntimeInputEvent($"{time}-{p.name}",
        new RuntimeTime(time), design.Cell(p.name).Id, design.Value(p.name,
        p.value))).ToArray();
    session.ScheduleFuture(events);
    var frame = session.Advance().Last(o => o.Phase == RuntimePhase.Settled);
    if (!frame.IsComplete || frame.Time.Femtoseconds != time) throw new InvalidDataException(
        "Incomplete frame");
    return frame;
}
