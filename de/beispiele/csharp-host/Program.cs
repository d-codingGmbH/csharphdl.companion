using BookExamples.HostConfiguration;

static void Require(bool condition, string message) {
    if (!condition) throw new InvalidOperationException(message);
}

int original = 4;
int copy = original;
original = 7;
Require(original == 7 && copy == 4, "Integer value copy");

var settings = new Settings { Width = 4 };
var alias = settings;
alias.Width = 7;
Require(settings.Width == 7, "Mutation through an alias");
alias = new Settings { Width = 9 };
Require(settings.Width == 7 && alias.Width == 9, "Reference reassignment");

Channel[] channels = Configuration.Build(count: 3, firstWidth: 4);
Channel[] repeated = Configuration.Build(count: 3, firstWidth: 4);
Channel[] expected = [new(0, 4), new(1, 5), new(2, 6)];
Require(channels.SequenceEqual(expected), "Expected channels");
Require(channels.SequenceEqual(repeated), "Same input, same values");
Require(!ReferenceEquals(channels, repeated), "Distinct arrays");
Require(Configuration.Build(0, 4).Length == 0, "Empty configuration");

bool rejected = false;
try { Configuration.Build(2,
    32); } catch (ArgumentOutOfRangeException) { rejected = true; }
Require(rejected, "Invalid last width was rejected");

Console.WriteLine("Value copy: original=7 copy=4");
Console.WriteLine("Reference: shared width=7 reassigned width=9");
Console.WriteLine("Channels: (0,4) (1,5) (2,6)");
Console.WriteLine("Host checks passed; no HDL simulation or hardware run.");
