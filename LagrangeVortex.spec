from PyInstaller.utils.hooks import copy_metadata


metadata = []
for package in ('numpy', 'PyQt6', 'PyQt6-Qt6', 'PyQt6-sip', 'pyqtgraph', 'colorama'):
    metadata.extend(copy_metadata(package))

analysis = Analysis(
    ['main.py'],
    pathex=[SPECPATH],
    datas=metadata,
    excludes=['PyQt5', 'PySide2', 'PySide6', 'matplotlib', 'IPython', 'pytest', 'tkinter']
)
archive = PYZ(analysis.pure)

launcher = EXE(
    archive,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name='LagrangeVortex',
    console=False,
    upx=False
)
bundle = COLLECT(
    launcher,
    analysis.binaries,
    analysis.datas,
    name='LagrangeVortex',
    upx=False
)
standalone = EXE(
    archive,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    name='LagrangeVortex-Windows-x64',
    console=False,
    upx=False
)
