# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all, collect_data_files, copy_metadata


datas = []
binaries = []
hiddenimports = []

package_datas, package_binaries, package_hidden = collect_all("markitdown")
datas += package_datas
binaries += package_binaries
hiddenimports += package_hidden

datas += collect_data_files("magika")
datas += copy_metadata("magika")

hiddenimports += [
    "bs4",
    "lxml",
    "magika",
    "mammoth",
    "markdownify",
    "olefile",
    "openpyxl",
    "pandas",
    "pdfminer",
    "pdfplumber",
    "pptx",
    "pymupdf",
    "xlrd",
]


analysis = Analysis(
    ["run_app.py"],
    pathex=["src"],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "azure",
        "pydub",
        "speech_recognition",
        "youtube_transcript_api",
        "cv2",
        "h5py",
        "llvmlite",
        "matplotlib",
        "numba",
        "paddle",
        "safetensors",
        "scipy",
        "sklearn",
        "tensorflow",
        "torch",
        "transformers",
    ],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(analysis.pure)

exe = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="批量转Markdown工具V1",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
)

collection = COLLECT(
    exe,
    analysis.binaries,
    analysis.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="批量转Markdown工具V1",
)
