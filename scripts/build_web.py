"""Bundle the engine for the browser: web/engine.json maps repo-relative paths to file text
(the showdown package, the cube CSV and the measured card power), which the page writes into
Pyodide's filesystem. Also fetches the pinned Pyodide runtime into web/pyodide/ (via npm) if missing.

usage: python scripts/build_web.py
"""
import base64
import json
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
PYODIDE = "0.26.4"
RUNTIME = ["pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]


def bundle():
    files = {}
    for p in sorted((ROOT / "showdown").glob("*.py")):
        files[f"showdown/{p.name}"] = p.read_text()
    for rel in ("data/cube_players.csv", "analysis/output/card_power.txt"):
        files[rel] = (ROOT / rel).read_text()
    (WEB / "engine.json").write_text(json.dumps(files))
    print(f"web/engine.json: {len(files)} files, {sum(map(len, files.values())) // 1024} KB")


def runtime():
    out = WEB / "pyodide"
    if all((out / f).exists() for f in RUNTIME):
        return
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["npm", "pack", f"pyodide@{PYODIDE}"], cwd=tmp, check=True, capture_output=True)
        with tarfile.open(Path(tmp) / f"pyodide-{PYODIDE}.tgz") as tar:
            tar.extractall(tmp, filter="data")
        for f in RUNTIME:
            shutil.copy(Path(tmp) / "package" / f, out / f)
    print(f"web/pyodide/: Pyodide {PYODIDE} runtime")


def stdlib_json():
    """Artifacts can't serve .zip files, so the page gets Python's standard library as JSON
    ({"text": {name: source}, "binary": {name: base64}, "dirs": [...]}) and rebuilds the zip in the browser."""
    out = {"text": {}, "binary": {}, "dirs": []}
    with zipfile.ZipFile(WEB / "pyodide" / "python_stdlib.zip") as z:
        for info in z.infolist():
            if info.is_dir():
                out["dirs"].append(info.filename)
                continue
            data = z.read(info)
            try:
                out["text"][info.filename] = data.decode("utf-8")
            except UnicodeDecodeError:
                out["binary"][info.filename] = base64.b64encode(data).decode()
    (WEB / "pyodide" / "stdlib.json").write_text(json.dumps(out, separators=(",", ":")))
    print(f"web/pyodide/stdlib.json: {len(out['text'])} text + {len(out['binary'])} binary files")


if __name__ == "__main__":
    bundle()
    runtime()
    stdlib_json()
