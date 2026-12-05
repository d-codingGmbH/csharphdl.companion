namespace Book.Practice;
// Samples are stable before successive positive edges. Reset cancels a pending check.
public sealed class HoldMonitor {
    bool open; ulong expected;
    int activated,aborted,completed,violated;

    public void Observe(bool reset, bool valid, bool ready, ulong data) {
        if(open) {
            if(reset) aborted++;
            else { completed++;if(!valid||data!=expected) violated++; }
        }
        open=!reset&&valid&&!ready;
        if(open) { activated++;expected=data; }
    }

    public int Violations => violated;

    public object Result() => new { activated,aborted,completed,violated,open=open?1:0 };
}
