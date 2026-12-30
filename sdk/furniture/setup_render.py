"""Common browser selection and optional installation for the furniture SDK."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
BROWSER_VAR = "DREAM_CHROMIUM_PATH"


def interpreter(env):
    return env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def explicit_browser(value):
    path = Path(value).expanduser()
    if not path.is_absolute() or not path.is_file() or not os.access(path, os.X_OK):
        raise ValueError(f"{BROWSER_VAR} 请指定本机浏览器可执行文件的绝对路径")
    return str(path)


def installed_browsers():
    if sys.platform == "win32":
        for root in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            if os.environ.get(root):
                for name in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe",
                             "Chromium/Application/chrome.exe"):
                    yield Path(os.environ[root])/name
    else:
        if sys.platform == "darwin":
            for app in ("Google Chrome", "Chromium", "Microsoft Edge"):
                yield Path("/Applications")/(app+".app")/"Contents/MacOS"/app
        for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "microsoft-edge"):
            path = shutil.which(name)
            if path:
                yield Path(path)


def launch_browser(pw):
    """An explicit path takes priority. Never download during rendering."""
    from playwright.sync_api import Error
    args = ["--enable-unsafe-swiftshader"]
    explicit = os.environ.get(BROWSER_VAR)
    if explicit:
        try:
            return pw.chromium.launch(executable_path=explicit_browser(explicit), args=args)
        except Error as exc:
            raise RuntimeError(f"指定的浏览器无法启动，请检查 {BROWSER_VAR} 和系统依赖。{exc}") from exc
    # Playwright may have only its headless shell, only its full browser or both.
    paths = [None, Path(pw.chromium.executable_path), *installed_browsers()]
    attempted, errors = set(), []
    for path in paths:
        if path is not None and (not path.is_file() or path in attempted):
            continue
        attempted.add(path)
        try:
            kwargs = {} if path is None else {"executable_path": str(path)}
            return pw.chromium.launch(args=args, **kwargs)
        except Error as exc:
            errors.append(str(exc).splitlines()[0])
    raise RuntimeError("没有可启动的浏览器，请设置 DREAM_CHROMIUM_PATH 或运行 setup_render.py。\n"
                       + "\n".join(errors))


def smoke():
    # Both the commission archive and a source checkout lack examples/chair.json.
    from furniture import Furniture
    sample = Furniture("渲染自检").material("木", "#B08251", "wood")
    sample.box("木", (.32, .28, .32), (0, .14, 0))
    with tempfile.TemporaryDirectory() as folder:
        sample.render(folder, angle=30, width=320, height=320)
        if not any(p.stat().st_size > 1000 for p in Path(folder).glob("*.png")):
            raise RuntimeError("未生成有效预览")


def probe(exe, environ):
    return subprocess.run(
        [str(exe), "-B", "-X", "utf8", "-c", "from setup_render import smoke; smoke()"],
        cwd=ROOT, env=environ, capture_output=True, encoding="utf8", errors="replace",
    )


def installation_env(browser=None, mirror=None):
    env = os.environ.copy()
    if browser:
        env[BROWSER_VAR] = browser
    if env.get(BROWSER_VAR):
        env[BROWSER_VAR] = explicit_browser(env[BROWSER_VAR])
    if mirror:
        u = urlsplit(mirror)
        if (u.scheme != "https" or not u.hostname or u.username is not None or u.password is not None
                or u.query or u.fragment or any(c.isspace() for c in mirror)):
            raise ValueError("--mirror 请指定受信任的 HTTPS 镜像根地址，不要附带凭据或查询参数")
        env["PLAYWRIGHT_CHROMIUM_DOWNLOAD_HOST"] = env["PLAYWRIGHT_DOWNLOAD_HOST"] = mirror.rstrip("/")
    return env


def ready(exe, env):
    print("三维渲染自检通过。后续运行脚本请使用以下解释器")
    print(exe)
    if env.get(BROWSER_VAR):
        print("后续进程请保持此环境变量")
        print(BROWSER_VAR + "=" + env[BROWSER_VAR])
    return exe


def setup(env=None, check=False, with_deps=False, browser=None, mirror=None):
    if sys.version_info < (3, 10):
        raise ValueError("需要 Python 3.10+")
    config = installation_env(browser, mirror)
    folder = Path(env).resolve() if env else ROOT/".venv"
    exe = interpreter(folder)
    exists = (folder/"pyvenv.cfg").is_file()
    candidates = ([exe] if exists and exe.is_file() else [])
    if env is None and Path(sys.executable) not in candidates:
        candidates.append(Path(sys.executable))
    errors = []
    for candidate in candidates:
        result = probe(candidate, config)
        if result.returncode == 0:
            return ready(candidate, config)
        errors.append(result.stderr[-1400:])
    if check:
        raise RuntimeError("只检查模式未安装任何依赖。\n" + ("\n".join(errors) or "指定的虚拟环境不存在"))
    if not exists:
        if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
            raise ValueError("目录非空且不是虚拟环境，请用 --venv 指定新目录")
        subprocess.run([sys.executable, "-m", "venv", str(folder)], check=True)
    # Only install packages in an isolated environment.
    subprocess.run([str(exe), "-c",
                    "import sys; sys.exit(int(sys.prefix==sys.base_prefix or sys.version_info<(3,10)))"],
                   check=True)
    if subprocess.run([str(exe), "-c", "import playwright.sync_api"], capture_output=True).returncode:
        subprocess.run([str(exe), "-m", "pip", "install", "--timeout", "120", "playwright==1.64.1"],
                       check=True)
    result = probe(exe, config)
    if result.returncode and with_deps:
        subprocess.run([str(exe), "-m", "playwright", "install-deps", "chromium"], env=config, check=True)
        result = probe(exe, config)
    if result.returncode and not config.get(BROWSER_VAR):
        print("现有浏览器未通过自检，准备下载 Chromium。")
        subprocess.run([str(exe), "-m", "playwright", "install", "chromium", "--only-shell"],
                       env=config, check=True)
        result = probe(exe, config)
    if result.returncode:
        raise RuntimeError(result.stderr[-1500:])
    return ready(exe, config)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="优先复用现有浏览器，必要时再安装并实测渲染")
    parser.add_argument("--venv", type=Path, help="指定独立虚拟环境，默认先复用现有环境")
    parser.add_argument("--browser", "--executable-path", help="指定本机 Chrome / Chromium / Edge 可执行文件绝对路径")
    parser.add_argument("--mirror", help="安装 Chromium 时使用的受信任 HTTPS 镜像根地址")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="只试渲染，不安装")
    group.add_argument("--with-deps", action="store_true", help="必要时安装系统依赖，可能要求管理员权限")
    args = parser.parse_args()
    try:
        setup(args.venv, args.check, args.with_deps, args.browser, args.mirror)
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"渲染环境未就绪。{exc}\n请检查 Python、浏览器路径和系统依赖。下载失败可使用 --mirror。\n")
