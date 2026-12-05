"""Read the eight-port logical boundary as data and exercise three erroneous descriptions."""
from pathlib import Path
import re

# Independent contract. Inputs name their receiving clocks, outputs their driving clock.
PORTS = {
    "SourceClock": ("input", "clock", (), "", ()),
    "DestinationClock": ("input", "clock", (), "", ()),
    "Value": ("input", "data", ("SourceClock",), "", ()),
    "SourceRegistered": ("output", "data", ("SourceClock",), "", ()),
    "SourceReady": ("output", "data", ("SourceClock",), "combo", ()),
    "DestinationReady": ("output", "data", ("DestinationClock",), "combo", ()),
    "DestinationValue": ("output", "data", ("DestinationClock",), "internal_sync", ()),
    "ResetRequest": ("input", "data", ("DestinationClock", "SourceClock"), "combo",
                     ("DestinationReady", "SourceReady")),
}


def read(text):
    ports, groups, modules = {}, {}, []
    for line in text.splitlines():
        # Parse a fixed data grammar. Tcl substitution and commands are never evaluated.
        match = re.fullmatch(r"accellera_cdc::(set_module|set_port|set_clock_group)( .+)", line)
        if not match:
            raise ValueError("unexpected command")
        fields = {}
        tail = match[2]
        while tail:
            token = re.match(r" -([a-z_]+) ([A-Za-z_]+|\{[A-Za-z_]+(?: [A-Za-z_]+)*\})", tail)
            if not token or token[1] in fields:
                raise ValueError("malformed or duplicate field")
            fields[token[1]] = token[2].strip("{}")
            tail = tail[token.end():]
        name = fields.pop("name", "")
        command = match[1]
        if command == "set_module":
            modules.append(name)
        elif command == "set_clock_group":
            if name in groups:
                raise ValueError("duplicate group")
            groups[name] = fields.pop("clocks", "")
        else:
            if name in ports:
                raise ValueError("duplicate port")
            direction = fields.pop("direction", "")
            clocks = "associated_to_clocks" if direction == "input" else "associated_from_clocks"
            ports[name] = (direction, fields.pop("type", ""),
                           tuple(fields.pop(clocks, "").split()), fields.pop("logic", ""),
                           tuple(fields.pop("associated_outputs", "").split()))
        if fields:
            raise ValueError("unexpected fields")
    if modules != ["LevelSynchronizer"] or groups != {"source": "SourceClock", "destination": "DestinationClock"}:
        raise ValueError("module or clock groups")
    if set(ports) != set(PORTS):
        raise ValueError("port set")
    for name in PORTS:
        if ports[name] != PORTS[name]:
            raise ValueError(name)


def main():
    text = Path(__file__).with_name("boundary.tcl").read_text(encoding="ascii")
    read(text)
    for old, new, diagnostic in (
        ("DestinationClock -logic internal_sync", "SourceClock -logic internal_sync", "DestinationValue"),
        ("{DestinationClock SourceClock}", "{SourceClock}", "ResetRequest"),
        ("-logic internal_sync", "-logic combo", "DestinationValue"),
    ):
        if text.count(old) != 1:
            raise ValueError("fault injection site")
        try:
            read(text.replace(old, new))
        except ValueError as exc:
            if str(exc) != diagnostic:
                raise
        else:
            raise ValueError("incorrect boundary accepted")
    print("8 ports, 2 clock groups, 3 faulty boundary descriptions detected")


if __name__ == "__main__":
    main()
