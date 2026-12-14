# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from hashlib import sha256
from pathlib import Path
from re import fullmatch

from CaptureTools.Catalogue.SolidWorks.SolidRecovery import SHUTDOWN_TIMEOUT
from Records import read_record
from Sessions import write_private


def ReadFallback(QueueRoot, Generation):
    from ApplicationWorkers.WindowsIdentity import peer_matches
    if not isinstance(Generation, str) or fullmatch('[a-f0-9]{32}', Generation) is None:
        raise ValueError('invalid routine fallback generation')
    Queue = QueueRoot / Generation
    Paths = [QueueRoot, Queue, Queue / 'ready.json', Queue / 'first-owner.json']
    if any(PathValue.is_symlink() or PathValue.is_junction() for PathValue in Paths):
        raise ValueError('routine fallback custody changed')
    Ready = read_record(Paths[2])
    Owner = read_record(Paths[3])
    if (Owner.get('pid') != Ready['pid'] or Owner.get('created') != Ready['created']
        or Owner.get('owned_process_exit_observed') is not False
        or Owner.get('forced_owned_cleanup') is not True
        or Owner.get('unrelated_processes_preserved') is not True
        or Owner.get('existing_processes_before') != Owner.get('existing_processes_after')
        or peer_matches(Ready['pid'], 'windows:' + str(Ready['created']))):
        raise ValueError('routine fallback requires proved owned cleanup and preserved peers')
    return {'schema': 1, 'generation': Generation,
        'ready_sha256': sha256(Paths[2].read_bytes()).hexdigest(),
        'owner_sha256': sha256(Paths[3].read_bytes()).hexdigest()}


def MarkFallback(Directory, ExitCode):
    if ExitCode != SHUTDOWN_TIMEOUT:
        return False
    QueueRoot = Path(Directory) / 'SolidWorksQueue'
    Active = QueueRoot / 'Active.json'
    if Active.is_symlink() or Active.is_junction():
        raise ValueError('routine fallback active identity changed')
    Record = ReadFallback(QueueRoot, read_record(Active)['generation'])
    Marker = QueueRoot / 'FreshProcessRequired.json'
    if Marker.exists():
        if Marker.is_symlink() or Marker.is_junction() or read_record(Marker) != Record:
            raise ValueError('routine fallback cannot admit another failed owner')
    else:
        write_private(Marker, Record)
    return True


def FreshSolidHost(Host):
    if Host.get('verification_mode') != 'document_reopen':
        return Host
    QueueRoot = Path(Host['routine_queue'])
    Marker = QueueRoot / 'FreshProcessRequired.json'
    if not Marker.exists():
        return Host
    if Marker.is_symlink() or Marker.is_junction():
        raise ValueError('routine fallback marker changed custody')
    Record = read_record(Marker)
    if Record != ReadFallback(QueueRoot, Record.get('generation')):
        raise ValueError('routine fallback evidence changed')
    return {**{Name: Value for Name, Value in Host.items() if Name != 'routine_queue'},
        'verification_mode': 'fresh_process'}
