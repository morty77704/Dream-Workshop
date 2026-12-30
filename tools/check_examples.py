"""Check the published index and examples with Python 3.10+. No rendering."""
from pathlib import Path
import json

root = Path(__file__).resolve().parents[1]
catalog = root / "catalog"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def main():
    index = read(catalog / "index.json")
    items = {}
    for group in index["furniture"].values():
        part = read(catalog / group["file"])
        check(len(part) == group["count"], group)
        check(not items.keys() & part.keys(), "Duplicate furniture ID")
        items.update(part)

    materials = {}
    for key in ("walls", "floors", "facades"):
        rows = read(catalog / index[key])
        materials[key] = {r["id"]: len(r["variants"]) for r in rows}
        check(len(materials[key]) == len(rows), key)

    def style(key, value):
        check(0 <= value["v"] < materials[key].get(value["id"], 0), (key, value))

    fixtures = read(catalog / index["fixtures"])
    houses = sorted((root / "examples/houses").glob("*/house.json"))
    check(houses, "Missing examples")
    count = 0
    for house in houses:
        data = read(house)
        check(data["version"] == 20, house)
        check((house.parent / "outside.jpg").is_file(), house)
        for i, level in enumerate(data["levels"], 1):
            check((house.parent / f"floor-{i}.jpg").is_file(), house)
            for row in level["items"]:
                item = items[str(row[0])]
                check(len(row) in (7, 8), row)
                if len(row) == 8:
                    check(row[7] in {v["key"] for v in item["variants"]}, row)
                count += 1
            for key in ("doors", "windows"):
                for part in level["room"].get(key, []):
                    check(part["kind"] in fixtures[key], part)
            for rail in level["room"].get("railings", []):
                check(rail[2] in fixtures["railings"], rail)
            finishes = level["finishes"]
            for key in ("walls", "floors"):
                for part in finishes[key]:
                    style(key, part["style"])
            facade = finishes["facade"]
            style("facades", facade["base"])
            for face in facade["faces"]:
                style("facades", face["style"])
    print(f"OK: {len(items)} catalog items, {len(houses)} houses, {count} placements")


if __name__ == "__main__":
    main()
