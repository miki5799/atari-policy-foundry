"""Keep upstream's assets local without changing its game or renderer code."""
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / ".local" / "jaxatari"


def configure():
    # This baseline is deliberately CPU-only. Must precede importing JAX.
    os.environ["JAX_PLATFORMS"] = "cpu"
    os.environ.setdefault("MPLCONFIGDIR", str(LOCAL / "matplotlib"))
    import platformdirs

    original = platformdirs.user_data_dir

    def user_data_dir(appname=None, *args, **kwargs):
        if appname == "jaxatari":
            return str(LOCAL / "data")
        return original(appname, *args, **kwargs)

    platformdirs.user_data_dir = user_data_dir
