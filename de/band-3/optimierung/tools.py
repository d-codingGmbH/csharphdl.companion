"""Bounded external-tool adapter used by the book; it grants no device access."""
import hashlib
import json
import os
from pathlib import Path
import subprocess


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Tools:
    def __init__(self, root, work):
        self.root, self.work = Path(root).resolve(), Path(work).resolve()
        self.work.mkdir(parents=True, exist_ok=True)
        self.receipts = []

    def run(self, name, tool, arguments, expected=0, timeout=120):
        # No shell expansion; every argument remains a separate argument.
        command = [str(self.root/'bin'/tool), *map(str, arguments)]
        result = subprocess.run(command, cwd=self.work, capture_output=True,
                                text=True, timeout=timeout, env=dict(os.environ, PATH=str(self.root/"bin")+os.pathsep+os.environ.get("PATH","")))
        text = (result.stdout+result.stderr).replace(str(self.root), '<TOOLS>')
        text = text.replace(str(self.work), '<WORK>').replace(str(self.work.parent.parent), '<EXAMPLES>')
        log = self.work/(name+'.log'); log.write_text(text)
        self.receipts.append(dict(stage=name, tool=tool,
            arguments=[str(x).replace(str(self.root), '<TOOLS>').replace(str(self.work), '<WORK>').replace(str(self.work.parent.parent), '<EXAMPLES>') for x in arguments],
            exitCode=result.returncode, log=log.name, sha256=sha(log)))
        if result.returncode != expected:
            raise RuntimeError(name+': '+text[-3000:])
        return text
