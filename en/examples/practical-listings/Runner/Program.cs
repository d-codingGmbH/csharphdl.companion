using System.Text.Json;
using Book.Practice;
if(args.Length!=2) throw new ArgumentException("Runner EXAMPLES_ROOT JOB_JSON");
using var document = JsonDocument.Parse(File.ReadAllText(args[1]));
var job=document.RootElement; var design=Design.Compile(Path.GetFullPath(args[0]), job);
try {
    if(job.TryGetProperty("export", out var export)) design.Export(export.GetString()!);
    object? result=null;
    object provenance=Provenance.Check(design);
    if(job.TryGetProperty("stimuli",
        out var stimuli)) result=Testbench.Run(design, stimuli);
    else if(job.TryGetProperty("cases", out var cases)) {
        var traces=new List<object>(); int checks=0;
        foreach(var scenario in cases.EnumerateArray()) {
            using var sim=new Simulation(design, scenario.GetProperty("inputs"));
            if(scenario.TryGetProperty("expect",
                out var expected)) sim.Compare(sim.Current, expected);
            if(scenario.TryGetProperty("steps",
                out var steps)) foreach(var step in steps.EnumerateArray()) {
                sim.Advance(step.GetProperty("time").GetUInt64(),
                    step.GetProperty("set"));
                if(step.TryGetProperty("before",
                    out var before)) sim.Compare(
                    sim.Before??throw new InvalidOperationException(
                    "No PreCommit frame"), before);
                if(step.TryGetProperty("expect",
                    out expected)) sim.Compare(sim.Current, expected);
            }
            sim.Finish();checks+=sim.Checks;traces.Add(sim.Trace);
        }
        result=new { status="pass",checks,scenarios=traces.Count,traces };
    }
    Console.WriteLine(
        JsonSerializer.Serialize(
        new { schema="book.practice.v1",status="pass",identity=design.Identity(),provenance,result }));
} catch(ExpectationException e) { Console.WriteLine(
    JsonSerializer.Serialize(
    new {status="mismatch",compiled=true,diagnostic=e.Diagnostic}));Environment.ExitCode=2; }
