"""EX-219. Place zero to three optional register cuts in the EX-218 butterfly.

At every cut, delay Offer and all bypass operands by the same number of
edges. All variants register their outputs and accept one offer per edge.
"""
import verify_butterfly as cell


CODES = ("O", "P", "R", "S", "PR", "PS", "RS", "PRS")
INPUTS = ("Clock", "Reset", "Offer", *cell.INPUTS)


def latency(code):
    if code not in CODES:
        raise ValueError("unknown pipeline cuts")
    return 1 if code == "O" else 1 + len(code)


def source(code):
    """Emit K&R C# HDL. The cut names follow the order of the data path."""
    latency(code)
    fields, body = [], ["var reset = Hw.Read(Reset);", "var valid = Hw.Read(Offer);"]

    def cut(label, signals):
        # Take each value before binding its local name to the old Q.
        body.append("")
        for name, width in signals:
            suffix = name.removeprefix("result")
            reg = label + suffix[0].upper() + suffix[1:]
            fields.extend([f'[Initial("{"0" * width}")]',
                           f"public Register<Bits<W{width}>> {reg};"])
            body.append(f"Hw.Next({reg}, Hw.Mux(reset, Hw.U<W{width}>(0), {name}));")
            if label != "Out":
                body.append(f"{name} = Hw.Q({reg});")
        fields.extend(['[Initial("0")]', f"public Register<Logic4> {label}Valid;"])
        body.append(f"Hw.Next({label}Valid, Hw.Mux(reset, Logic4.Zero, valid));")
        if label != "Out":
            body.extend([f"valid = Hw.Q({label}Valid);", ""])

    body += ["var ar = Hw.Read(Ar);", "var ai = Hw.Read(Ai);"]
    for pin in ("Br", "Bi", "Wr", "Wi"):
        body.append(f"var {pin.lower()} = Hw.AsSigned(Hw.Read({pin}));")
    terms = ("rr", "ii", "ri", "ir")
    for term in terms:
        left, right = term
        body.append(f"var {term} = Hw.AsUnsigned(Hw.To<W32>.MultiplyFull(b{left}, w{right}));")
    bypass = [("ar", 16), ("ai", 16)]
    if "P" in code:
        cut("P", [(t, 32) for t in terms] + bypass)

    body += ["var real = Hw.Subtract(rr, ii);", "var imag = ri + ir;"]
    if "R" in code:
        cut("R", [("real", 32), ("imag", 32)] + bypass)

    body += ["var aRe = Hw.To<W32>.SignExtend(Hw.AsSigned(ar));",
             "var aIm = Hw.To<W32>.SignExtend(Hw.AsSigned(ai));",
             "var x = Hw.ShiftLeft(Hw.AsUnsigned(aRe), 14);",
             "var y = Hw.ShiftLeft(Hw.AsUnsigned(aIm), 14);",
             "var ur = x + real;", "var ui = y + imag;",
             "var vr = Hw.Subtract(x, real);", "var vi = Hw.Subtract(y, imag);"]
    if "S" in code:
        cut("S", [(pin.lower(), 32) for pin in cell.OUTPUTS])

    body += ["var zero = Hw.AsSigned(Hw.U<W32>(0));",
             "var neg = Hw.U<W32>(16383);", "var pos = Hw.U<W32>(16384);",
             "var min = Hw.AsSigned(Hw.U<W32>(0xffff8000));",
             "var max = Hw.AsSigned(Hw.U<W32>(32767));",
             "var low = Hw.U<W16>(32768);", "var high = Hw.U<W16>(32767);"]
    for pin in cell.OUTPUTS:
        word = pin.lower()
        body += ["", f"var b{pin} = Hw.Mux(Hw.SignedLessThan(Hw.AsSigned({word}), zero),",
                 "    neg, pos);",
                 f"var q{pin} = Hw.ArithmeticShiftRight(Hw.AsSigned({word} + b{pin}), 15);",
                 f"var v{pin} = Hw.To<W16>.Truncate(Hw.AsUnsigned(q{pin}));",
                 f"var result{pin} = Hw.Mux(Hw.SignedLessThan(q{pin}, min), low,",
                 f"    Hw.Mux(Hw.SignedLessThan(max, q{pin}), high, v{pin}));"]
    cut("Out", [("result" + pin, 16) for pin in cell.OUTPUTS])

    lines = ["using CSharpHDL;", "using BookWidths;", "", "namespace Book.EX219;", "",
             "[Module]", f"public sealed class Trial{code} {{",
             "    public Input<Logic4> Clock, Reset, Offer;",
             "    public Input<Bits<W16>> Ar, Ai, Br, Bi, Wr, Wi;",
             "    public Output<Logic4> Valid;",
             "    public Output<Bits<W16>> Ur, Ui, Vr, Vi;"]
    lines.extend("    " + field for field in fields)
    lines += ["", "    [Combinational]", "    public void Observe() {",
              "        Hw.Drive(Valid, Hw.Q(OutValid));"]
    lines.extend(f"        Hw.Drive({pin}, Hw.Q(Out{pin}));" for pin in cell.OUTPUTS)
    lines += ["    }", "", "    [Clocked(nameof(Clock))]", "    public void Tick() {"]
    lines.extend("        " + text if text else "" for text in body)
    return "\n".join(lines + ["    }", "}", ""])


def vectors(code):
    """Input at edge t is visible immediately before edge t + latency."""
    delay = latency(code)
    patterns = cell.vectors()
    bubble = patterns[-1]
    # Data continues to flow during a gap. Only Valid marks an output usable.
    timeline = [(True, False, bubble)]
    for i, pattern in enumerate(patterns, 1):
        timeline.append((False, True, pattern))
        if i % 32 == 0:
            timeline.append((False, False, bubble))
    timeline += [(False, False, bubble)] * max(map(latency, CODES))
    timeline.append((True, False, bubble))

    empty = dict(Valid="0", **{pin: "0" * 16 for pin in cell.OUTPUTS})
    due, rows = {}, []
    for edge, (reset, offer, data) in enumerate(timeline):
        inputs = {pin: data[pin] for pin in cell.INPUTS}
        inputs.update(Reset=str(int(reset)), Offer=str(int(offer)))
        rows.append(dict(inputs, Clock="0", **due.pop(edge, empty)))
        if reset:
            due.clear()
        else:
            outputs = {pin: data[pin] for pin in cell.OUTPUTS}
            due[edge + delay] = dict(outputs, Valid=inputs["Offer"])
        rows.append(dict(inputs, Clock="1", **due.get(edge + 1, empty)))
    return rows
