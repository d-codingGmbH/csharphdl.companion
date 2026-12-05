using CSharpHDL.Runtime;
namespace Book.Practice;

public static class Diagnostics {
    // This identifies the observed declaration, not a proven causal source line.
    public static object Mismatch(Design design, RuntimeObservation frame, string name,
        ulong expected, ulong actual) {
        var cell = design.Cell(name); var source = cell.Source;
        return new { code = "BOOK_EXPECTATION_MISMATCH", port = name, expected, actual,
            time = frame.Time.Femtoseconds.ToString(), delta = frame.Delta,
            phase = frame.Phase.ToString(),
            modelHash = design.Loaded.ContentHash, source = new {
                source.Path, source.Hash, source.Start, source.Length, source.Declaration
            }
        };
    }
}
