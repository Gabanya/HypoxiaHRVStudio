"""Choose storage before any GUI, baseline or plotting imports."""
import json
import os
from pathlib import Path
import tempfile

BASE = Path(__file__).resolve().parent
STABLE = BASE.name.casefold() == "stable"
ROOT = BASE / ".test-data"


def checked(path):
    path = Path(path)
    if not STABLE:
        if not path.is_relative_to(ROOT) or ".." in path.parts or not path.resolve().is_relative_to(ROOT):
            raise ValueError("Outside development storage")
    return path


def settings(file):
    try:
        data = json.loads(file.read_text(encoding="utf8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def development_folder(config):
    name = config.get("development")
    if isinstance(name, str) and name.isidentifier() and not Path(name).is_reserved():
        return checked(ROOT / name)
    return checked(ROOT / "measurements")


def raise_error(error):
    raise error


config = settings(BASE / "config.local.json")
if STABLE:
    paths = config["stable"]
    MEASUREMENTS, DIRECTORY = (Path(paths[key]) for key in ("measurements", "baseline"))
    if not all(p.is_absolute() for p in (MEASUREMENTS, DIRECTORY)):
        raise ValueError("Stable requires explicit local storage paths")
else:
    checked(ROOT).mkdir(exist_ok=True)
    if os.environ.get("STUDIO_TEST_RUN"):
        ROOT = checked(ROOT / os.environ["STUDIO_TEST_RUN"])
    for current, dirs, files in ROOT.walk(on_error=raise_error):
        for name in dirs:
            path = current / name
            if path.is_symlink() or path.is_junction():
                raise ValueError("Linked test directory is unsafe")
        for name in files:
            path = current / name
            if path.is_symlink() or path.stat().st_nlink > 1:
                raise ValueError("Linked test data is unsafe")
    MEASUREMENTS = development_folder(config)
    DIRECTORY = checked(ROOT / "Baseline")
    for folder in (MEASUREMENTS, DIRECTORY):
        folder.mkdir(parents=True, exist_ok=True)
    os.environ["MPLCONFIGDIR"] = str(checked(ROOT / "mpl-cache"))
    _work = tempfile.TemporaryDirectory(dir=ROOT, prefix="work-")
    tempfile.tempdir = _work.name
    os.environ["TMP"] = os.environ["TEMP"] = _work.name
