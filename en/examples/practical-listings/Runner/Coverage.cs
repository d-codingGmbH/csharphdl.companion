namespace Book.Practice;
public sealed class Coverage {
    readonly Dictionary<string,int> bins = new() {
        ["empty-input"]=0, ["stall"]=0, ["replace"]=0, ["drain"]=0,
        ["reset-empty"]=0, ["reset-full"]=0
    };

    public void Sample(bool reset, bool full, bool takeIn, bool takeOut, bool ready) {
        if(reset) bins[full?"reset-full":"reset-empty"]++;
        else if(full&&!ready) bins["stall"]++;
        else if(takeIn&&takeOut) bins["replace"]++;
        else if(takeIn) bins["empty-input"]++;
        else if(takeOut) bins["drain"]++;
    }

    // A passing comparison alone is insufficient for this regression profile.
    public object Result() => new { bins, complete=bins.Values.All(n=>n>0),
        propertyActivations=new {
            holdUnderStall=bins["stall"],
            transformOnInput=bins["empty-input"]+bins["replace"],
            reset=bins["reset-empty"]+bins["reset-full"]
        }
    };
}
