#!/usr/bin/env python3
"""TAK-to-SW: joins TAK Server and SitaWare HQ. Runs on Linux, Windows and macOS with Python 3.11 or newer.

    python tak_to_sw.py install       once, and after every update: the transformer (git submodule), the packages in .venv, the bindings
    python tak_to_sw.py               the bridge, with settings.env beside this file

It translates nothing itself: it reads the settings and starts the transformer's direct mode (transformer/direct.py).
"""

from __future__ import annotations

import argparse
import os
import re
import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TRANSFORMER = ROOT / "transformer"
PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def install() -> None:
    steps = [["git", "submodule", "update", "--init"],
             [PYTHON, "-m", "pip", "install", "-q", "-r", TRANSFORMER / "requirements.txt"],
             [PYTHON, TRANSFORMER / "tools" / "generate_protobuf.py"]]
    if not PYTHON.exists():
        steps.insert(1, [sys.executable, "-m", "venv", ROOT / ".venv"])
    for step in steps:
        subprocess.run(step, cwd=ROOT, check=True)
    print("ready. Next: copy settings.env.example to settings.env, edit it, then run {} tak_to_sw.py".format(PYTHON.relative_to(ROOT)))


def read_settings(file: Path) -> dict[str, str]:
    """KEY=VALUE lines. A value is text: nothing in it is run or replaced. One pair of quotes around it is removed;
    a setting without a value is not set."""
    if not file.is_file():
        raise SystemExit("no {}: copy settings.env.example to it and edit it".format(file))
    found = {}
    for number, line in enumerate(file.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        setting = re.fullmatch(r"\s*([A-Z][A-Z0-9_]*)\s*=\s*(.*?)\s*", line)
        if not setting:
            raise SystemExit("{}, line {}: not NAME=value".format(file, number))
        quoted = re.fullmatch(r"([\"'])(.*)\1", setting[2])
        found[setting[1]] = quoted[2] if quoted else setting[2]
    return {name: value for name, value in found.items() if value}


def arguments(settings: dict[str, str]) -> list[str]:
    """What the transformer joins: always TAK to the NVG feed; TAK users and the way back only when their settings are there."""
    if not settings.get("TAK_HOST"):
        raise SystemExit("TAK_HOST is not set")
    sources, targets = ["tak"], ["sitaware"]
    if settings.get("SITAWARE_FORCE_CONNECT"):
        message = settings.get("SITAWARE_FORCE_MESSAGE") or "nffi"
        if message not in ("nffi", "ffi"):
            raise SystemExit("SITAWARE_FORCE_MESSAGE is nffi or ffi")
        targets.append(message)
    else:
        print("SITAWARE_FORCE_CONNECT is not set: TAK users are not sent to SitaWare", flush=True)
    if settings.get("SITAWARE_NVG_EXPORT_URL_FILE"):
        sources.append("sitaware")
        targets.append("tak")
    else:
        print("SITAWARE_NVG_EXPORT_URL_FILE is not set: nothing goes from SitaWare to TAK", flush=True)
    return ["--from", ",".join(sources), "--to", ",".join(targets)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Joins TAK Server and SitaWare HQ")
    parser.add_argument("command", nargs="?", choices=["run", "install"], default="run")
    parser.add_argument("--settings", type=Path, default=ROOT / "settings.env")
    parser.add_argument("--verbose", "-v", action="store_true", help="print every object")
    args = parser.parse_args()
    if args.command == "install":
        return install()
    file = args.settings.resolve()
    settings = {**read_settings(file), **{name: value for name, value in os.environ.items() if name.startswith(("TAK_", "SITAWARE_"))}}
    os.environ.update({"POD_STATE_DIR": str(file.parent / "state"), **settings})
    sys.argv = [str(TRANSFORMER / "direct.py"), *arguments(settings), *(["-v"] if args.verbose else [])]
    os.chdir(file.parent)                            # a certificate or the address file may be named from there
    sys.path[:0] = [str(TRANSFORMER / part) for part in (".", "control", "generated")]
    runpy.run_path(sys.argv[0], run_name="__main__")


if __name__ == "__main__":
    main()
