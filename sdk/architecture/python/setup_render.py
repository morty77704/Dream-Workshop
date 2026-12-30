"""Provision and verify an isolated Playwright runtime for the optional renderer."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def interpreter(env):
    return env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def setup(env, check=False, with_deps=False):
    if sys.version_info < (3, 10):
        raise ValueError("需要 Python 3.10+")
    if not shutil.which("node"):
        raise ValueError("请先安装 Node.js 18+ 并使 node 命令可用")
    subprocess.run(
        ["node", "-e", "process.exit(+process.versions.node.split('.')[0]<18?1:0)"], check=True
    )
    exe = interpreter(env)
    if not (env / "pyvenv.cfg").is_file():
        if check:
            raise ValueError("找不到渲染环境，请先运行 python setup_render.py")
        if env.exists() and (not env.is_dir() or any(env.iterdir())):
            raise ValueError("目录非空且不是虚拟环境，请用 --venv 指定新目录")
        subprocess.run([sys.executable, "-m", "venv", str(env)], check=True)
    # Never fall back to installing packages into the host interpreter.
    subprocess.run(
        [
            str(exe),
            "-c",
            "import sys; sys.exit(int(sys.prefix==sys.base_prefix or sys.version_info<(3,10)))",
        ],
        check=True,
    )
    if not check:
        subprocess.run(
            [str(exe), "-m", "pip", "install", "--timeout", "120", "playwright==1.64.1"], check=True
        )
        install = [str(exe), "-m", "playwright", "install"]
        if with_deps:
            install.append("--with-deps")
        subprocess.run([*install, "chromium"], check=True)
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(
            [
                str(exe),
                "-B",
                "-X",
                "utf8",
                "dream_render.py",
                "examples/tea.json",
                "--floor",
                "1",
                "--width",
                "480",
                "--height",
                "360",
                "-o",
                td,
            ],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            check=True,
        )
        if not any(f.stat().st_size > 1000 for f in Path(td).glob("*.png")):
            raise RuntimeError("未生成有效预览")
    print("三维渲染自检通过。请用以下解释器运行自己的脚本")
    print(exe)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="创建或复用虚拟环境并渲染测试场景")
    parser.add_argument("--venv", type=Path, default=ROOT / ".venv")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="只检查，不安装")
    group.add_argument(
        "--with-deps", action="store_true", help="另装 Chromium 系统依赖，可能要求管理员权限"
    )
    args = parser.parse_args()
    try:
        setup(args.venv.resolve(), args.check, args.with_deps)
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(
            1,
            f"渲染环境未就绪。{exc}\n请检查 Python 3.10+、venv、Node.js 18+、网络与 Chromium 系统依赖。"
            "Linux 缺少 venv 时可安装 python3-venv。建房与平面预览仍可单独使用。\n",
        )
