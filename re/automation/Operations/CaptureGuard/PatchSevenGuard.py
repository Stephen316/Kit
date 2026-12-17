# SPDX-License-Identifier: MIT
import hashlib


def PatchSevenGuard(raw, expected_sha256):
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError('stopped guard source differs from the reviewed patch input')
    source = raw.decode('utf-8').replace('\r\n', '\n')
    patches = [
        ('from ParallelHost import ParallelHost\n',
         'from ParallelHost import ParallelHost\nfrom MemoryAdmission import LaunchMemory, HasCapturePause, GenerationMemory\n'),
        ("def prepare_next(total_completed):\n    host_policy.observe(entries)\n    selected_host,host_receipt=host_policy.select()\n",
         "def prepare_next(total_completed):\n"
         "    if HasCapturePause(entries) or any(name=='sldworks.exe' for _,name,_,_ in processes()):\n"
         "        state['admission_wait']='native capture active or operator pause; defer successor sealing'\n"
         "        return False\n"
         "    host_policy.observe(entries)\n"
         "    free_bytes=int(next(iter(wmi.ExecQuery('SELECT FreePhysicalMemory FROM Win32_OperatingSystem'))).FreePhysicalMemory)*1024\n"
         "    selected_host,host_receipt=host_policy.select(free_memory_bytes=free_bytes,budget=deployment['memory_admission'])\n"
         "    if not GenerationMemory(state,host_policy.last_admission,time.time()):\n"
         "        return False\n"),
        ("    prioritize(entry)\n    entry['counts']=counts(entry)\n    entries.append(entry)\n",
         "    entry.update(sealed=True,memory_admission=host_policy.last_admission)\n"
         "    prioritize(entry)\n    entry['counts']=counts(entry)\n    entries.append(entry)\n"),
        ("    state.update(next_case_counter=counter,last_refill_completed=total_completed)\n    save()\n",
         "    state.update(next_case_counter=counter,last_refill_completed=total_completed)\n    save()\n    return True\n"),
        ("def launch(entry):\n    verify(entry)\n",
         "def launch(entry):\n    verify(entry)\n"
         "    if HasCapturePause(entries):\n"
         "        state['admission_wait']='operator capture pause retained; no successor launch'\n"
         "        return False\n"),
        ("    if memory<7*1024*1024:\n        state['admission_wait']='waiting for 7 GiB free before another supervisor'\n        return False\n",
         "    if not LaunchMemory(entry,state,memory*1024,deployment['memory_admission'],time.time()):\n"
         "        return False\n"),
        ("                    prepare_next(total)\n                    ready=[entries[-1]]\n",
         "                    if prepare_next(total):\n                        ready=[entries[-1]]\n"),
        ("            if not children and not ready:\n",
         "            if not children and not ready and not HasCapturePause(entries) and 'memory_generation_wait' not in state:\n"),
    ]
    for before, after in patches:
        if source.count(before) != 1:
            raise ValueError('guard patch anchor is absent or ambiguous: ' + before.splitlines()[0])
        source = source.replace(before, after)
    compile(source, 'GuardCombined.py', 'exec')
    return source.encode('utf-8')
