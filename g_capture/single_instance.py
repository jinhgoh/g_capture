"""One editor per Windows session, with a persistent activation signal."""
import ctypes
from ctypes import wintypes

kernel = ctypes.WinDLL('kernel32', use_last_error=True)
user = ctypes.WinDLL('user32', use_last_error=True)
kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
kernel.CreateMutexW.restype = wintypes.HANDLE
kernel.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
kernel.CreateEventW.restype = wintypes.HANDLE
kernel.SetEvent.argtypes = [wintypes.HANDLE]
kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel.WaitForSingleObject.restype = wintypes.DWORD
kernel.CloseHandle.argtypes = [wintypes.HANDLE]
user.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user.FindWindowW.restype = wintypes.HWND
user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user.AllowSetForegroundWindow.argtypes = [wintypes.DWORD]
user.SetForegroundWindow.argtypes = [wintypes.HWND]


class SingleInstance:
    def __init__(self, name='GCapture.Desktop'):
        # Create the event first so simultaneous launches cannot lose activation.
        self.event = kernel.CreateEventW(None, False, False, 'Local\\' + name + '.Activate')
        if not self.event:
            raise ctypes.WinError(ctypes.get_last_error())
        self.mutex = kernel.CreateMutexW(None, False, 'Local\\' + name + '.Instance')
        error = ctypes.get_last_error()
        if not self.mutex:
            self.close()
            raise ctypes.WinError(error)
        self.primary = error != 183  # ERROR_ALREADY_EXISTS

    def activate(self):
        hwnd = user.FindWindowW(None, 'G Capture')
        if hwnd:
            pid = wintypes.DWORD()
            user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            user.AllowSetForegroundWindow(pid.value)
        if not kernel.SetEvent(self.event):
            raise ctypes.WinError(ctypes.get_last_error())

    def requested(self):
        return kernel.WaitForSingleObject(self.event, 0) == 0

    def close(self):
        for name in ('mutex', 'event'):
            handle = getattr(self, name, None)
            if handle:
                kernel.CloseHandle(handle)
                setattr(self, name, None)


def watch_activation(app, instance):
    def poll():
        # Leave the signal pending until an active capture finishes.
        if not app.busy and instance.requested():
            app.deiconify()
            app.lift()
            app.focus_force()
            app.update_idletasks()
            from g_capture import windows
            user.SetForegroundWindow(windows.user32.GetAncestor(app.winfo_id(), 2))
        app.after(100, poll)
    app.after(100, poll)
