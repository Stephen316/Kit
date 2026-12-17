import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from CaptureTools.Catalogue.SolidWorks.StartupProfile import MARKETPLACE, STARTUP, ProfileOwner, ReadStartup, VerifyProfile


def regular(path):
    path = path.absolute()
    if path.resolve(strict=True) != path or any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
        raise ValueError('profile bundle paths must be regular and unlinked')
    return path.read_bytes()


def publish(path, value):
    raw = json.dumps(value, indent=2, sort_keys=True).encode()
    with path.open('xb') as output:
        output.write(raw)
        output.flush()
        os.fsync(output.fileno())
    return dict(path=str(path), sha256=hashlib.sha256(raw).hexdigest())


def prepare(directory, hosts, policy):
    profile = ProfileOwner(policy, preparing=True)
    originals = [(path, regular(path)) for path in hosts]
    before = ReadStartup(policy['capture_sid'])
    directory.mkdir()
    records = []
    for index, (path, raw) in enumerate(originals):
        host = json.loads(raw)
        if host.get('capture_startup_profile'):
            raise ValueError('input host already has a capture startup policy')
        native = dict(host['native_environment'])
        native.update(USERPROFILE=str(profile), APPDATA=str(profile / 'AppData/Roaming'),
                      LOCALAPPDATA=str(profile / 'AppData/Local'))
        candidate = dict(host, native_environment=native, capture_startup_profile=policy)
        source = directory / ('OriginalHost' + str(index) + '.json')
        with source.open('xb') as output:
            output.write(raw)
        records.append(dict(original_path=str(path), original_sha256=hashlib.sha256(raw).hexdigest(),
                            backup=str(source), candidate=publish(directory / ('CaptureHost' + str(index) + '.json'), candidate)))
    receipt = dict(schema_version=1, policy=policy, before=before, after=dict(key_present=True, present=True, value=0, registry_type=4),
                   hosts=records, deployment='not applied', restore='restore startup value then select original host records')
    record = publish(directory / 'ProfileReceipt.json', receipt)
    return dict(receipt=record, configuration=receipt)


def operate(directory, action, expected):
    import winreg

    raw_receipt = regular(directory / 'ProfileReceipt.json')
    if hashlib.sha256(raw_receipt).hexdigest() != expected:
        raise ValueError('reviewed profile receipt changed')
    receipt = json.loads(raw_receipt)
    ProfileOwner(receipt['policy'])
    for row in receipt['hosts']:
        if hashlib.sha256(regular(Path(row['backup']))).hexdigest() != row['original_sha256']:
            raise ValueError('original host backup changed')
        candidate = row['candidate']
        raw = regular(Path(candidate['path']))
        if hashlib.sha256(raw).hexdigest() != candidate['sha256']:
            raise ValueError('candidate capture host changed')
        if json.loads(raw)['capture_startup_profile'] != receipt['policy']:
            raise ValueError('candidate host policy changed')
    current = ReadStartup()
    if current not in (receipt['before'], receipt['after']):
        raise ValueError('startup setting changed outside this bundle')
    target = receipt['before'] if action == 'restore' else receipt['after']
    if action != 'verify' and current != target:
        import win32ts
        if any(row[2].casefold() == 'sldworks.exe' for row in win32ts.WTSEnumerateProcesses()):
            raise ValueError('profile mutation requires a drained native window')
        if not target['key_present']:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP) as key:
                children, values, _ = winreg.QueryInfoKey(key)
                if children or values != 1:
                    raise ValueError('cannot remove a newly created key with unrelated contents')
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, STARTUP, 0, winreg.KEY_SET_VALUE) as key:
            if target['present']:
                winreg.SetValueEx(key, '', 0, winreg.REG_DWORD, target['value'])
            else:
                winreg.DeleteValue(key, '')
            winreg.FlushKey(key)
        if not target['key_present']:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, STARTUP)
    if ReadStartup() != target:
        raise ValueError('capture startup setting readback differs')
    if action != 'restore':
        for row in receipt['hosts']:
            VerifyProfile(json.loads(regular(Path(row['candidate']['path']))))
    result = dict(action=action, startup=ReadStartup(), capture_sid=receipt['policy']['capture_sid'])
    if action != 'verify':
        import time
        publish(directory / (action.title() + str(time.time_ns()) + '.json'), result)
    return result


def main():
    parser = argparse.ArgumentParser(description='Prepare and reversibly configure a dedicated capture account only')
    parser.add_argument('action', choices=('prepare', 'apply', 'verify', 'restore'))
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--host', type=Path, action='append')
    parser.add_argument('--capture-sid')
    parser.add_argument('--interactive-sid')
    parser.add_argument('--receipt-sha256')
    args = parser.parse_args()
    directory = args.directory.absolute()
    if args.action == 'prepare':
        if not args.host or not args.capture_sid or not args.interactive_sid or args.receipt_sha256:
            parser.error('prepare requires hosts and both reviewed account identities')
        policy = dict(schema_version=1, capture_sid=args.capture_sid, interactive_sid=args.interactive_sid,
                      disabled_addins=[MARKETPLACE])
        result = prepare(directory, [path.absolute() for path in args.host], policy)
    else:
        if args.host or args.capture_sid or args.interactive_sid or not args.receipt_sha256:
            parser.error('use the recorded bundle identities and reviewed receipt hash for apply verify and restore')
        result = operate(directory, args.action, args.receipt_sha256)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
