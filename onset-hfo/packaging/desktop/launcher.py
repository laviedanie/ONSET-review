"""Entry point of the standalone Onset Review (Windows .exe, macOS .app).

The frozen program keeps its own files read-only inside the bundle and writes
everything else -- results, reads, the demo recordings -- under the user's
home, in ``~/Onset Review`` (``ONSET_HFO_HOME`` overrides). The demo windows
shipped in the bundle are copied there on first start, so the program opens
something without a network connection.

``--self-test`` imports everything the window needs, draws it once off screen
and exits: the build checks the bundle with it before publishing.
"""
from __future__ import annotations

import multiprocessing
import os
import shutil
import sys
from pathlib import Path


def _prepare_frozen() -> None:
    base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    home = Path(os.environ.get("ONSET_HFO_HOME") or Path.home() / "Onset Review").expanduser()
    home.mkdir(parents=True, exist_ok=True)
    os.environ["ONSET_HFO_HOME"] = str(home)
    os.environ.setdefault("ONSET_DOCS_DIR", str(base / "docs"))
    sample = base / "sample"
    if sample.is_dir():
        for item in sample.iterdir():
            target = home / "data" / item.name
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                if item.is_dir():
                    shutil.copytree(item, target)
                else:
                    shutil.copy2(item, target)


def _self_test(out: str | None) -> int:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    import mne  # noqa: F401
    import mne_qt_browser  # noqa: F401
    import numpy as np
    from onset_review import app, i18n

    raw = mne.io.RawArray(np.random.default_rng(0).normal(0, 2e-5, (4, 2000 * 20)),
                          mne.create_info([f"A{i}-A{i + 1}" for i in range(1, 5)], 2000.0, "seeg"),
                          verbose=False)
    path = Path(os.environ["ONSET_HFO_HOME"]) / "self-test_raw.fif"
    raw.save(path, overwrite=True, verbose=False)
    shot = out or str(Path(os.environ["ONSET_HFO_HOME"]) / "self-test.png")
    code = app.main(["--open", str(path), "--no-confirm", "--all-channels-as", "seeg",
                     "--window", "0", "20",
                     "--reader", "self-test", "--lang", "ru", "--screenshot", shot])
    print("self-test", "ok" if Path(shot).exists() else "NO SCREENSHOT", shot,
          "languages:", ", ".join(i18n.LANGUAGES))
    return int(code or 0) if Path(shot).exists() else 1


def _keep_output() -> None:
    """A windowed .exe has no console: sys.stdout is None, and any print()
    would raise. Send both streams to a log beside the user's files instead,
    which is also what to ask for when something goes wrong elsewhere."""
    if sys.stdout is None or sys.stderr is None:
        log = open(Path(os.environ["ONSET_HFO_HOME"]) / "onset-review.log", "a",
                   encoding="utf-8", buffering=1)
        if sys.stdout is None:
            sys.stdout = log
        if sys.stderr is None:
            sys.stderr = log


def main() -> int:
    multiprocessing.freeze_support()
    if getattr(sys, "frozen", False):
        _prepare_frozen()
        _keep_output()
    if "--self-test" in sys.argv:
        rest = [a for a in sys.argv[1:] if a != "--self-test"]
        return _self_test(rest[0] if rest else None)
    from onset_review.app import main as run
    return int(run() or 0)


if __name__ == "__main__":
    sys.exit(main())
