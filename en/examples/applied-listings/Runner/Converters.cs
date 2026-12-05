using System.Text.Json;
using CSharpHDL.Ams;

namespace Book.Current;

public static class Converters {
    public static string Request(string model, string unit, string[] samples,
        string? seed = null) {
        return JsonSerializer.Serialize(new {
            schema = "chdl.ams.sampled-converter.request.v1",
            model, source = "book-converter", input = new { unit }, seed,
            time = new {
                epochFs = "9007199254740999", periodFs = "10000000", phaseFs = "2500000"
            },
            samples
        });
    }

    public static ConverterResult Run(string model, string unit, string[] samples,
        string? seed = null) {
        return SampledConverters.Run(Request(model, unit, samples, seed));
    }
}
