"""Build a portable Python kit from the public Workshop checkout only."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

src = Path(__file__).resolve().parent
sdk = src.parent
out = Path(
    sys.argv[1] if len(sys.argv) > 1 else sdk.parents[1] / "dist" / "Dream-Workshop-v0.26"
).resolve()
archive = out.parent / (out.name + ".zip")
if out.exists() or archive.exists():
    raise SystemExit("请选择新的输出目录，已有文件不会被覆盖。")
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    subprocess.run(["node", str(sdk / "pack-inspector.cjs"), str(root)], check=True)
    catalog = subprocess.check_output(
        ["node", "-e", "process.stdout.write(JSON.stringify(require('./dream.cjs').catalog()))"],
        cwd=sdk,
    )
    assert len(json.loads(catalog)["furniture"]) == 87
    (root / "catalog.json").write_bytes(catalog)
    # Reuse the exact same polygon/door/stair predicates as the final validator.
    with (root / "inspect.cjs").open("a", encoding="utf8", newline="\n") as f:
        f.write("\nmodule.exports.geometry=E\nmodule.exports.catalog=lib\n")
    (root / "START_HERE.md").rename(root / "INSPECTION.md")
    for name in ("START_HERE.md", "dream.py", "space.cjs", "example.py", "test_kit.py"):
        shutil.copyfile(src / name, root / name)
    for script in ["test_kit.py", "example.py"]:
        subprocess.run([sys.executable, "-B", "-X", "utf8", script], cwd=root, check=True)
    (root / "plan.json").rename(root / "examples" / "studio.json")
    subprocess.run(["node", "inspect.cjs", "examples/studio.json"], cwd=root, check=True)
    shutil.copytree(root, out)
with ZipFile(archive, "x", compression=ZIP_DEFLATED) as z:
    for f in sorted(out.rglob("*")):
        if f.is_file():
            z.write(f, f.relative_to(out).as_posix())
print(archive)
