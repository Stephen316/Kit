# SPDX-License-Identifier: MIT
from re import search


def DesktopRetryKind(life,log):
    if life.get('exit_observed') is not True:
        return None
    if (life.get('unexpected_native_exit') or
        (life.get('forced_stop') is not True and type(life.get('exit_code')) is int)):
        return 'native_exit'
    if life.get('timed_out'):
        return 'phase_timeout'
    if any(code in log.upper() for code in ('800706BA','800706BE','800706BF','80010108','80010007','80010012','80010105')):
        return 'rpc_disconnected'
    if life.get('attached') is None and life.get('worker_exit_code') not in (None,0):
        normalized=' '.join(log.split())
        if search(r'Owned SOLIDWORKS automation unavailable (?:global_rot=\d+ )?owned_rot=\d+ rejected_calls=\d+ process_exited=False\b',normalized):
            return 'owned_registration_timeout'
    return None
