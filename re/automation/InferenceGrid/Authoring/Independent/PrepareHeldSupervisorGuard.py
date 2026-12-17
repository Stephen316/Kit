# SPDX-License-Identifier: MIT
"""Create a reviewable owner-guard overlay without modifying the live guard."""
from hashlib import sha256
from pathlib import Path


def Prepare(source, source_sha256, destination):
    source = Path(source).resolve(strict=True)
    raw = source.read_bytes()
    if sha256(raw).hexdigest()!=source_sha256:
        raise ValueError('owner guard source changed')
    text = raw.decode('utf-8').replace('\r\n','\n')
    marker = 'def settled_deployment(deployment, previous):'
    ready = "entry['name'] not in children and entry['name'] not in parked]"
    command = "    output=(guard/(entry['name']+'.'+stamp+'.stdout.log')).open('xb')"
    if text.count(marker)!=1 or text.count(ready)!=1 or text.count(command)!=1:
        raise ValueError('unrecognized owner guard admission structure')
    hook = '''def held_command(entry):
    binding=deployment.get('held_recovery_overlay')
    if not isinstance(binding,dict):
        return None
    root=pathlib.Path(binding['controller_root']).resolve(strict=True)
    script=root/'re/automation/InferenceGrid/Authoring/Independent/HeldSupervisorHook.py'
    packet=dict(entry=entry,state=state,deployment=deployment,guard=str(guard))
    result=subprocess.run([sys.executable,'-B',str(script)],input=json.dumps(packet).encode(),capture_output=True,timeout=180)
    if result.returncode:
        state['held_recovery_wait']=result.stderr.decode(errors='replace')[-500:]
        return None
    return json.loads(result.stdout)['command']

'''
    text = text.replace(marker,hook+marker)
    text = text.replace(ready,"entry['name'] not in children and (entry['name'] not in parked or held_command(entry) is not None)]")
    text = text.replace(command,"    if entry['name'] in parked:\n        command=held_command(entry)\n        if command is None:\n            return False\n"+command)
    compile(text,str(destination),'exec')
    output = Path(destination).absolute()
    if output.parent.resolve(strict=True)!=output.parent or output.exists() or output.is_symlink():
        raise ValueError('guard overlay destination must be new')
    with output.open('x',encoding='utf-8',newline='\n') as stream:
        stream.write(text)
    return dict(path=str(output),sha256=sha256(output.read_bytes()).hexdigest(),
                original_sha256=source_sha256,capture_authorized=False)
