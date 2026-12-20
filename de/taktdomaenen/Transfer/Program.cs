using CSharpHDL.Architecture;
using CSharpHDL.Model;
using CSharpHDL.Runtime;
using System.Security.Cryptography;

const string file = "Hardware.cs";
var source = File.ReadAllText(Path.Combine(AppContext.BaseDirectory, file));
var files = new Dictionary<string, IrSourceFile> {
    [file] = IrSourceFile.FromText(file, source)
};
var design = RuntimeLoader.Load(CSharpHDL.Generated.ModelCatalog.All.Single(),
    files, RuntimeLimits.ForM30());

string Id(string name) => design.Model.Storage.Single(p =>
    p.Key.EndsWith("." + name, StringComparison.Ordinal)).Id;

ClockTiming Timing(string pin, int period, int phase) {
    var d = design.ClockDomains.Single(c => c.ClockId == Id(pin));
    return new(d.Id, d.ClockId, d.ResetRequestId, d.ReleaseRegisters.Count,
        period, phase, phase, []);
}

// Launch one block at 160 ns. A fixed 1 ns origin leaves room for the seed.
void CheckSample(int phase, int expected) {
    var pins = design.Model.Storage.Where(p =>
        p.Instance == design.Model.Root && p.Kind == IrStorageKind.Input)
        .ToDictionary(p => p.Key.Split('.').Last());
    var values = new Dictionary<string, string> {
        ["Fast"] = "0", ["Slow"] = "0", ["Clear"] = "1",
        ["Block"] = "0111", ["Offer"] = "0", ["Finish"] = "1"
    };
    var seeds = pins.ToDictionary(p => p.Value.Id,
        p => new RuntimeValue(p.Value.Type, values[p.Key]));
    using var run = design.CreateSession(inputSeeds: seeds);
    run.Start();
    var report = Id("Report");
    int first = -1;
    for (int t = 0; t <= 320; t += 5) {
        values["Fast"] = t % 10 == 0 ? "1" : "0";
        values["Slow"] = t >= phase && (t - phase) % 40 < 20 ? "1" : "0";
        values["Clear"] = t < 55 ? "1" : "0";
        values["Offer"] = t is 155 or 160 ? "1" : "0";
        var time = new RuntimeTime((UInt128)((t + 1) * 1000000));
        run.ScheduleFuture(pins.Select(p => new RuntimeInputEvent(
            $"{p.Key}-{t}", time, p.Value.Id,
            new RuntimeValue(p.Value.Type, values[p.Key]))));
        var frame = run.Advance().Single(f => f.Phase == RuntimePhase.Settled);
        var bits = frame.Samples.Single(s => s.Storage.Id == report).Value.Bits;
        if (!frame.IsComplete || (t >= 120 && bits != (t < expected ? "0000" : "0111")))
            throw new InvalidDataException($"phase={phase}, t={t}, report={bits}");
        if (bits == "0111" && first < 0) first = t;
    }
    run.Complete();
    if (first != expected) throw new InvalidDataException($"First report at {first}");
    Console.WriteLine($"native {phase} ns -> {first} ns");
}

CheckSample(0, 280);
CheckSample(5, 245);

var path = new ClockTransfer("block", Id("Held"), Id("Delivered"),
    "toggle", 1, 2, 2, Ratio: new(4, 1));
var destination = args.Single();
if (Directory.Exists(destination)) {
    throw new IOException("Choose a new output directory");
}
Directory.CreateDirectory(destination);
int cases = 0;
foreach (var mode in new[] { "cpu", "dma", "ping" }) {
    int cpuCycles = 15 * 3 + 17 * 4 + 16 * 2 + 9 - 1;
    if (mode == "cpu") cpuCycles += 144 * 9;
    int dmaCycles = mode == "cpu" ? 0 : 1 + 144 * 2 + 8;
    for (int p = 0; p < 40; ++p) {
        string key = $"{mode}-{p:D2}";
        var offers = new List<ClockOffer>();
        long start = 0;
        for (int i = 0; i < 3; ++i) {
            long ready = start + 1023 * 10 + 1 + 11 + 16;
            offers.Add(new ClockOffer($"job{i}", path.Name, ready, i, [],
                SourceWait: dmaCycles, DestinationWait: cpuCycles,
                Deadline: 15000));
            // Schedule the next acquisition in units of fast edges.
            long request = (ready + dmaCycles) * 10;
            long first = (request - p) / 40 + 1;
            long notice = p + (first + 2 + cpuCycles) * 40;
            long free = notice / 10 + 3;
            start = (mode == "ping" ? ready : free) + 1;
        }
        var work = new ClockWorkload(key, new(1000000, 1),
            [Timing("Fast", 10, 0), Timing("Slow", 40, p)],
            [new(0, 51)], [path], [.. offers]);
        var exchange = ClockedArchitecture.Bind(design, work);
        byte[] archive = exchange.Write();
        var live = ClockedArchitecture.Read(archive, design);
        File.WriteAllBytes(Path.Combine(destination, key + ".json"), archive);
        Console.WriteLine($"{key} {Convert.ToHexString(SHA256.HashData(archive))}");
        ++cases;
    }
}
Console.WriteLine($"PASS {cases}");
