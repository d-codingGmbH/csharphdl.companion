using BookExamples.RegisterSwap;

// Explicit expectations from the transition table, independent of Next().
var cases = new (State Old, bool Reset, bool Enable, State Expected)[] {
    (new(false, false), false, false, new(false, false)),
    (new(false, false), false, true,  new(false, false)),
    (new(false, false), true,  false, new(false, false)),
    (new(false, false), true,  true,  new(false, false)),
    (new(false, true),  false, false, new(false, true)),
    (new(false, true),  false, true,  new(true, false)),
    (new(false, true),  true,  false, new(false, false)),
    (new(false, true),  true,  true,  new(false, false)),
    (new(true, false),  false, false, new(true, false)),
    (new(true, false),  false, true,  new(false, true)),
    (new(true, false),  true,  false, new(false, false)),
    (new(true, false),  true,  true,  new(false, false)),
    (new(true, true),   false, false, new(true, true)),
    (new(true, true),   false, true,  new(true, true)),
    (new(true, true),   true,  false, new(false, false)),
    (new(true, true),   true,  true,  new(false, false)),
};

if (args.Length > 1 || (args.Length == 1 && args[0] != "--inject-fault")) {
    Console.Error.WriteLine("Usage: Registertausch [--inject-fault]");
    return 2;
}

bool injectFault = args.Length == 1;
int failures = 0;
foreach (var test in cases) {
    var actual = RegisterSwap.Next(test.Old, test.Reset, test.Enable);
    if (injectFault && test.Old == new State(false, true) && !test.Reset && test.Enable)
        actual = new State(true, true); // Simulates the sequential-update mistake.
    if (actual != test.Expected) {
        Console.Error.WriteLine(
            $"FAIL old={test.Old}, reset={test.Reset}, enable={test.Enable}: expected {test.Expected}, got {actual}");
        failures++;
    }
}

if (failures != 0) {
    Console.Error.WriteLine($"{failures} of {cases.Length} cases failed.");
    return 1;
}

Console.WriteLine($"PASS: {cases.Length} transition cases; C# reference model only.");
return 0;
