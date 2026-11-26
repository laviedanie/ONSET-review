# PyInstaller recipe for the standalone Onset Review.
#
#   pyinstaller packaging/desktop/onset-review.spec      (from onset-hfo/)
#
# Windows: dist/Onset Review/Onset Review.exe (a folder: start-up is quick,
# unlike a one-file .exe that unpacks 600 MB on every start).
# macOS:   dist/Onset Review.app
#
# MNE loads its submodules lazily (lazy_loader reads the .pyi stubs), so the
# analysis cannot find them by following imports: they are listed here, and
# the stubs travel as data.
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve().parent.parent          # onset-hfo/
APP = "Onset Review"
ICON = None
if sys.platform == "darwin" and (ROOT / "packaging/desktop/onset-review.icns").exists():
    ICON = str(ROOT / "packaging/desktop/onset-review.icns")
elif sys.platform == "win32" and (ROOT / "packaging/desktop/onset-review.ico").exists():
    ICON = str(ROOT / "packaging/desktop/onset-review.ico")


def no_tests(name: str) -> bool:
    return ".tests" not in name and not name.endswith(".conftest")


hidden = []
for package in ("onset_review", "onset_hfo", "onset_agent", "mne", "mne_qt_browser",
                "qtpy", "pyqtgraph", "openpyxl", "nilearn.plotting", "nilearn.datasets",
                "nilearn.surface", "sklearn.decomposition", "edfio",
                # scipy imports its vendored array-API shims by computed name
                "scipy._external", "scipy._lib.array_api_compat",
                "scipy._lib.array_api_extra"):
    try:
        hidden += collect_submodules(package, filter=no_tests)
    except Exception:
        pass
hidden += ["matplotlib.backends.backend_qtagg", "PySide6.QtSvg", "PySide6.QtOpenGL",
           "PySide6.QtOpenGLWidgets"]

datas = []
for package in ("mne", "mne_qt_browser", "pyqtgraph", "nilearn", "onset_review",
                "onset_hfo", "onset_agent", "edfio"):
    try:
        datas += collect_data_files(package, excludes=["**/tests/**", "**/*.pyc"])
    except Exception:
        pass
datas += [(str(ROOT / "docs"), "docs"),
          (str(ROOT / "LICENSE"), "."),
          (str(ROOT / "packaging/desktop/README-researchers.md"), ".")]
sample = ROOT / "artifacts" / "data" / "ds003498"
if sample.is_dir():
    datas.append((str(sample), "sample/ds003498"))

excludes = ["torch", "transformers", "accelerate", "braindecode", "streamlit",
            "tkinter", "PyQt5", "PyQt6", "PySide2", "IPython", "ipykernel", "qtconsole",
            "jupyter_client", "jupyter_core", "zmq", "notebook", "pytest", "sphinx",
            "numba", "llvmlite",
            # pulled in by optional imports elsewhere, unused by the window
            "cv2", "imageio_ffmpeg", "botocore", "boto3", "s3fs", "pyarrow"]

a = Analysis(
    [str(ROOT / "packaging/desktop/launcher.py")],
    pathex=[str(ROOT)],
    hiddenimports=hidden,
    datas=datas,
    excludes=excludes,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name=APP, console=False,
          icon=ICON, argv_emulation=False, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name=APP, upx=False)
if sys.platform == "darwin":
    app = BUNDLE(coll, name=f"{APP}.app", icon=ICON,
                 bundle_identifier="kz.nu.onset-review",
                 info_plist={"NSHighResolutionCapable": True,
                             "CFBundleShortVersionString": "0.3.24",
                             "LSMinimumSystemVersion": "11.0"})
