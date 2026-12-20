using System.Text.Json;
using CSharpHDL.Model;
using CSharpHDL.Runtime;
using CSharpHDL.Verilog;
using CSharpHDL.Vhdl;

if (args.Length != 2) throw new ArgumentException("Expected stimuli.json and output");
var descriptor = CSharpHDL.Generated.ModelCatalog.All.Single();
var ir = CanonicalIr.Deserialize(descriptor.CanonicalIr);
var current = ir.Sources.ToDictionary(s => s.Path,
    s => IrSourceFile.FromText(s.Path, File.ReadAllText(s.Path)));
var loaded = RuntimeLoader.Load(descriptor, current, RuntimeLimits.ForM17());
var ports = ir.Storage.Where(s => s.Instance == ir.Root &&
    s.Kind is IrStorageKind.Input or IrStorageKind.Output).ToArray();
var inputs = ports.Where(s => s.Kind == IrStorageKind.Input)
    .ToDictionary(s => s.Key.Split('.').Last());
var rows = JsonSerializer.Deserialize<Dictionary<string, string>[]>(
    File.ReadAllText(args[0]))!;
RuntimeValue Read(string key, string bits) => new(inputs[key].Type, bits);
var first = rows[0].ToDictionary(x => inputs[x.Key].Id, x => Read(x.Key, x.Value));
var events = rows.Skip(1).SelectMany((row, i) => row.Select(x =>
    new RuntimeInputEvent($"{i}/{x.Key}", new RuntimeTime((UInt128)(i + 1) * 5000000),
        inputs[x.Key].Id, Read(x.Key, x.Value)))).ToArray();
using var session = loaded.CreateSession(events, first);
session.Start();
while (session.PendingEventCount > 0) session.Advance();
session.Complete();
var result = session.ReadResult();
if (!result.IsSuccessful) throw new InvalidOperationException("Simulation failed");
var frames = result.Observations.Where(f =>
    f.Phase is RuntimePhase.StartupSettled or RuntimePhase.Settled).Select(f => {
    var values = f.Samples.ToDictionary(x => x.Storage.Id, x => x.Value.Bits);
    return ports.ToDictionary(s => s.Key.Split('.').Last(), s => values[s.Id]);
}).ToArray();

var vr = VerilogNativeWire.Request(ir);
var va = new VerilogAdmission().AdmitM17(ir, current, vr);
var ve = new VerilogEmitter().EmitM17(va, vr);
var hr = VhdlNativeWire.Request(ir);
var ha = new VhdlAdmission().AdmitM17(ir, current, hr);
var he = new VhdlEmitter().EmitM17(ha, hr);
var root = args[1];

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
    identity = new { modelHash = loaded.ContentHash, profile = ir.Profile.Id },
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
File.WriteAllText(Path.Combine(root, "frames.json"), JsonSerializer.Serialize(frames));
