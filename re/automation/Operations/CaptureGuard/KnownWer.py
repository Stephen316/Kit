import hashlib
import io
import json
import math
import os
import pathlib
import re
import subprocess
import xml.etree.ElementTree as ET
import zipfile
import zlib


def ReadRegular(path):
    path = pathlib.Path(path).absolute()
    if path.resolve(strict=True) != path or any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
        raise ValueError('linked evidence is not admissible')
    return path.read_bytes()


def Record(path):
    raw = ReadRegular(path)
    return dict(path=str(pathlib.Path(path).absolute()), sha256=hashlib.sha256(raw).hexdigest())


def Fields(raw):
    text = raw.decode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else raw.decode('utf-8-sig')
    pairs = [line.split('=', 1) for line in text.splitlines() if '=' in line]
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('ambiguous WER record')
        result[key] = value
    return result


def Signature(app, version, module, code, offset):
    return (app.lower() == 'sldworks.exe' and version == '34.4.1.1011'
            and module.lower() == 'sldappu.dll' and int(code, 16) == 0xc0000005
            and int(offset, 16) == 0x651a84)


def MatchWer(life, directory, *, roots=None, event_files=None):
    try:
        pid, created, started, ended = (life[k] for k in ('pid', 'created', 'started', 'ended'))
        if (type(pid) is not int or pid <= 0 or type(created) is not int or created <= 0
                or any(type(t) not in (int, float) or not math.isfinite(t) for t in (started, ended))
                or not started <= (created / 10000000 - 11644473600) <= ended):
            return None
        if event_files is None:
            process = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-File',
                str(pathlib.Path(__file__).with_name('WerEvents.ps1')), str(started), str(ended)],
                capture_output=True, timeout=20, check=False)
            if process.returncode:
                return None
            raw_events = [process.stdout]
        else:
            raw_events = [ReadRegular(path) for path in event_files]
        if roots is None:
            base = pathlib.Path(os.environ.get('ProgramData', 'C:/ProgramData')) / 'Microsoft/Windows/WER'
            roots = [base / 'ReportArchive', base / 'ReportQueue']
        for raw in raw_events:
            if len(raw) > 4000000 or b'<!DOCTYPE' in raw or b'<!ENTITY' in raw:
                continue
            tree = ET.fromstring(raw)
            events = [tree] if tree.tag.endswith('}Event') or tree.tag == 'Event' else list(tree)
            for event in events:
                fields = {d.get('Name'): d.text or '' for d in event.iter() if d.tag.endswith('}Data') or d.tag == 'Data'}
                if (int(fields.get('ProcessId', '0'), 16) != pid or int(fields.get('ProcessCreationTime', '0'), 16) != created
                        or not Signature(*(fields.get(k, '') for k in ('AppName', 'AppVersion', 'ModuleName', 'ExceptionCode', 'FaultingOffset')))):
                    continue
                identity = fields.get('IntegratorReportId', '').lower()
                if not identity:
                    continue
                for root in roots:
                    for path in sorted(pathlib.Path(root).glob('AppCrash_SLDWORKS.exe_*/Report.wer')):
                        # One unrelated report that is ACL denied or malformed must not hide the matching report;
                        # a 2026-12-07 archive entry denied to the capture user voided every live exemption.
                        try:
                            report = Fields(ReadRegular(path))
                            ids = [report.get(k, '').lower() for k in ('ReportIdentifier', 'IntegratorReportIdentifier')]
                            sig = {report[k]: report.get(k.replace('.Name', '.Value'), '') for k in report if k.startswith('Sig[') and k.endswith('.Name')}
                            moment = int(report.get('EventTime', '0')) / 10000000 - 11644473600
                        except (OSError, ValueError):
                            continue
                        if (identity not in ids or not started <= moment <= ended + 10
                                or not Signature(*(sig.get(k, '') for k in ('Application Name', 'Application Version', 'Fault Module Name', 'Exception Code', 'Exception Offset')))):
                            continue
                        directory = pathlib.Path(directory) / 'ParallelHostWer'
                        directory.mkdir(exist_ok=True)
                        event_path = directory / (hashlib.sha256(raw).hexdigest() + '.xml')
                        if event_path.exists():
                            if ReadRegular(event_path) != raw:
                                raise ValueError('WER event archive changed')
                        else:
                            with event_path.open('xb') as output:
                                output.write(raw)
                                output.flush()
                                os.fsync(output.fileno())
                        return dict(report=Record(path), event=Record(event_path), report_id=identity,
                                    pid=pid, created=created, started=started, ended=ended,
                                    signature=dict(module='sldappu.dll', code='0xC0000005', offset='0x651a84', version='34.4.1.1011'))
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError, subprocess.SubprocessError):
        return None
    return None


# SOLIDWORKS catches this sldappu startup fault in its own handler and exits with code 1, so WER records nothing.
# The next session zips the performance log into CXPA with the unhandled stack and the exit second, but no pid,
# so the binding demands one distinct unhandled exception within two seconds of the observed exit.
def MatchCxpa(life, directory, *, roots=None):
    try:
        started, ended = life['started'], life['ended']
        if (life.get('native_exit_code') != 1 or any(type(t) not in (int, float) or not math.isfinite(t) for t in (started, ended))
                or not started <= ended):
            return None
        if roots is None:
            roots = [pathlib.Path(os.environ.get('LOCALAPPDATA') or pathlib.Path.home() / 'AppData/Local') / 'SolidWorks/CXPA']
        blocks = {}
        for root in roots:
            for path in sorted(pathlib.Path(root).glob('*_34.4.1.1011.zip')):
                try:
                    if path.stat().st_mtime < started - 60:
                        continue
                    raw = ReadRegular(path)
                    if len(raw) > 4000000:
                        continue
                    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                        text = archive.read('SolidWorksPerformance.log').decode('utf-8', 'replace')
                except (OSError, ValueError, KeyError, EOFError, RuntimeError, NotImplementedError,
                        zipfile.BadZipFile, zlib.error):
                    continue
                for block in re.finditer(r'<SWEXH>(.*?)</SWEXH>(?:(?!<SWEXH>|\n<S>\n).)*?<FT>(\d+)', text, re.S):
                    moment = int(block.group(2))
                    if ended - 2 <= moment <= ended + 2:
                        blocks.setdefault((moment, block.group(1)), (path, raw))
        if len(blocks) != 1:
            return None
        (moment, body), (path, raw) = blocks.popitem()
        stack = re.search(r'<RAWSTACK>([^;<]*);', body)
        frames = [frame.split(':')[-1].upper() for frame in stack.group(1).split(',') if frame.lower().startswith('sldappu:')] if stack else []
        if '<UNHANDLED>' not in body or frames[:2] != ['003F1017', '00685E61']:
            return None
        archive = pathlib.Path(directory) / 'ParallelHostCxpa'
        archive.mkdir(exist_ok=True)
        copy = archive / (hashlib.sha256(raw).hexdigest() + '.zip')
        if copy.exists():
            if ReadRegular(copy) != raw:
                raise ValueError('CXPA archive changed')
        else:
            with copy.open('xb') as output:
                output.write(raw)
                output.flush()
                os.fsync(output.fileno())
        return dict(report=Record(path), event=Record(copy), exit_second=moment, started=started, ended=ended,
                    signature=dict(module='sldappu.dll', exit_code=1, frames=['0x3F1017', '0x685E61'], version='34.4.1.1011',
                                   source='SOLIDWORKS CXPA performance log'))
    except (OSError, ValueError, KeyError, TypeError):
        return None
