using CSharpHDL;
using BookWidths;

namespace Book.EX027;

[Module]
public sealed class Hardware {
    public Input<Logic4> Clock, AsyncLevel;
    [Initial("0")] public Register<Logic4> Stage1;
    [Initial("0")] public Register<Logic4> Stage2;

    [Clocked(nameof(Clock))]
    public void Tick() {
        Hw.Next(Stage1, Hw.Read(AsyncLevel));
        Hw.Next(Stage2, Hw.Q(Stage1));
    }
}
