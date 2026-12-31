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
    sys.argv[1] if len(sys.argv) > 1 else sdk.parents[1] / "dist" / "Dream-Workshop-v0.37-beta"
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
    lib = json.loads(catalog)
    directions = json.loads((src / "orientation.json").read_text("utf8"))
    assert lib["furniture"].keys() == directions.keys()
    for key, entry in lib["furniture"].items():
        entry.update(directions[key])
    (root / "catalog.json").write_text(json.dumps(lib, ensure_ascii=False), encoding="utf8")
    # Reuse the exact same polygon/door/stair predicates as the final validator.
    with (root / "inspect.cjs").open("a", encoding="utf8", newline="\n") as f:
        f.write("\nmodule.exports.geometry=E\nmodule.exports.catalog=lib\n")
    (root / "START_HERE.md").rename(root / "INSPECTION.md")
    for name in (
        "START_HERE.md",
        "RENDER_API.md",
        "dream.py",
        "dream_review.py",
        "test_review.py",
        "setup_render.py",
        "dream_preview.py",
        "dream_render.py",
        "test_render.py",
        "space.cjs",
        "courtyard.py",
        "native_courtyard.py",
        "european_courtyard.py",
        "example.py",
        "test_kit.py",
        "test_preview.py",
    ):
        shutil.copyfile(src / name, root / name)
    start = root / "START_HERE.md"
    start.write_text(start.read_text(encoding="utf8").replace(
        "https://github.com/morty77704/Dream-Workshop/blob/main/sdk/architecture/LOT_GUIDE.md",
        "LOT_GUIDE.md"), encoding="utf8")
    assets = root / "renderer"
    assets.mkdir()
    for name in ("native-architecture.cjs", "native-landscape.cjs", "native-fantasy.cjs", "native-surfaces.cjs", "native-railings.cjs", "graphics.js", "models.json", "lot-scene.js", "scene.js", "compile.cjs", "THREE-LICENSE.txt"):
        shutil.copyfile(sdk / "renderer" / name, assets / name)
    for script in ["test_kit.py", "test_preview.py", "test_render.py", "test_review.py", "example.py"]:
        subprocess.run([sys.executable, "-B", "-X", "utf8", script], cwd=root, check=True)
    (root / "plan.json").rename(root / "examples" / "studio.json")
    subprocess.run(["node", "inspect.cjs", "examples/studio.json"], cwd=root, check=True)
    subprocess.run(
        [
            sys.executable,
            "-B",
            "-X",
            "utf8",
            "dream_preview.py",
            "examples/studio.json",
            "examples/studio.svg",
        ],
        cwd=root,
        check=True,
    )
    subprocess.run(
        [sys.executable, "-B", "-X", "utf8", "courtyard.py", "examples/garden.json"],
        cwd=root, check=True,
    )
    subprocess.run(["node", "inspect.cjs", "examples/garden.json"], cwd=root, check=True)
    subprocess.run(
        [sys.executable, "-B", "-X", "utf8", "dream_preview.py", "examples/garden.json", "examples/garden.svg"],
        cwd=root, check=True,
    )
    svg = (root / "examples/garden.svg").read_text(encoding="utf8")
    assert "rotate(-30" in svg and "rotate(15" in svg
    subprocess.run([sys.executable, "-B", "-X", "utf8", "native_courtyard.py", "examples/native-courtyard.json"],cwd=root,check=True)
    subprocess.run(["node", "inspect.cjs", "examples/native-courtyard.json"],cwd=root,check=True)
    subprocess.run([sys.executable, "-B", "-X", "utf8", "european_courtyard.py", "examples/european-courtyard.json"],cwd=root,check=True)
    subprocess.run(["node", "inspect.cjs", "examples/european-courtyard.json"],cwd=root,check=True)
    shutil.copyfile(sdk / "COMPONENTS.md", root / "COMPONENTS.md")
    shutil.copytree(root, out)
with ZipFile(archive, "x", compression=ZIP_DEFLATED) as z:
    for f in sorted(out.rglob("*")):
        if f.is_file():
            z.write(f, f.relative_to(out).as_posix())
print(archive)
