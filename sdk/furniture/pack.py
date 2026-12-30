"""Build and smoke-test the self-contained public furniture kit."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

src = Path(__file__).resolve().parent
out = Path(
    sys.argv[1] if len(sys.argv) > 1 else src.parents[1] / "dist/Dream-Furniture-v0.30"
).resolve()
archive = out.parent / (out.name + ".zip")
if out.exists() or archive.exists():
    raise SystemExit("请选择新目录，已有文件不会覆盖。")
with TemporaryDirectory() as td:
    work = Path(td)
    for name in (
        "README.md",
        "furniture.py",
        "examples.py",
        "setup_render.py",
        "test_furniture.py",
        "viewer.html",
        "viewer.js",
        "three.min.js",
        "THREE-LICENSE.txt",
    ):
        shutil.copyfile(src / name, work / name)
    for args in [["test_furniture.py"], ["examples.py", "--render", "-o", "."]]:
        subprocess.run(
            [sys.executable, "-B", "-X", "utf8", *args],
            cwd=work,
            check=True,
            env={**os.environ, "DREAM_TEST_WEBGL": "1"},
        )
    assert len(list((work / "renders").glob("*.png"))) == 6
    shutil.copytree(work, out)
with ZipFile(archive, "x", compression=ZIP_DEFLATED) as z:
    for f in sorted(out.rglob("*")):
        if f.is_file():
            z.write(f, f.relative_to(out).as_posix())
print(archive)
