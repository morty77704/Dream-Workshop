"""Compare up to three revisions from the same five camera angles."""

import argparse
from pathlib import Path

from furniture import Furniture, _html, _name, _require, _save


def review(
    objects,
    output="review",
    *,
    labels=None,
    palette="原色",
    png=False,
    overwrite=False,
    contacts=None,
):
    """Write an offline review page and optionally a single PNG contact sheet."""
    items = [obj if isinstance(obj, Furniture) else Furniture.load(obj) for obj in objects]
    _require(1 <= len(items) <= 3, "请按先后顺序提供 1–3 版作品")
    if labels is None:
        labels = [f"版本 {i+1}" for i in range(len(items))]
    _require(
        isinstance(labels, (list, tuple)) and len(labels) == len(items) and all(map(_name, labels)),
        "每版需要一个简短标签",
    )
    reports = [o.inspect() for o in items]
    for report in reports:
        _require(report["ok"], " / ".join(report["errors"]))
    _require(
        _name(palette) and all(palette == "原色" or palette in o.data["palettes"] for o in items),
        "请选择各版共有的配色",
    )
    html = _html(
        items, review=dict(labels=labels, palette=palette, sizes=[r["size"] for r in reports])
    )
    page_path = Path(output) / "review.html"
    png_path = Path(output) / "review.png"
    _require(
        contacts is None or (isinstance(contacts, dict) and png and len(items) == 1),
        "结构检查需要单件 PNG",
    )
    if png and not overwrite and png_path.exists():
        raise FileExistsError(png_path)
    files = [_save(page_path, html.encode(), overwrite)]
    if png:
        try:
            from playwright.sync_api import sync_playwright
            from setup_render import launch_browser
        except ImportError as e:
            raise RuntimeError(
                f"已生成 {page_path}，生成 PNG 前请运行 python setup_render.py"
            ) from e
        with sync_playwright() as pw:
            browser = launch_browser(pw)
            page = browser.new_page(
                viewport={"width": 1650, "height": 840},
                device_scale_factor=1.6 if contacts is not None else 1,
                offline=True,
                service_workers="block",
            )
            page.set_content(html)
            page.wait_for_function("window.reviewReady !== undefined", timeout=120000)
            _require(page.evaluate("window.reviewReady"), "对照图生成失败，请检查 WebGL 2")
            if contacts is not None:
                js = Path(__file__).with_name("contact.js").read_text("utf8")
                contacts.update(page.evaluate(js, 0.0015))
            files.append(_save(png_path, page.locator("main").screenshot(), overwrite))
            browser.close()
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="生成同一作品的五角度自检或多版对照")
    parser.add_argument("files", nargs="+")
    parser.add_argument("-o", "--output", default="review")
    parser.add_argument("--palette", default="原色")
    parser.add_argument("--png", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    try:
        for f in review(
            args.files, args.output, palette=args.palette, png=args.png, overwrite=args.overwrite
        ):
            print(f)
    except (OSError, ValueError, RuntimeError) as e:
        parser.error(str(e))
