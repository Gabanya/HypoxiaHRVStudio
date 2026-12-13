"""Offline startup check for the pinned local environment."""
from hashlib import sha256
from base64 import urlsafe_b64encode
from importlib import import_module
from importlib.metadata import distribution
import os
from pathlib import Path
import runpy
import subprocess
import sys

base = Path(__file__).resolve().parent
env = base / ".venv-dev"
if sys.version_info[:3] != (3, 12, 10) or Path(sys.prefix).resolve() != env:
    sys.exit("Expected local .venv-dev with Python 3.12.10")

aliases = {"python-dateutil": "dateutil", "pillow": "PIL", "fonttools": "fontTools"}


def integrity(dist):
    # Check installed package payloads, excluding regenerated console launchers.
    if not dist.files:
        raise ValueError("Missing RECORD")
    for entry in dist.files:
        if not entry.hash or entry.parts[0] == "..":
            continue
        path = entry.locate()
        if not path.resolve().is_relative_to(env):
            raise ValueError("External package file")
        actual = urlsafe_b64encode(sha256(path.read_bytes()).digest()).decode().rstrip("=")
        if entry.hash.mode != "sha256" or actual != entry.hash.value:
            raise ValueError(f"Damaged file: {entry}")


def verify(full):
    lock = (base / "requirements.txt").read_bytes()
    digest = sha256(lock).hexdigest()
    stamp = env / "requirements.sha256"
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    pins = lock.decode("ascii").splitlines()
    if len(set(line.split("==")[0].lower() for line in pins)) != 27 or len(pins) != 27:
        raise ValueError("Expected 27 unique package pins in requirements.txt")
    for line in pins:
        package, expected = line.split("==")
        try:
            dist = distribution(package)
            if dist.version != expected:
                raise ValueError(f"expected {expected}, found {dist.version}")
            name = aliases.get(package, package.lower().replace("-", "."))
            module = import_module(name)
            if not Path(module.__file__).resolve().is_relative_to(env):
                raise ValueError("Module outside local environment")
            if package == "mutagen":
                from mutagen import File
                import_module("mutagen.mp3")
            if full:
                integrity(dist)
        except Exception as exc:
            raise RuntimeError(f"{package}: {type(exc).__name__}: {exc}") from exc
    if full or not stamp.exists() or stamp.read_text("ascii") != digest:
        subprocess.run([sys.executable, "-I", "-B", "-m", "pip", "--isolated",
                        "--disable-pip-version-check", "--no-cache-dir", "check"], check=True)
        stamp.write_text(digest, encoding="ascii")
    print("Environment OK", digest, flush=True)


if __name__ == "__main__":
    try:
        verify("--full" in sys.argv)
    except Exception as exc:
        sys.exit(f"Environment check failed: {exc}\nSee README.txt for manual repair.")
    if "--start" in sys.argv:
        sys.path.insert(0, str(base))
        runpy.run_path(str(base / "studio.py"), run_name="__main__")
