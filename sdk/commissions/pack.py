"""Build the portable commission kit from public Workshop inputs only."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

here = Path(__file__).resolve().parent
root = here.parents[1]
furniture = root / "sdk/furniture"
out = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "dist/Dream-Commission-v0.33.1.zip"
out.parent.mkdir(exist_ok=True, parents=True)
catalog = {}
for file in sorted((root / "catalog/furniture").glob("*.json")):
    catalog.update(json.loads(file.read_text("utf8")))
assert len(catalog) == 87
with ZipFile(out, "x", compression=ZIP_DEFLATED) as archive:
    for name in ["commission.py", "README.md", "BUILDER.md", "DESIGNER.md"]:
        archive.write(here / name, name)
    archive.writestr("catalog.json", json.dumps({"furniture": catalog}, ensure_ascii=False))
    for name in ["audit.py", "furniture.py", "surfaces.py", "review.py", "contact.js", "setup_render.py",
                 "review.html", "viewer.html", "viewer.js", "three.min.js", "THREE-LICENSE.txt",
                 "QUALITY.md", "AUDIT.md", "examples.py", "night.py", "garden.py",
                 "skills/dream-art-review/SKILL.md", "skills/dream-art-review/agents/openai.yaml"]:
        archive.write(furniture / name, name)
    archive.write(furniture / "README.md", "MODELING.md")
print(out)
