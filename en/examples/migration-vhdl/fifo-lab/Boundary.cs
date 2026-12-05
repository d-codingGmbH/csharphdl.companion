using System.Text.Json;
using Book.Practice;
using CSharpHDL.Runtime;

internal static class Boundary {
    public static void Run(string root, string role) {
        if (role != "Driver" && role != "Observer") throw new ArgumentException(
            "Unknown boundary role");
        using var job = JsonDocument.Parse(File.ReadAllText(Path.Combine(root,
            $"{role}.json")));
        var design = Design.Compile(root, job.RootElement);
        var pin = design.Cell("Pin");
        var pout = design.Cell("Pout");
        var result = new List<string>();
        var tokens = job.RootElement.GetProperty("values").EnumerateArray().Select(
            e => e.GetString()!).ToArray();
        using var session = design.Loaded.CreateSession([],
            new Dictionary<string, RuntimeValue> {
            [pin.Id] = new RuntimeValue(pin.Type, tokens[0])
        });
        Read(session.Start().Single(o => o.Phase == RuntimePhase.StartupSettled));
        for (int i = 1; i < tokens.Length; i++) {
            var value = new RuntimeValue(pin.Type, tokens[i]);
            session.ScheduleFuture([new RuntimeInputEvent($"word-{i}",
                new RuntimeTime((ulong)i), pin.Id, value)]);
            Read(session.Advance().Last(o => o.Phase == RuntimePhase.Settled));
        }
        session.Complete();
        if (!session.ReadResult().IsSuccessful) throw new InvalidDataException(
            "Native boundary run failed");
        File.WriteAllLines(Path.Combine(root, $"{role}.trace"), result);

        void Read(RuntimeObservation frame) {
            if (!frame.IsComplete) throw new InvalidDataException(
                "Incomplete boundary observation");
            result.Add(frame.Samples.Single(s => s.Storage.Id == pout.Id).Value.Bits);
        }
    }
}
