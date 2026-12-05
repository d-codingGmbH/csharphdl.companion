using System.Collections.Immutable;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using CSharpHDL;
using CSharpHDL.Generators;
using CSharpHDL.Model;
using CSharpHDL.Runtime;
using CSharpHDL.Verilog;
using CSharpHDL.Vhdl;
using CSharpHDL.Verilog.Physical;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Diagnostics;
if(args.Length is <2 or >3)throw new ArgumentException(
    "Runner EXAMPLES_ROOT OUTPUT_DIRECTORY");
string root=Path.GetFullPath(args[0]),outputDir=Path.GetFullPath(
    args[1]);Directory.CreateDirectory(outputDir);
var paths=JsonSerializer.Deserialize<string[]>(File.ReadAllText(Path.Combine(root,
    "rv32i-core/sources.json")))!;
string modelName="Book.LP02.Hardware";
if(args.Length==3) {using var config=JsonDocument.Parse(
    File.ReadAllText(args[2]));paths=config.RootElement.GetProperty(
    "sources").EnumerateArray().Select(
    x=>x.GetString()!).ToArray();modelName=config.RootElement.GetProperty(
    "model").GetString()!;}
var sources=paths.ToDictionary(p=>p, p=>File.ReadAllText(Path.Combine(root, p)));
    var parse = new CSharpParseOptions(LanguageVersion.CSharp14);
    var references = ((string)AppContext.GetData("TRUSTED_PLATFORM_ASSEMBLIES")!).Split(
        Path.PathSeparator)
        .Select(p => MetadataReference.CreateFromFile(p)).Cast<MetadataReference>()
        .Append(
            MetadataReference.CreateFromFile(
            typeof(ModuleAttribute).Assembly.Location)).ToImmutableArray();
    var compilation = CSharpCompilation.Create("BookCore_"+Guid.NewGuid().ToString("N"),
        sources.Select(s => CSharpSyntaxTree.ParseText(s.Value, parse, s.Key,
        Encoding.UTF8)), references,
        new CSharpCompilationOptions(OutputKind.DynamicallyLinkedLibrary));
    GeneratorDriver driver = CSharpGeneratorDriver.Create(
        [new HardwareGenerator().AsSourceGenerator()], parseOptions:parse,
        optionsProvider:new Profile());
    driver.RunGeneratorsAndUpdateCompilation(compilation, out var generated,
        out var diagnostics);
    var errors = diagnostics.Concat(generated.GetDiagnostics()).Where(
        d => d.Severity==DiagnosticSeverity.Error).ToArray();
    if (errors.Length!=0) throw new InvalidOperationException(string.Join("\n",
        errors.Select(d => d.ToString())));
    using var output = new MemoryStream();
    var emitted = generated.Emit(output);
    if (!emitted.Success) throw new InvalidOperationException(string.Join("\n",
        emitted.Diagnostics));
    var assembly = Assembly.Load(output.ToArray());
    var catalog = (IReadOnlyList<ModelDescriptor>)assembly.GetType(
        "CSharpHDL.Generated.ModelCatalog", true)!
        .GetProperty("All", BindingFlags.Static|BindingFlags.NonPublic)!.GetValue(null)!;

var descriptor=catalog.Single(d=>d.Name==modelName);
var model=CanonicalIr.Deserialize(descriptor.CanonicalIr);
var current=model.Sources.ToDictionary(f=>f.Path, f=>IrSourceFile.FromText(f.Path,
    sources[f.Path]));
var loaded=RuntimeLoader.Load(descriptor, current, RuntimeLimits.ForM17());
File.WriteAllText(Path.Combine(outputDir, "model.xml"), descriptor.CanonicalIr);
var report=new Dictionary<string,object?> { ["sourceHashes"]=sources.ToDictionary(
    p=>p.Key,
    p=>Hash(p.Value)), ["modelName"]=modelName, ["modelHash"]=Hash(
    descriptor.CanonicalIr),
 ["modelBytes"]=Encoding.UTF8.GetByteCount(
     descriptor.CanonicalIr), ["instances"]=model.Instances.Count,["storage"]=model.Storage.Count,["expressions"]=model.Expressions.Count,["processes"]=model.Processes.Count };
// Initial JIT compilation can consume the SDK's short per-emission time budget.
static T EmitWithWarmupRetry<T>(Func<T> emit, Func<Exception, bool> isDeadline) {
    for (int attempt = 1; ; attempt++) {
        try {
            return emit();
        } catch (Exception ex) when (attempt < 4 && isDeadline(ex)) {
            Console.Error.WriteLine($"Emission attempt {attempt} reached its deadline.");
        }
    }
}

