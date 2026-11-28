import ctypes
from ctypes import wintypes
from pathlib import Path
import subprocess
import time

user = ctypes.WinDLL('user32')
user.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user.FindWindowW.restype = wintypes.HWND
user.IsWindowVisible.argtypes = [wintypes.HWND]
user.IsIconic.argtypes = [wintypes.HWND]
user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
exe = Path(__file__).resolve().parents[1] / 'dist' / 'G Capture.exe'
assert not user.FindWindowW(None, 'G Capture'), 'Close existing G Capture before smoke test'
first = subprocess.Popen([str(exe), '--tray'])
try:
    deadline = time.monotonic() + 30
    hwnd = None
    while time.monotonic() < deadline:
        hwnd = user.FindWindowW(None, 'G Capture')
        if hwnd:
            break
        assert first.poll() is None, 'Executable exited before creating editor'
        time.sleep(0.2)
    assert hwnd, 'No editor window created'
    time.sleep(1)
    assert not user.IsWindowVisible(hwnd), 'Tray launch should hide editor'
    subprocess.run([str(exe)], check=True, timeout=30)
    time.sleep(0.5)
    assert user.FindWindowW(None, 'G Capture') == hwnd
    assert user.IsWindowVisible(hwnd), 'Second launch did not restore tray window'
    user.ShowWindow(hwnd, 6)
    assert user.IsIconic(hwnd)
    subprocess.run([str(exe)], check=True, timeout=30)
    time.sleep(0.5)
    assert user.FindWindowW(None, 'G Capture') == hwnd
    assert not user.IsIconic(hwnd), 'Second launch did not restore minimized editor'
    assert first.poll() is None
    print('Packaged EXE passed: starts in tray, duplicate exits, same editor restored from tray and minimized state.')
finally:
    if first.poll() is None:
        subprocess.run(['taskkill', '/PID', str(first.pid), '/T', '/F'], capture_output=True)
        first.wait(timeout=10)
