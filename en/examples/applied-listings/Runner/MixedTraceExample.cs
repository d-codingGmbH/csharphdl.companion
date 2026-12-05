using System.Numerics;
using System.Text;
using System.Text.Json;
using CSharpHDL.Ams;
using CSharpHDL.Protocol;
using CSharpHDL.Traces;
using CSharpHDL.Traces.Mixed;
using Book.Practice;

namespace Book.Current;

public static class MixedTraceExample {
    public static object Run(JsonElement job) {
        string directory = job.GetProperty("directory").GetString()!;
        Directory.CreateDirectory(directory);
        var request = job.GetProperty("request");
        var reference = SampledConverters.Run(request.GetRawText());
        var capture = job.GetProperty("capture");
        string instance = capture.GetProperty("rootInstance").GetString()!;
        var voltage = new MixedSignalKey("reference", "voltage");
        var code = new MixedSignalKey(instance, "Code");
        var control = new MixedSignalKey(instance, "Control");
        var signals = new[] {
            new MixedSignal(voltage, "voltage", "uV", new("1", "1"), true, null,
                null, null),
            new MixedSignal(code, "digital", null, null, false, 8, false, "Bits4"),
            new MixedSignal(control, "digital", null, null, false, 1, false, "Logic4")
        };
        var origin = new MixedOrigin(
            Design.Hash(
            capture.GetProperty("identity").GetProperty("sourceHashes").GetRawText()),
            capture.GetProperty("identity").GetProperty("modelHash").GetString()!,
            Design.Hash(request.GetRawText()));
        var frames = capture.GetProperty("frames").EnumerateArray().ToDictionary(
            f => f.GetProperty("timeFs").GetString()!);
        var points = new List<MixedOriginalPoint>();
        foreach (var sample in reference.Samples) {
            var frame = frames[sample.ObservedTimeFs];
            points.Add(new(new(voltage, sample.SampleTimeFs, "Sample", 0,
                (1000000 + sample.Index).ToString(), "0"),
                new(sample.OriginalValue.ToString(), "1"), null));
            points.Add(new(new(code, sample.ObservedTimeFs, "Settled",
                frame.GetProperty("delta").GetInt32(),
                frame.GetProperty("frameOrdinal").GetString()!, "0"), null,
                frame.GetProperty("values").GetProperty("Code").GetString()));
            points.Add(new(new(control, sample.ObservedTimeFs, "Settled",
                frame.GetProperty("delta").GetInt32(),
                frame.GetProperty("frameOrdinal").GetString()!, "1"), null,
                frame.GetProperty("values").GetProperty("Control").GetString()));
        }
        var ordered = points.OrderBy(p => UInt128.Parse(p.Address.TimeFs))
            .ThenBy(p => p.Address.Phase == "Sample" ? 0 : 1).ThenBy(p => p.Address.Delta)
            .ThenBy(p => ulong.Parse(p.Address.FrameOrdinal)).ThenBy(
                p => ulong.Parse(p.Address.SampleOrdinal)).ToArray();
        var document = new MixedTraceDocument(MixedTraceWire.ArtifactSchema,
            MixedTraceWire.Profile, MixedTraceWire.ProfileSha256, origin,
            ordered[0].Address.TimeFs, ordered[^1].Address.TimeFs, true, signals,
            ordered, []);
        byte[] bytes = Encoding.UTF8.GetBytes(
            CanonicalJson.Canonical(MixedTraceWire.Encode(document)));
        File.WriteAllBytes(Path.Combine(directory, "originals.json"), bytes);
        File.WriteAllText(Path.Combine(directory, "current-origin.json"),
            CanonicalJson.Canonical(MixedTraceWire.Encode(origin)));
        MixedOrigin current = origin;
        Directory.CreateDirectory(Path.Combine(directory, "store"));
        var store = new MixedTraceStore(Path.Combine(directory, "store"), () => current);
        var publication = store.Publish(bytes);
        var query = new MixedTraceQuery(store);
        var window = new MixedWindowRequest(MixedTraceWire.QuerySchema,
            MixedTraceWire.Profile, publication.ArtifactId, "CurrentCatalogVerified",
            document.FromTimeFs, document.ToTimeFs, [voltage, code, control], 2, 16384,
            null, "mV", null, null, null);
        JsonElement Invoke<T>(T value) => query.Invoke(
            Encoding.UTF8.GetBytes(
            CanonicalJson.Canonical(MixedTraceWire.Encode(value))));
        var pages = new List<JsonElement>();
        string? cursor = null;
        do {
            var page = Invoke(window with { Cursor = cursor });
            if (page.GetProperty(
                "status").GetString() != "Succeeded" || !page.GetProperty(
                "completeSelection").GetBoolean())
                throw new InvalidOperationException("Incomplete trace page");
            pages.Add(page);
            cursor = page.GetProperty("nextCursor").GetString();
        } while (cursor is not null);
        var numerical = ordered.Where(p => p.Address.Key == voltage).ToArray();
        var measure = new MixedMeasureRequest(MixedTraceWire.MeasurementSchema,
            MixedTraceWire.Profile, publication.ArtifactId, "CurrentCatalogVerified",
            numerical[0].Address, numerical[^1].Address, "mV", null);
        var measurement = Invoke(measure);
        string midpoint = ((UInt128.Parse(numerical[0].Address.TimeFs) + UInt128.Parse(
            numerical[1].Address.TimeFs)) / 2).ToString();
        var interpolated = Invoke(
            window with { Signals = [voltage], PageRecords = 32, InterpolateTimeFs = midpoint });
        var reduced = Invoke(window with { PageRecords = 32, DisplayRows = 8 });
        var controls = new List<object>();
        void Refuse(string name, string expected, Action action) {
            try { action(); } catch (TraceContractException error) when (error.Code == expected) {
                controls.Add(new { name, code = error.Code }); return;
            }
            throw new InvalidOperationException("Expected trace refusal: " + name);
        }
        Refuse("changed-cursor-selection", "Cursor",
            () => Invoke(
            window with { Cursor = pages[0].GetProperty(
            "nextCursor").GetString(), DisplayUnit = "V" }));
        Refuse("incompatible-unit", "SampleUnit",
            () => Invoke(window with { DisplayUnit = "mA" }));
        Refuse("reduction-loses-required-records", "RequiredRecordsExceedBudget",
            () => Invoke(window with { DisplayRows = 2 }));
        current = origin with { ConfigurationSha256 = Design.Hash("changed") };
        Refuse("stale-origin", "Stale", () => Invoke(window));
        current = origin;
        File.WriteAllText(Path.Combine(directory, "waveforms.json"),
            JsonSerializer.Serialize(new {
            waveforms = new { mixedRecordings = new[] { new {
                recordingId = "book-adc", label = "ADC and registered control",
                storeRoot = Path.GetFullPath(Path.Combine(directory, "store")),
                currentOriginPath = Path.GetFullPath(Path.Combine(directory,
                    "current-origin.json")), artifactId = publication.ArtifactId
            } } }
        }, new JsonSerializerOptions { WriteIndented = true }));
        return new { artifactId = publication.ArtifactId, origin, originalCount = ordered.Length,
            pages, measurement, interpolated, reduced, controls, currentSourceVerified = true,
            implicitSimulation = false, deviceActions = 0 };
    }
}
