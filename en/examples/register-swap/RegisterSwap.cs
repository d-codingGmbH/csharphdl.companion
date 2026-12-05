namespace BookExamples.RegisterSwap;

// A C# reference model, not a C# HDL implementation.
public readonly record struct State(bool A, bool B);

public static class RegisterSwap {
    public static State Next(State old, bool reset, bool enable) {
        if (reset)
            return new State(false, false);
        if (!enable)
            return old;
        return new State(old.B, old.A);
    }
}
