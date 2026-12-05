using CSharpHDL.Model;
using CSharpHDL.Runtime;
namespace Book.Practice;
public static class Provenance {
    public static object Check(Design design) {
        string canonical = CanonicalIr.Serialize(design.Loaded.Model);
        var current = design.Sources.ToDictionary(s=>s.Key,
            s=>IrSourceFile.FromText(s.Key, s.Value));
        var loaded = RuntimeLoader.LoadCanonical(canonical, design.Loaded.ContentHash,
            current, RuntimeLimits.ForM17());
        if (loaded.SourceMode != RuntimeSourceMode.CurrentCatalogVerified)
            throw new InvalidOperationException("Wrong source mode");
        var changed = new Dictionary<string,IrSourceFile>(current);
        string path = design.Sources.Keys.First();
        changed[path] = IrSourceFile.FromText(path,
            design.Sources[path]+"\n// changed after export\n");
        try { RuntimeLoader.LoadCanonical(canonical, design.Loaded.ContentHash, changed,
            RuntimeLimits.ForM17()); } catch(RuntimeException error) {
            if(error.Failure!=RuntimeFailure.InvalidModel) throw;
            return new { currentAccepted=true, staleRejected=true,
                failure=error.Failure.ToString(), code=error.Diagnostic.Code };
        }
        throw new InvalidOperationException("Stale source catalog accepted");
    }
}
