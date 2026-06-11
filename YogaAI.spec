# PyInstaller spec for the Yoga AI desktop app.
# Build:  .\venv\Scripts\pyinstaller.exe YogaAI.spec --noconfirm
# Output: dist\YogaAI\YogaAI.exe  (distribute the whole dist\YogaAI folder)

from PyInstaller.utils.hooks import collect_all, collect_data_files

datas = [
    ("config", "config"),
    ("ui/auth/assets", "ui/auth/assets"),
    ("pose_quality_model.joblib", "."),
    ("sample_pose_data.csv", "."),
]
binaries = []
hiddenimports = [
    "sklearn.ensemble",
    "sklearn.tree",
    "sklearn.neighbors",
    "pyttsx3.drivers",
    "pyttsx3.drivers.sapi5",
    "speech_recognition",
    "comtypes.stream",
]

for pkg in ("mediapipe", "customtkinter"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

datas += collect_data_files("matplotlib")

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["pytest", "IPython", "notebook"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="YogaAI",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="YogaAI",
)
