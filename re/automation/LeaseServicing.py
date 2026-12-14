from concurrent.futures import ThreadPoolExecutor, TimeoutError
import time

from Processes import KILL_SIGNAL, signal_group


def service_owned(supervisor, preparing=()):
    now = time.time()
    paused = supervisor.pauses()
    if supervisor.admission_run_end is not None and time.monotonic() >= supervisor.admission_run_end:
        supervisor.stopping = True
    owned={id(session):session for session in (*tuple(supervisor.running.values()), *preparing)}
    for session in owned.values():
        for capture in session.logs.values():
            capture.drain()
        if session.stop_reason is None:
            if now >= session.stop_at:
                session.begin_stop('deadline', now)
            elif supervisor.stopping:
                session.begin_stop('supervisor_shutdown', now)
            elif session.pool in paused:
                session.begin_stop('pool_paused', now)
            elif now >= session.next_renew and id(session) not in getattr(supervisor,'servicing_renewals',set()):
                session.renew(now)
        if session.pid is not None and session.stop_reason is not None and not session.killed and now >= session.kill_at:
            signal_group(session.pid, KILL_SIGNAL)
            session.killed = True


def service_call(supervisor, operation, *arguments, preparing=(), renewing=()):
    prior=getattr(supervisor,'servicing_renewals',set())
    prior_preparing=getattr(supervisor,'servicing_preparing',())
    active_preparing={id(session):session for session in (*prior_preparing,*preparing)}
    supervisor.servicing_renewals=prior|{id(session) for session in renewing}
    supervisor.servicing_preparing=tuple(active_preparing.values())
    try:
        with ThreadPoolExecutor(max_workers=1, thread_name_prefix='admission-exchange') as executor:
            future = executor.submit(operation, *arguments)
            while True:
                try:
                    return future.result(timeout=0.1)
                except TimeoutError:
                    if future.done():
                        return future.result()
                    service_owned(supervisor,supervisor.servicing_preparing)
    finally:
        supervisor.servicing_renewals=prior
        supervisor.servicing_preparing=prior_preparing
