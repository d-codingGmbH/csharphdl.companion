"""EX-197. From the consumer directory, run python3 check.py output.

Check native pin behaviour and the integrity of both HDL deliveries. The
digests cover files, not hardware behaviour. No HDL simulator is invoked.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

if __package__:
    from . import probe
else:
    import probe


def unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate key in JSON")
    return result


def read_json(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected regular file {path}")
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def directory(path):
    if (path.is_symlink() or not path.is_dir() or
            path.resolve().parent != path.parent.resolve()):
        raise ValueError(f"expected local directory {path}")


def check_files(folder, section, suffix):
    """Only open files enumerated on disk, never paths supplied by JSON."""
    directory(folder)
    rtl = folder / "rtl"
    directory(rtl)
    if set(folder.iterdir()) != {rtl}:
        raise ValueError(f"unexpected entry outside {rtl}")

    expected = {}
    seen = set()
    for record in section["files"]:
        name = record["path"]
        if not re.fullmatch(r"rtl/[A-Za-z][A-Za-z0-9_]*\." + suffix, name):
            raise ValueError(f"invalid export path {name!r}")
        if name.lower() in seen:
            raise ValueError(f"duplicate export path {name!r}")
        seen.add(name.lower())
        expected[name] = record["sha256"]
    if f"rtl/{section['top']}.{suffix}" not in expected:
        raise ValueError(f"missing top file in {folder}")

    files = {path.relative_to(folder).as_posix(): path for path in rtl.iterdir()}
    if files.keys() != expected.keys():
        raise ValueError(f"file set differs in {folder}")
    for name, path in files.items():
        if path.is_symlink() or not path.is_file() or path.resolve().parent != rtl.resolve():
            raise ValueError(f"expected regular export file {path}")
        content = path.read_bytes()
        if not content or sha256(content).hexdigest() != expected[name]:
            raise ValueError(f"SHA-256 mismatch for {path}")


def check_exports(output, width):
    meta = read_json(output / "export.json")
    if not re.fullmatch("[0-9a-f]{64}", meta["identity"]["modelHash"]):
        raise ValueError("invalid model digest")
    ports = meta["ports"]
    if not isinstance(ports, dict) or set(ports) != set(probe.PINS):
        raise ValueError("unexpected ports")
    for name, port in ports.items():
        bits = 2 * width if name in ("Data", "Value") else 1
        if (type(port["width"]) is not int or port["width"] != bits or
                port["input"] is not (name in probe.INPUTS)):
            raise ValueError(f"incorrect direction or width for {name}")
    for language, suffix in (("verilog", "v"), ("vhdl", "vhd")):
        identifiers = [port[language] for port in ports.values()]
        if any(not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", x) for x in identifiers):
            raise ValueError(f"invalid {language} port name")
        if language == "vhdl":
            identifiers = [x.lower() for x in identifiers]
        if len(set(identifiers)) != len(ports):
            raise ValueError(f"duplicate {language} port name")
        check_files(output / language, meta[language], suffix)


def verify(consumer, output):
    widths = ET.parse(consumer / "Consumer.csproj").findall("PropertyGroup/StereoWidth")
    if len(widths) != 1 or widths[0].text not in ("8", "16"):
        raise ValueError("expected one StereoWidth of 8 or 16")
    width = int(widths[0].text)
    directory(output)
    reference = probe.rows(width)
    stimuli = read_json(consumer / "stimuli.json")
    frames = read_json(output / "frames.json")
    for name, data in (("stimuli", stimuli), ("frames", frames)):
        if not isinstance(data, list) or len(data) != len(reference):
            raise ValueError(f"expected {len(reference)} samples in {name}.json")
    for index, pins in enumerate(reference):
        inputs = {key: pins[key] for key in probe.INPUTS}
        if stimuli[index] != inputs:
            raise ValueError(f"wrong stimulus at sample {index}")
        if frames[index] != pins:
            raise ValueError(f"pin mismatch at sample {index} (edge {index // 2})")
    deliveries = probe.check(width, frames)
    check_exports(output, width)
    return width, len(frames), deliveries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        width, count, deliveries = verify(Path.cwd(), args.output)
    except (OSError, ValueError, TypeError, KeyError, ET.ParseError) as error:
        parser.error(str(error))
    print("Flanke / Edge   Links / Left   Rechts / Right")
    for edge, left, right in deliveries:
        print(f"{edge:13d} {left:14d} {right:16d}")
    print("Verilog + VHDL: SHA-256 OK")
    print(f"PASS Stereo{width} frames={count} transfers={len(deliveries)}")


if __name__ == "__main__":
    main()
