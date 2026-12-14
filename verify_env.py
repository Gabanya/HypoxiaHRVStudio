"""Launcher v1.0 — Windows project launcher. Only explicit setup installs packages."""
import ctypes
import base64
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import sysconfig
import tempfile

ROOT = Path(__file__).absolute().parent
SCRIPT = ROOT / "verify_env.py"


class Problem(Exception):
    pass


def require(ok, message):
    if not ok:
        raise Problem(message)


def local(value):
    require(isinstance(value, str) and value and ":" not in value, "Invalid path")
    path = Path(value)
    require(not path.anchor and ".." not in path.parts and path.parts, "Use relative paths")
    result = ROOT
    for part in path.parts:
        require(not part.endswith((" ", ".")) and not Path(part).is_reserved(), "Invalid path")
        result /= part
        reject_link(result)
    require(result.resolve() == result, "Redirected path")
    return result


def reject_link(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    require(not path.is_symlink() and not getattr(info, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT, "Redirected path")


def configuration():
    for path in (*reversed(ROOT.parents), ROOT, SCRIPT):
        reject_link(path)
    cfg = local("launcher_config.json")
    require(cfg.is_file(), "Missing launcher_config.json (see example)")
    raw = cfg.read_bytes()
    c = json.loads(raw.decode("utf-8-sig"))
    env = local(c["environment"])
    require(env.parent == ROOT and re.fullmatch(r"[.\w-]+", env.name)
            and not env.name.endswith(".") and env.name.lower() != ".git", "Invalid environment")
    return c, env, raw


def profile():
    c, env, raw = configuration()
    require(isinstance(c, dict) and set(c) - {"wheelhouse", "allowed_helpers"} == {
        "environment", "python", "architecture", "requirements", "entry", "imports", "installer"
    }, "Invalid configuration keys")
    require(c["installer"] == "pip", "Only pip setup is available")
    helpers = c.get("allowed_helpers", [])
    require(isinstance(helpers, list) and all(isinstance(h, str) and
            re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", h) for h in helpers), "Invalid helpers")
    require(isinstance(c["imports"], list) and c["imports"] and all(
        isinstance(m, str) and all(part.isidentifier() for part in m.split("."))
        for m in c["imports"]), "Invalid critical modules")
    req, entry = local(c["requirements"]), local(c["entry"])
    if "wheelhouse" in c:
        folder = local(c["wheelhouse"])
        require(folder.is_dir() and not folder.is_relative_to(env), "Invalid wheelhouse")
        for item in folder.iterdir():
            reject_link(item)
            require(item.is_file() and item.suffix == ".whl", "Expected local wheels only")
    require(entry.suffix == ".py" and entry != SCRIPT and entry.is_file()
            and not entry.is_relative_to(env), "Invalid application entry")
    require(req.is_file() and not req.is_relative_to(env), "Missing dependency list")
    data = req.read_bytes()
    pins = {}
    for number, line in enumerate(data.decode("utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([a-zA-Z0-9][\w.-]*)==([0-9][\w.!+-]*)", line, re.ASCII)
        require(match, f"Expected name==version at line {number}")
        name = re.sub(r"[-_.]+", "-", match[1]).lower()
        require(name not in pins, f"Duplicate pin at line {number}")
        pins[name] = match[2]
    require(pins, "Empty dependency list")
    digest = hashlib.sha256(data).hexdigest()
    key = hashlib.sha256(raw + SCRIPT.read_bytes() + digest.encode()).hexdigest()
    return c, env, req, entry, pins, key


def runtime(c):
    version = ".".join(map(str, sys.version_info[:3]))
    arch = sysconfig.get_platform()
    require(version == c["python"] and arch == c["architecture"],
            f"Wrong Python or architecture: found {version} {arch}, see launcher_config.json")


def pip_command():
    args = [sys.executable, "-I", "-B"]
    if importlib.util.find_spec("pip"):
        return args + ["-m", "pip"]
    # Read the interpreter's bundled wheel without installing into a pip-less venv.
    import ensurepip
    wheels = list((Path(ensurepip.__file__).parent / "_bundled").glob("pip-*.whl"))
    require(len(wheels) == 1, "Local pip or a bundled pip wheel is required")
    code = "import sys,runpy;sys.path.insert(0,sys.argv.pop(1));runpy.run_module('pip',run_name='__main__')"
    return args + ["-c", code, str(wheels[0])]


def pip_run(*args):
    cmd = pip_command() + ["--isolated", "--disable-pip-version-check", "--no-cache-dir", *args]
    child = {k: v for k, v in os.environ.items() if not k.startswith("PIP_")}
    child["PIP_CONFIG_FILE"] = os.devnull
    with tempfile.TemporaryDirectory(dir=sys.prefix, prefix=".launcher-pip-") as scratch:
        child.update(TMP=scratch, TEMP=scratch, TMPDIR=scratch)
        result = subprocess.run(cmd, cwd=ROOT, env=child, close_fds=False,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    require(result.returncode == 0, f"pip {args[0]} failed (exit {result.returncode})")


def integrity(dist, env, name):
    files = dist.files
    require(files and dist.read_text("RECORD"), f"{name}: missing RECORD")
    skipped = checked = 0
    for item in files:
        if not item.hash:
            skipped += 1
            continue
        target = item.locate().resolve()
        require(target.is_relative_to(env) and target.is_file(), f"{name}: missing or external file")
        require(item.hash.mode == "sha256", f"{name}: unsupported RECORD hash")
        with target.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").digest()
        actual = base64.urlsafe_b64encode(digest).decode().rstrip("=")
        require(actual == item.hash.value, f"{name}: damaged file (RECORD mismatch)")
        checked += 1
    require(checked, f"{name}: no verifiable files")
    return skipped


def verify(c, env, pins, full):
    from importlib.metadata import distribution, distributions, PackageNotFoundError
    skipped = 0
    if full:
        allowed = {re.sub(r"[-_.]+", "-", h).lower() for h in c.get("allowed_helpers", [])}
        seen = set()
        for package in distributions():
            name = re.sub(r"[-_.]+", "-", package.name).lower()
            require(name not in seen, f"Duplicate package: {name}")
            require(name in pins or name in allowed, f"Unexpected package: {name}")
            seen.add(name)
    for name, expected in pins.items():
        try:
            dist = distribution(name)
        except PackageNotFoundError:
            raise Problem(f"Missing package: {name}=={expected}") from None
        require(Path(dist.locate_file("")).resolve().is_relative_to(env), f"{name}: external package")
        require(dist.version == expected, f"{name}: expected {expected}, found {dist.version}")
        if full:
            skipped += integrity(dist, env, name)
    for name in c["imports"]:
        try:
            module = importlib.import_module(name)
        except (Exception, SystemExit) as exc:
            raise Problem(f"Import failed: {name} ({type(exc).__name__})") from None
        origin = getattr(module, "__file__", None)
        require(origin and Path(origin).resolve().is_relative_to(env), f"{name}: invalid module location")
    if full:
        pip_run("check")
        print(f"pip check OK; RECORD entries without hash: {skipped}")


def acquire(env):
    # A named kernel object survives while any participating process holds it.
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateEventW.restype = ctypes.c_void_p
    key = hashlib.sha256(os.fsencode(os.path.normcase(env))).hexdigest()
    ctypes.set_last_error(0)
    handle = kernel.CreateEventW(None, True, False, "Global\\Launcher-" + key)
    require(handle and ctypes.get_last_error() != 183, "Environment busy or lock unavailable")
    os.set_handle_inheritable(handle, True)
    # Windows releases the handle on exit, including forced termination.


def report_partial(env):
    import msvcrt

    def unreadable(error):
        raise error

    logical = allocated = 0
    seen = set()
    try:
        for folder, dirs, files in os.walk(env, onerror=unreadable):
            for name in dirs + files:
                reject_link(Path(folder) / name)
            for name in files:
                path = Path(folder) / name
                info = path.stat()
                logical += info.st_size
                identity = (info.st_dev, info.st_ino)
                if identity in seen:
                    continue
                seen.add(identity)
                with path.open("rb") as stream:
                    handle = ctypes.c_void_p(msvcrt.get_osfhandle(stream.fileno()))
                    data = ctypes.create_string_buffer(24)
                    if not ctypes.windll.kernel32.GetFileInformationByHandleEx(handle, 1, data, 24):
                        raise ctypes.WinError()
                    allocated += int.from_bytes(data.raw[:8], "little")
    except (OSError, Problem):
        logical = allocated = "unknown"
    print(f"Partial or interrupted environment {env.name}: logical={logical}, allocated={allocated} bytes")


def invalidate(env):
    stamp = local(str(Path(env.name) / ".launcher-full.sha256"))
    if stamp.exists():
        require(stamp.is_file() and stamp.stat().st_nlink == 1 and stamp.stat().st_size == 64
                and re.fullmatch(rb"[0-9a-f]{64}", stamp.read_bytes()), "Unknown marker, inspect manually")
        stamp.unlink()


def begin_check(env, key):
    invalidate(env)
    with tempfile.NamedTemporaryFile(dir=env, prefix=".launcher-pending-", delete=False) as out:
        out.write(key.encode())
        return Path(out.name)


def main(mode, expected=None):
    c, env, req, entry, pins, key = profile()
    require(expected is None or expected == env, "Environment changed")
    exe = local(str(Path(env.name) / "Scripts" / "python.exe"))
    local(str(Path(env.name) / "Lib" / "site-packages"))
    stamp = local(str(Path(env.name) / ".launcher-full.sha256"))
    if mode == "setup" and env.exists():
        print("Existing environment: full check only. For repair select a new environment.")
        mode = "full"
    setup = mode == "setup"
    pending = None
    if setup:
        runtime(c)
        require(not env.exists(), "Use a fresh environment name for setup or repair")
        print("Create a new local venv and install pinned wheels?",
              "Offline wheelhouse." if "wheelhouse" in c else "Network access possible.")
        require(input("Type INSTALL to confirm: ") == "INSTALL", "Setup cancelled")
        require(not env.exists() and profile()[-1] == key, "Setup inputs changed")
        env.mkdir()
        reject_link(env)
        pending = begin_check(env, key)
        subprocess.run([sys.executable, "-I", "-B", "-m", "venv", "--without-pip", env],
                       check=True, close_fds=False)

    require(exe.is_file() and exe.resolve() == exe, "Missing or redirected venv interpreter")
    cfg = env / "pyvenv.cfg"
    reject_link(cfg)
    require(cfg.is_file() and cfg.resolve() == cfg, "Missing or redirected pyvenv.cfg")
    settings = [line.partition("=")[2].strip().lower()
                for line in cfg.read_text(encoding="utf-8-sig").splitlines()
                if line.partition("=")[0].strip().lower() == "include-system-site-packages"]
    require(settings == ["false"], "Expected exactly one include-system-site-packages=false")
    if not sys.flags.no_site:
        require(mode in ("start", "check", "full", "install"), "Unknown mode")
        runtime(c)
        require(Path(sys.prefix).resolve() == env and sys.prefix != sys.base_prefix
                and Path(sys.executable).resolve() == exe, "Wrong virtual environment")
        if mode == "install":
            require(len(sys.argv) == 3 and sys.argv[2] == key and
                    sys.stdin.readline().strip() == "INSTALL", "Missing setup authorization")
            source = ["--no-index", "--find-links", str(local(c["wheelhouse"]))] if "wheelhouse" in c else []
            pip_run("install", "--no-deps", "--only-binary=:all:", *source,
                    *(f"{name}=={version}" for name, version in pins.items()))
        full = mode in ("full", "install")
        if not full:
            require(stamp.is_file() and stamp.resolve() == stamp and stamp.read_bytes() == key.encode(),
                    "Missing full check or changed inputs. Run START.bat --full")
        verify(c, env, pins, full)
        require(profile()[-1] == key, "Inputs changed during verification")
        print("Environment OK", flush=True)
        return

    require(mode in ("start", "check", "full", "setup"), "Unknown launcher mode")
    require(stamp.resolve() == stamp, "Redirected verification marker")
    if mode == "full":
        pending = begin_check(env, key)
    args = ["install", key] if setup else [mode]
    try:
        result = subprocess.run([exe, "-I", "-B", SCRIPT, *args], cwd=ROOT,
                                close_fds=False, input=b"INSTALL\n" if setup else None)
        if result.returncode:
            raise SystemExit(result.returncode)
        require(profile()[-1] == key, "Inputs changed during verification")
        if pending:
            reject_link(pending)
            require(pending.read_bytes() == key.encode(), "Pending marker changed")
            os.replace(pending, stamp)
    finally:
        if pending and pending.exists() and not setup:
            reject_link(pending)
            if pending.read_bytes() == key.encode():
                pending.unlink()
    if mode == "start":
        return exe, entry


def dispatch(mode):
    if not sys.flags.no_site:
        return main(mode)
    _, env, _ = configuration()
    acquire(env)
    if env.is_dir():
        leftovers = [p for p in env.iterdir()
                     if p.name.startswith((".launcher-pending-", ".launcher-pip-"))]
        if leftovers:
            print(f"Possible launcher leftovers: {len(leftovers)}. Review manually.")
            if not (env / ".launcher-full.sha256").exists():
                report_partial(env)
    try:
        return main(mode, env)
    except BaseException:
        invalidate(env)
        if mode == "setup" and env.is_dir():
            report_partial(env)
        raise


if __name__ == "__main__":
    try:
        app = dispatch(sys.argv[1])
    except Problem as exc:
        sys.exit(f"Launcher: {exc}. See README.md")
    except Exception as exc:
        sys.exit(f"Launcher: configuration or environment error ({type(exc).__name__}). See README.md")
    if app:
        raise SystemExit(subprocess.run(app, cwd=ROOT, close_fds=False).returncode)
