"""Run one experiment by book ID or check the whole set using only Python."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def verify():
    hashes = (HERE / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    for line in hashes:
        expected, name = line.split("  ", 1)
        if sha256((HERE.parent / name).read_bytes()).hexdigest() != expected:
            raise ValueError("SHA-256 mismatch: " + name)
    print("SHA-256 OK", len(hashes), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("example", nargs="?", type=str.upper, help="e.g. EX-178, LP-03 or EX-222-D2")
    parser.add_argument("--verify", action="store_true", help="check the original files first")
    parser.add_argument("--trace", action="store_true", help="show results for every experiment")
    args = parser.parse_args()
    if args.verify:
        verify()
    table = json.loads((HERE / "index.json").read_bytes())
    if args.example and args.example not in table:
        parser.error("unknown ID, see README.md")
    ids = [args.example] if args.example else table.keys()
    files = dict.fromkeys(path for key in ids for path in table[key]["scripts"])
    for filename in files:
        path = HERE / filename
        print(filename, flush=True)
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", path.name],
                                cwd=path.parent, stdout=None if args.trace or args.example else subprocess.PIPE)
        if result.returncode:
            if result.stdout:
                sys.stdout.buffer.write(result.stdout)
            raise SystemExit(result.returncode)
    print("PASS", len(ids), "IDs,", len(files), "programs")


if __name__ == "__main__":
    main()
