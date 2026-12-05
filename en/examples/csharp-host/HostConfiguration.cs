namespace BookExamples.HostConfiguration;

public readonly record struct Channel(int Index, int Width);

public sealed class Settings {
    public int Width { get; set; }
}

public static class Configuration {
    public static Channel[] Build(int count, int firstWidth) {
        if (count < 0 || count > 8 || firstWidth < 1 || firstWidth > 32 ||
            (count > 0 && (long)firstWidth + count - 1 > 32)) {
            throw new ArgumentOutOfRangeException();
        }

        var channels = new Channel[count];
        for (int i = 0; i < count; i++) {
            channels[i] = new Channel(i, firstWidth + i);
        }
        return channels;
    }
}
