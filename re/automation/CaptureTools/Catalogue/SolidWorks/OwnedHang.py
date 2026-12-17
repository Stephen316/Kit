# SPDX-License-Identifier: MIT
from ctypes import POINTER, WINFUNCTYPE, WinDLL, byref, c_bool, c_int, create_unicode_buffer
from ctypes.wintypes import BOOL, DWORD, HWND, LPARAM, LPWSTR

user32=WinDLL('user32',use_last_error=True)
EnumWindowsProc=WINFUNCTYPE(BOOL,HWND,LPARAM)
user32.EnumWindows.argtypes=[EnumWindowsProc,LPARAM]
user32.GetWindowThreadProcessId.argtypes=[HWND,POINTER(DWORD)]
user32.GetWindowThreadProcessId.restype=DWORD
user32.IsHungAppWindow.argtypes=[HWND]
user32.IsHungAppWindow.restype=c_bool
user32.IsWindowVisible.argtypes=[HWND]
user32.GetWindowTextW.argtypes=[HWND,LPWSTR,c_int]
user32.GetClassNameW.argtypes=[HWND,LPWSTR,c_int]


def HungWindows(pid):
    found=[]
    def visit(handle,_):
        owner=DWORD()
        thread=user32.GetWindowThreadProcessId(handle,byref(owner))
        if owner.value==pid and user32.IsHungAppWindow(handle):
            title=create_unicode_buffer(256)
            kind=create_unicode_buffer(256)
            user32.GetWindowTextW(handle,title,256)
            user32.GetClassNameW(handle,kind,256)
            found.append({'handle':int(handle or 0),'tid':int(thread),'title':title.value,'class':kind.value,
                'visible':bool(user32.IsWindowVisible(handle))})
        return True
    if not user32.EnumWindows(EnumWindowsProc(visit),0):
        raise OSError('owned hang probe could not enumerate windows')
    return found