void Save(string path, string text){var p=Path.Combine(outputDir,
    path);Directory.CreateDirectory(Path.GetDirectoryName(p)!);File.WriteAllText(p, text,
    new UTF8Encoding(false));}
try {
 var request=VerilogNativeWire.Request(model);
 var admitted=new VerilogAdmission().AdmitM17(model, current, request);
 var export=EmitWithWarmupRetry(
     () => new VerilogEmitter().EmitM17(admitted, request),
     ex => ex is VerilogAdmissionException { Code: "EmissionDeadline" });
 foreach(var f in export.Files) {var p=Path.Combine(outputDir, "verilog",
     f.Path);Directory.CreateDirectory(Path.GetDirectoryName(p)!);File.WriteAllBytes(p,
     f.GetBytes());}
 Save("verilog/request.json", request.Json);Save("verilog/map.json",
     export.Map.Json);Save("verilog/manifest.json", export.Manifest.Json);
 var ports=model.Storage.Where(
     s=>s.Instance==model.Root&&s.Kind is IrStorageKind.Input or IrStorageKind.Output).ToDictionary(
     s=>s.Key.Split('.').Last(),
     s=>new {name=admitted.Plan.Storage[s.Id].Name,canonicalName=admitted.Plan.Storage[s.Id].CanonicalName,width=s.Type.Width,input=s.Kind==IrStorageKind.Input});
 Save("verilog/ports.json", JsonSerializer.Serialize(ports));
 report["verilog"]=new {status="Exported",top=admitted.Plan.ModuleName,files=export.Files.Select(
     f=>new{path=f.Path,sha256=f.Hash,bytes=f.ByteLength}),mapIdentity=export.Map.Identity,manifestIdentity=export.Manifest.Identity};
} catch(Exception e){report["verilog"]=new {status="Rejected",type=e.GetType().Name,message=e.Message,code=e is VerilogContractException ve?ve.Code:e is VerilogAdmissionException va?va.Code:null};}
try {
 var request=VhdlNativeWire.Request(model);
 var admitted=new VhdlAdmission().AdmitM17(model, current, request);
 var export=EmitWithWarmupRetry(
     () => new VhdlEmitter().EmitM17(admitted, request),
     ex => ex is VhdlAdmissionException { Code: "EmissionDeadline" });
 foreach(var f in export.Files) {var p=Path.Combine(outputDir, "vhdl",
     f.Path);Directory.CreateDirectory(Path.GetDirectoryName(p)!);File.WriteAllBytes(p,
     f.GetBytes());}
 Save("vhdl/request.json", request.Json);Save("vhdl/map.json",
     export.Map.Json);Save("vhdl/manifest.json", export.Manifest.Json);
 var ports=model.Storage.Where(
     s=>s.Instance==model.Root&&s.Kind is IrStorageKind.Input or IrStorageKind.Output).ToDictionary(
     s=>s.Key.Split('.').Last(),
     s=>new {name=admitted.Plan.Storage[s.Id].Name,width=s.Type.Width,input=s.Kind==IrStorageKind.Input});
 Save("vhdl/ports.json", JsonSerializer.Serialize(ports));
 report["vhdl"]=new {status="Exported",top=admitted.Plan.EntityName,files=export.Files.Select(
     f=>new{path=f.Path,sha256=f.Hash,bytes=f.ByteLength}),mapIdentity=export.Map.Identity,manifestIdentity=export.Manifest.Identity};
} catch(Exception e){report["vhdl"]=new {status="Rejected",type=e.GetType().Name,message=e.Message,code=e is VhdlContractException ve?ve.Code:e is VhdlAdmissionException va?va.Code:null};}
var physical=PhysicalVerilogExporter.Export(model, current,
    model.Sources.ToDictionary(f=>f.Path, f=>Hash(sources[f.Path])),
    PhysicalVerilogProfile.Id);
report["physical"]=new {physical.Status,physical.Success,physical.ProfileId,physical.Diagnostics};
Save("export-results.json", JsonSerializer.Serialize(report,
    new JsonSerializerOptions{WriteIndented=true}));
Console.WriteLine(JsonSerializer.Serialize(report));
static string Hash(string text)=>Convert.ToHexString(
    SHA256.HashData(Encoding.UTF8.GetBytes(text))).ToLowerInvariant();
sealed class Profile:AnalyzerConfigOptionsProvider {
    public override AnalyzerConfigOptions GlobalOptions=>new Values();

    public override AnalyzerConfigOptions GetOptions(SyntaxTree tree)=>new Values();

    public override AnalyzerConfigOptions GetOptions(AdditionalText text)=>new Values();

    sealed class Values:AnalyzerConfigOptions {public override bool TryGetValue(
        string key,
        out string value){value=key=="build_property.CSharpHdlProfile"?"m17-v1":null!;return value is not null;}}
}
