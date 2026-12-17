import json


def ReadStatus(path):
    import win32con
    import win32file
    handle = win32file.CreateFile(str(path), win32con.GENERIC_READ,
        win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE | win32con.FILE_SHARE_DELETE,
        None, win32con.OPEN_EXISTING, 0, None)
    try:
        size = win32file.GetFileSize(handle)
        return json.loads(win32file.ReadFile(handle, size)[1])
    finally:
        handle.Close()
