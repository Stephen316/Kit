from pathlib import Path
import winreg

import win32api
import win32con
import win32security


MARKETPLACE = '{219180B0-7183-4FE2-B167-4E2BFE534004}'
STARTUP = 'Software\\SolidWorks\\AddInsStartup\\' + MARKETPLACE


def CurrentSid():
    token = win32security.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
    try:
        return win32security.ConvertSidToStringSid(win32security.GetTokenInformation(token, win32security.TokenUser)[0])
    finally:
        token.Close()


def ProfileOwner(policy, *, preparing=False):
    if (set(policy) != {'schema_version', 'capture_sid', 'interactive_sid', 'disabled_addins'}
            or policy['schema_version'] != 1 or policy['disabled_addins'] != [MARKETPLACE]
            or policy['capture_sid'] == policy['interactive_sid']):
        raise ValueError('capture startup policy requires a separate capture account and only the recorded marketplace addin')
    for sid in (policy['capture_sid'], policy['interactive_sid']):
        if win32security.ConvertSidToStringSid(win32security.ConvertStringSidToSid(sid)) != sid:
            raise ValueError('capture profile sid is not canonical')
    expected_sid = policy['interactive_sid'] if preparing else policy['capture_sid']
    if CurrentSid() != expected_sid:
        raise ValueError('run preparation as the interactive owner and application as the dedicated capture account')
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        'SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\ProfileList\\' + policy['capture_sid']) as key:
        profile = Path(winreg.ExpandEnvironmentStrings(winreg.QueryValueEx(key, 'ProfileImagePath')[0])).resolve(strict=True)
    return profile


def ReadStartup(sid=None):
    root = winreg.HKEY_CURRENT_USER if sid is None else winreg.HKEY_USERS
    name = STARTUP if sid is None else sid + '\\' + STARTUP
    if sid is not None:
        with winreg.OpenKey(winreg.HKEY_USERS, sid):
            pass
    try:
        with winreg.OpenKey(root, name) as key:
            try:
                value, kind = winreg.QueryValueEx(key, '')
            except FileNotFoundError:
                return dict(key_present=True, present=False)
    except FileNotFoundError:
        return dict(key_present=False, present=False)
    if kind != winreg.REG_DWORD:
        raise ValueError('marketplace startup value must be a dword')
    return dict(key_present=True, present=True, value=value, registry_type=kind)


def VerifyProfile(host):
    policy = host.get('capture_startup_profile')
    if policy is None:
        return
    profile = ProfileOwner(policy)
    native = host['native_environment']
    for name, expected in (('USERPROFILE', profile), ('APPDATA', profile / 'AppData/Roaming'),
                           ('LOCALAPPDATA', profile / 'AppData/Local')):
        if Path(native[name]).resolve(strict=True) != expected.resolve(strict=True):
            raise ValueError('capture host environment does not belong to its account profile')
    if ReadStartup() != dict(key_present=True, present=True, value=0, registry_type=winreg.REG_DWORD):
        raise ValueError('capture marketplace startup is not disabled')
