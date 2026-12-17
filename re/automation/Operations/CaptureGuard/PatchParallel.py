import argparse
import ast
import pathlib


def PatchParallel(source):
    changes = [
        ('from PublishStatus import PublishStatus\n', 'from PublishStatus import PublishStatus\nfrom ParallelHost import ParallelHost\nfrom SharedStatus import ReadStatus\n'),
        ("root=pathlib.Path(deployment['source_root'])", "host_policy=ParallelHost(deployment['generated_host_policy'],guard)\nroot=pathlib.Path(deployment['source_root'])"),
        ('def prepare_next(total_completed):\n', 'def prepare_next(total_completed):\n    host_policy.observe(entries)\n    selected_host,host_receipt=host_policy.select()\n'),
        ("str(home/'HostFresh.json')", 'str(selected_host)'),
        ("entry={'name':name,'run':str(run),'cases':128", "entry={'generated_host':host_receipt,'name':name,'run':str(run),'cases':128"),
        ("    prioritize(entry)\n    entries.append(entry)", "    prioritize(entry)\n    entry['counts']=counts(entry)\n    entries.append(entry)"),
        ("old=json.loads(status_path.read_bytes()) if status_path.exists() else {}", "old=ReadStatus(status_path) if status_path.exists() else {}"),
        ("        total=sum(entry['counts']['completed'] for entry in entries)", "        host_policy.observe(entries)\n        total=sum(entry['counts']['completed'] for entry in entries)"),
    ]
    for before, after in changes:
        if source.count(before) != 1:
            raise ValueError('guard revision does not match patch boundary: ' + before)
        source = source.replace(before, after, 1)
    ast.parse(source)
    return source


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', required=True, type=pathlib.Path)
    parser.add_argument('--output', required=True, type=pathlib.Path)
    args = parser.parse_args()
    patched = PatchParallel(args.source.read_text())
    with args.output.open('x', newline='\n') as output:
        output.write(patched)
