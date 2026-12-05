using System.Text.Json;
using CSharpHDL.Ams;
using CSharpHDL.Model;
using CSharpHDL.Runtime;
using Book.Practice;
using Book.Current;

if (args.Length != 2) throw new ArgumentException("Runner EXAMPLES JOB_JSON");
string root = Path.GetFullPath(args[0]);
var job = JsonDocument.Parse(File.ReadAllText(args[1])).RootElement;
string mode = job.GetProperty("mode").GetString()!;
object result;
if (mode == "converter") {
    var request = job.GetProperty("request");
    var direct = SampledConverters.Run(request.GetRawText());
    var helper = Converters.Run(request.GetProperty("model").GetString()!,
        request.GetProperty("input").GetProperty("unit").GetString()!,
        request.GetProperty("samples").EnumerateArray().Select(
        s => s.GetString()!).ToArray(), request.GetProperty("seed").GetString());
    if (JsonSerializer.Serialize(direct) != JsonSerializer.Serialize(helper))
        throw new InvalidOperationException(
            "Converter helper changed the request contract");
    result = direct;
} else if (mode == "trace") {
    result = MixedTraceExample.Run(job);
} else {
    var design = Design.Compile(root, job);
    var model = design.Loaded.Model;
    var inputs = model.Storage.Where(
        s => s.Instance == model.Root && s.Kind == IrStorageKind.Input)
        .ToDictionary(s => s.Key.Split('.').Last());
    RuntimeValue Value(string name, JsonElement value) => new(inputs[name].Type,
        value.GetString()!);
    var seeds = job.GetProperty("seeds").EnumerateObject().ToDictionary(
        x => inputs[x.Name].Id, x => Value(x.Name, x.Value));
    var events = job.GetProperty("events").EnumerateArray().SelectMany((step, index) =>
        step.GetProperty("values").EnumerateObject().Select(
            x => new RuntimeInputEvent(index + ":" + x.Name,
            new RuntimeTime(UInt128.Parse(step.GetProperty("timeFs").GetString()!)),
            inputs[x.Name].Id, Value(x.Name, x.Value)))).ToArray();
    using var session = design.Loaded.CreateSession(events, seeds);
    session.Start();
    while (session.PendingEventCount > 0) session.Advance();
    session.Complete();
    var observed = session.ReadResult();
    if (!observed.IsSuccessful) throw new InvalidOperationException(
        "Native session did not complete successfully");
    var ports = model.Storage.Where(s => s.Instance == model.Root &&
        s.Kind is IrStorageKind.Input or IrStorageKind.Output).ToArray();
    var frames = observed.Observations.Select((frame, index) => new { frame, index })
        .Where(x => x.frame.Phase is RuntimePhase.StartupSettled or RuntimePhase.Settled)
        .Select(x => {
            var values = x.frame.Samples.ToDictionary(s => s.Storage.Id,
                s => s.Value.Bits);
            return new {
                timeFs = x.frame.Time.ToString(), phase = x.frame.Phase.ToString(), delta = x.frame.Delta,
                frameOrdinal = x.index.ToString(),
                values = ports.ToDictionary(s => s.Key.Split('.').Last(),
                    s => values[s.Id]),
                activations = x.frame.RegisterActivations.Select(a => new {
                    a.ProcessId, a.DomainId, reason = a.Reason.ToString(), a.ResetInputId
                })
            };
        }).ToArray();
    if (job.TryGetProperty("export", out var export)) design.Export(export.GetString()!);
    result = new { identity = design.Identity(), rootInstance = model.Root, frames, deviceActions = 0 };
}
Console.WriteLine(JsonSerializer.Serialize(result, new JsonSerializerOptions {
    PropertyNamingPolicy = JsonNamingPolicy.CamelCase
}));
