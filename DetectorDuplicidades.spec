# -*- mode: python ; coding: utf-8 -*-
"""Spec do PyInstaller para o Detector de Duplicidades de Materiais.

Gera um único executável (.exe) "onefile" para Windows 10/11 64 bits, sem
exigir Python instalado na máquina de destino. O frontend (HTML/CSS/JS) é
empacotado como dado somente-leitura (extraído em tempo de execução para
uma pasta temporária) — ver `app/config/settings.py::_resource_dir` para
como a aplicação localiza esses arquivos em tempo de execução.

Uso (no Windows, dentro do ambiente virtual com as dependências
instaladas):
    pyinstaller DetectorDuplicidades.spec
ou, de forma equivalente, via `build/build_exe.bat`.
"""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

block_cipher = None

project_root = Path(SPECPATH)

datas = [(str(project_root / "frontend"), "frontend")]
binaries = []
hiddenimports = [
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "openpyxl.cell._writer",
]

# numpy/pandas embutem extensões binárias (.pyd/.so) que o PyInstaller
# nem sempre detecta automaticamente via análise estática de imports —
# collect_all garante que todos os binários, dados e submódulos sejam
# incluídos, evitando falhas de importação silenciosas no .exe gerado.
for _pkg in ("numpy", "pandas", "openpyxl"):
    _datas, _binaries, _hidden = collect_all(_pkg)
    datas += _datas
    binaries += _binaries
    hiddenimports += _hidden

a = Analysis(
    ["app/main.py"],
    pathex=[str(project_root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    cipher=block_cipher,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="DetectorDuplicidades",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
