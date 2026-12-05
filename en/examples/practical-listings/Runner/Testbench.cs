using System.Text.Json;
namespace Book.Practice;

// Independent transaction scoreboard; no DUT next-state function is called.
public static class Testbench {
    public static object Run(Design design, JsonElement stimuli) {
        using var zero = JsonDocument.Parse("{}");
        using var sim = new Simulation(design, zero.RootElement);
        var queue = new Queue<byte>();
        var coverage = new Coverage();
        var hold = new HoldMonitor();
        ulong time = 0;
        foreach (var row in stimuli.EnumerateArray()) {
            bool reset = row.GetProperty("Reset").GetUInt64() != 0;
            bool valid = row.GetProperty("InValid").GetUInt64() != 0;
            bool ready = row.GetProperty("OutReady").GetUInt64() != 0;
            byte data = row.GetProperty("InData").GetByte();
            var inputs = new Dictionary<string,ulong> {
                ["Clock"]=0, ["Reset"]=reset?1UL:0, ["InValid"]=valid?1UL:0,
                ["OutReady"]=ready?1UL:0, ["InData"]=data
            };
            sim.Advance(time += 5000000, JsonSerializer.SerializeToElement(inputs));
            bool full = queue.Count != 0, takeIn = valid && (!full || ready),
                takeOut = full && ready;
            Check(sim.Current);
            hold.Observe(reset, sim.Read(sim.Current, "OutValid")!=0, ready,
                sim.Read(sim.Current, "OutData"));
            if(hold.Violations!=0) throw new InvalidOperationException(
                "Hold property violated");
            coverage.Sample(reset, full, takeIn, takeOut, ready);
            if(reset) queue.Clear();
            else { if(takeOut) queue.Dequeue(); if(takeIn) queue.Enqueue(
                (byte)(255-data)); }
            sim.Advance(time += 5000000,
                JsonSerializer.SerializeToElement(new { Clock=1 }));
            Check(sim.Current);
            void Check(CSharpHDL.Runtime.RuntimeObservation frame) {
                var expected = new Dictionary<string,ulong> {
                    ["InReady"]=(queue.Count==0||ready)?1UL:0,
                    ["OutValid"]=queue.Count==0?0UL:1UL
                };
                if(queue.Count!=0) expected["OutData"]=queue.Peek();
                sim.Compare(frame, JsonSerializer.SerializeToElement(expected));
            }
        }
        sim.Finish();
        return new { checks=sim.Checks, trace=sim.Trace, coverage=coverage.Result(),
            property=hold.Result(), status="pass" };
    }
}
