"""Build the portable executable, including zipped Python Tcl/Tk libraries."""
import os
from pathlib import Path
import sys
import zipfile


def prepare_tk():
    # Some Windows Python distributions ship Tcl/Tk scripts only as ZIP files.
    source = Path(sys.base_prefix) / 'tcl'
    destination = Path(sys.prefix) / 'tcl-runtime'
    for pattern, folder, variable in (
        ('libtcl*.zip', 'tcl_library', 'TCL_LIBRARY'),
        ('libtk*.zip', 'tk_library', 'TK_LIBRARY'),
    ):
        archives = sorted(source.glob(pattern))
        if archives:
            with zipfile.ZipFile(archives[-1]) as archive:
                archive.extractall(destination)
            os.environ[variable] = str(destination / folder)


if __name__ == '__main__':
    os.chdir(Path(__file__).resolve().parent.parent)
    prepare_tk()
    import tkinter
    tkinter.Tcl().eval('info library')
    import PyInstaller.__main__
    PyInstaller.__main__.run([
        '--noconfirm', '--clean', '--onefile', '--windowed',
        '--name', 'G Capture', '--icon', 'assets/capture-studio.ico',
        '--add-data', 'assets/capture-studio.ico;assets', 'app.py',
    ])
