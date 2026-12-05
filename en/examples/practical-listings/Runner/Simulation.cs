using System.Text.Json;
using CSharpHDL.Model;
using CSharpHDL.Runtime;

namespace Book.Practice;

// Host driver: times are femtoseconds. One instance owns one native session.
public sealed class Simulation : IDisposable {
    readonly Design design;
    readonly RuntimeSession session;
    public List<object> Trace { get; } = [];
    public int Checks { get; private set; }

    public Simulation(Design design, JsonElement inputs) {
        this.design = design;
        var seeds = design.Loaded.Model.Storage
            .Where(s => s.Instance == design.Loaded.Model.Root
                && s.Kind == IrStorageKind.Input)
            .ToDictionary(s => s.Id, s => design.Value(s.Key.Split('.').Last(), 0));
        foreach (var p in inputs.EnumerateObject()) seeds[design.Cell(
            p.Name).Id] = design.Value(p.Name, p.Value.GetUInt64());
        session = design.Loaded.CreateSession([], seeds);
        Current = session.Start().Last(o => o.Phase == RuntimePhase.StartupSettled);
        Capture(Current);
    }

    public RuntimeObservation Current { get; private set; }
    public RuntimeObservation? Before { get; private set; }

    public void Advance(ulong time, JsonElement inputs) {
        var events = inputs.EnumerateObject().Select((p,
            i) => new RuntimeInputEvent($"input-{time}-{i}", new RuntimeTime(time),
            design.Cell(p.Name).Id, design.Value(p.Name, p.Value.GetUInt64()))).ToArray();
        session.ScheduleFuture(events);
        var observations = session.Advance();
        Before = observations.LastOrDefault(o => o.Phase == RuntimePhase.PreCommit);
        Current = observations.Last(o => o.Phase == RuntimePhase.Settled);
        if (Current.Time.Femtoseconds != time) throw new InvalidOperationException(
            "Timestamp mismatch");
        Capture(Current);
    }

    public ulong Read(RuntimeObservation frame, string name) {
        if (!frame.IsComplete
            || frame.Identity.SourceMode != RuntimeSourceMode.CurrentCatalogVerified)
            throw new InvalidOperationException(
                "Observation is incomplete or source identity is not current");
        return Convert.ToUInt64(
            frame.Samples.Single(
            s => s.Storage.Id == design.Cell(name).Id).Value.Bits, 2);
    }

    public void Compare(RuntimeObservation frame, JsonElement expected) {
        foreach(var p in expected.EnumerateObject()) {
            var actual = Read(frame, p.Name); var wanted = p.Value.GetUInt64();
            if (actual != wanted) throw new ExpectationException(
                Diagnostics.Mismatch(design, frame, p.Name, wanted, actual));
            Checks++;
        }
    }

    void Capture(RuntimeObservation frame) => Trace.Add(new {
        time = frame.Time.Femtoseconds.ToString(), delta = frame.Delta,
        phase = frame.Phase.ToString(),
        values = design.Loaded.Model.Storage.Where(
            s => s.Instance == design.Loaded.Model.Root
                && s.Kind is IrStorageKind.Input or IrStorageKind.Output)
            .ToDictionary(s => s.Key.Split('.').Last(), s => Read(frame,
                s.Key.Split('.').Last())) });

    public void Finish() {
        if (session.PendingEventCount != 0) throw new InvalidOperationException(
            "Unconsumed inputs");
        session.Complete();
        if (!session.ReadResult().IsSuccessful) throw new InvalidOperationException(
            "Native run failed");
    }

    public void Dispose() => session.Dispose();
}

public sealed class ExpectationException(object diagnostic) : Exception(
    "BOOK_EXPECTATION_MISMATCH") { public object Diagnostic { get; } = diagnostic; }
