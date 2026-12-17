import hashlib
import json
import pathlib
import subprocess
import sys


def Run(configuration):
    root = pathlib.Path(configuration['source_root'])
    pin = configuration['source_pin']
    if subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip() != pin:
        raise ValueError('canary source pin changed')
    if subprocess.run(['git', '-C', str(root), 'diff', '--quiet', 'HEAD', '--', 're/automation']).returncode:
        raise ValueError('canary source has uncommitted changes')
    host_path = pathlib.Path(configuration['host'])
    if hashlib.sha256(host_path.read_bytes()).hexdigest() != configuration['host_sha256']:
        raise ValueError('canary host pin changed')
    cases_path = pathlib.Path(configuration['cases'])
    if hashlib.sha256(cases_path.read_bytes()).hexdigest() != configuration['cases_sha256']:
        raise ValueError('canary cases pin changed')
    host = json.loads(host_path.read_bytes())
    if host.get('desktop_workers') not in (3, 5, 7) or host.get('verification_mode') != 'fresh_process' or host.get('desktop_oracle_wait_seconds') != 1800 or host.get('desktop_group_size') != 1 or host.get('desktop_schedule') != 'staggered':
        raise ValueError('canary requires three five or seven fresh native workers and bounded mutex admission')
    sys.path[:0] = [str(root / 're/automation'), str(root / 'src')]
    from CaptureTools.Catalogue.SolidWorks.RunSolidBatch import RunSolidBatch
    cases = json.loads(cases_path.read_bytes())
    reports = RunSolidBatch(cases, pathlib.Path(configuration['output']) / 'Native', host, Revision=pin)
    with (pathlib.Path(configuration['output']) / 'Reports.json').open('x') as output:
        json.dump(reports, output, indent=2)


if __name__ == '__main__':
    Run(json.loads(pathlib.Path(sys.argv[1]).read_bytes()))
