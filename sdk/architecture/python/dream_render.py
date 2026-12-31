"""Offline PNG views for dream/1 and dream-render/1. See RENDER_API.md."""

import argparse
import base64
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

from dream import House, _run, _number

_ASSETS = Path(__file__).resolve().parent / "renderer"


def _cameras(camera, counts, batch):
    if batch:
        for angle in (45, 135, 225, 315):
            yield dict(view="exterior", floor=None, roomIndex=None, angle=angle, zoom=1)
        for floor in range(1, len(counts) + 1):
            for view, angle in (("floor", 45), ("top", 0)):
                yield dict(view=view, floor=floor, roomIndex=None, angle=angle, zoom=1)
        return

    if not isinstance(camera, dict) or set(camera) != {
        "view",
        "floor",
        "roomIndex",
        "angle",
        "zoom",
    }:
        raise ValueError("请使用 render_request() 提供完整镜头参数")
    view, floor, index = camera["view"], camera["floor"], camera["roomIndex"]
    if view not in ("exterior", "floor", "top", "room"):
        raise ValueError("不支持此视图")
    if view == "exterior":
        if floor is not None:
            raise ValueError("外观不指定楼层")
    elif type(floor) is not int or not 1 <= floor <= len(counts):
        raise ValueError("楼层号从 1 开始")
    if view == "room":
        if type(index) is not int or not 0 <= index < len(counts[floor - 1]):
            raise ValueError("房间下标从 0 开始")
    elif index is not None:
        raise ValueError("仅单间可指定房间下标")
    if _number(camera["zoom"]) <= 0:
        raise ValueError("zoom 须为正数")
    yield dict(camera, angle=_number(camera["angle"]) % 360)


def _filename(camera):
    view, floor, index = camera["view"], camera["floor"], camera["roomIndex"]
    parts = [view] if floor is None else [f"F{floor:02d}", view]
    if index is not None:
        parts.append(f"{index:02d}")
    parts.append(f"{camera['angle']:g}deg")
    if camera["zoom"] != 1:
        parts.append(f"{camera['zoom']:g}x")
    return "-".join(parts) + ".png"


def _capture(data, cameras, width, height, staging):
    try:
        from playwright.sync_api import sync_playwright, Error
    except ImportError as exc:
        raise RuntimeError("请先运行 python setup_render.py，再用虚拟环境中的 Python 运行") from exc

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, args=["--enable-unsafe-swiftshader"])
            try:
                page = browser.new_page(offline=True, service_workers="block")
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                for script in ("native-architecture.cjs", "native-landscape.cjs", "native-fantasy.cjs", "native-surfaces.cjs", "native-railings.cjs", "graphics.js", "lot-scene.js", "scene.js"):
                    source=(_ASSETS / script).read_text("utf8")
                    if script=="graphics.js":source=source.replace("globalThis.DreamGraphics={shell:", "globalThis.DreamGraphics={Tfull:fs,shell:")
                    page.add_script_tag(content=source)
                if errors:
                    raise RuntimeError("WebGL2 初始化失败 " + errors[0])
                page.evaluate("data => window.initDream(data)", data)
                for camera in cameras:
                    encoded = page.evaluate(
                        "options => window.renderDream(options)",
                        dict(camera=camera, width=width, height=height),
                    )
                    if not encoded or errors:
                        raise RuntimeError("渲染失败 " + str(errors[:1]))
                    raw = base64.b64decode(encoded, validate=True)
                    if not raw.startswith(b"\x89PNG\r\n\x1a\n") or raw[16:24] != struct.pack(
                        ">II", width, height
                    ):
                        raise RuntimeError("PNG 尺寸或格式异常")
                    (staging / _filename(camera)).write_bytes(raw)
            finally:
                browser.close()
    except Error as exc:
        raise RuntimeError(
            "请检查 Chromium、WebGL2 和系统依赖。可运行 "
            "python setup_render.py 或使用 preview_2d()。\n" + str(exc)[:900]
        ) from exc


def _save(src, out, overwrite=False):
    if overwrite:
        target = out / src.name
        src.replace(target)
        return target
    # Never silently overwrite a previous design iteration.
    i = 1
    while True:
        target = out / (src.name if i == 1 else f"{src.stem}-{i}.png")
        try:
            with target.open("xb") as stream:
                stream.write(src.read_bytes())
            return target
        except FileExistsError:
            i += 1


def render(request, output="renders", *, width=1280, height=960, batch=False, overwrite=False):
    """Compile once, then share one offline Chromium context across views."""
    if not isinstance(request, dict) or request.get("format") != "dream-render/1":
        raise ValueError("需要 dream-render/1 请求")
    if not isinstance(request.get("plan"), dict) or request["plan"].get("format") != "dream/1":
        raise ValueError("需要 dream/1 设计稿")
    if not all(type(n) is int and 256 <= n <= 4096 for n in (width, height)):
        raise ValueError("图片宽高须为 256 到 4096 的整数")
    data = _run("renderer/compile.cjs", [], request["plan"])
    cameras = list(_cameras(request.get("camera"), data["counts"], batch))
    library = json.loads((_ASSETS / "models.json").read_text("utf8"))
    ids = {str(row[0]) for level in data["project"]["levels"] for row in level["items"]}
    ids.update(str(row[0]) for row in data["project"].get("lot", {}).get("items", []))
    data["models"] = {key: library[key] for key in ids}
    del library
    out = Path(output)
    if type(overwrite) is not bool:
        raise ValueError("overwrite 必须是布尔值")
    # Same volume for atomic replacement, after all frames have succeeded.
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as temp:
        staging = Path(temp)
        _capture(data, cameras, width, height, staging)
        return [_save(staging / _filename(c), out, overwrite) for c in cameras]


def main():
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="从 dream/1 或 dream-render/1 生成离线实景 PNG")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--output", "-o", default="renders", help="输出目录")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=960)
    parser.add_argument(
        "--overwrite", action="store_true", help="按镜头文件名替换同名图，默认保留历史"
    )
    parser.add_argument("--floor", type=int, help="楼层号，从 1 开始")
    parser.add_argument("--room", type=int, help="本层 rooms 下标，从 0 开始")
    parser.add_argument("--view", choices=["exterior", "floor", "top", "room"])
    parser.add_argument("--angle", type=float)
    parser.add_argument("--zoom", type=float)
    args = vars(parser.parse_args())
    path = args.pop("plan")
    options = {k: args.pop(k) for k in ("output", "width", "height", "overwrite")}
    camera = {k: v for k, v in args.items() if v is not None}
    try:
        data = json.loads(path.read_text("utf-8-sig"))
        if isinstance(data, dict) and data.get("format") == "dream-render/1":
            if camera:
                parser.error("镜头已包含在请求文件中")
            paths = render(data, **options)
        else:
            house = House.load(path)
            if "room" in camera:
                floor, index = camera.get("floor"), camera["room"]
                if not floor or not 1 <= floor <= len(house.floors):
                    parser.error("--room 需要有效的 --floor")
                rooms = house.floors[floor - 1].rooms
                if not 0 <= index < len(rooms):
                    parser.error("--room 是本层从 0 开始的房间下标")
                camera["room"] = rooms[index]
            paths = house.render(**options, **camera)
        for saved in paths:
            print(saved)
    except (
        OSError,
        ValueError,
        RuntimeError,
        KeyError,
        TypeError,
        IndexError,
        AttributeError,
    ) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
