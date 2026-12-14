import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys


def fingerprint(directory):
    entries = [(p.relative_to(directory).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(directory.rglob('*.py'))]
    return hashlib.sha256(json.dumps(entries, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()


def replay(binding, baseline, output):
    root = Path(__file__).resolve().parents[3]
    output.mkdir(parents=True, exist_ok=False)
    worker = binding / 're/automation/InferenceGrid/Authoring/DecodeWorker.py'
    launcher = 'import sys,runpy; sys.path.insert(0,sys.argv.pop(1)); import convert; runpy.run_path(sys.argv.pop(1),run_name="__main__")'
    sdk_pin = fingerprint(root / 'src')
    automation_pin = fingerprint(binding / 're/automation')
    rows = []
    for prior in sorted(baseline.glob('Session*')):
        session = output / prior.name
        shutil.copytree(prior, session, ignore=shutil.ignore_patterns('result.json'))
        process = subprocess.run([sys.executable, '-B', '-c', launcher, str(root / 'src'), str(worker), str(session)], cwd=root, capture_output=True, text=True, timeout=600)
        if process.returncode:
            raise RuntimeError(process.stdout + process.stderr)
        previous = json.loads((prior / 'result.json').read_bytes())['records']['samples']
        samples = json.loads((session / 'result.json').read_bytes())['records']['samples']
        if len(previous) != len(samples):
            raise ValueError('replay changed sample roster')
        for before, after in zip(previous, samples, strict=True):
            if before['source_sha256'] != after['source_sha256'] or after['portable_complete'] is not False or after['native_acceptance'] != 'not_established':
                raise ValueError('source identity or qualification changed')
            old = before['native_source_evidence']; new = after['native_source_evidence']
            for field in ('source_measurements', 'report_sha256', 'capture_result_sha256', 'bundle_sha256'):
                if old[field] != new[field]:
                    raise ValueError('bound native evidence changed')
            names = lambda report: [c for c in report['comparisons'] if c.get('scope') != 'primary_extrusion_depth_only']
            if names(old) != names(new):
                raise ValueError('nondepth comparison changed')
        comparisons = [c for sample in samples for c in sample['native_source_evidence']['comparisons']]
        depths = [c for c in comparisons if c.get('scope') == 'primary_extrusion_depth_only']
        rows.append({'session':session.name, 'samples':len(samples), 'depths':depths, 'qualification_preserved':True, 'baseline_result_sha256':hashlib.sha256((prior/'result.json').read_bytes()).hexdigest(), 'result_sha256':hashlib.sha256((session/'result.json').read_bytes()).hexdigest()})
        print(session.name, len(samples), 'depth_nonmatches', sum(c['status'] != 'matched' for c in depths), flush=True)
    if sdk_pin != fingerprint(root/'src') or automation_pin != fingerprint(binding/'re/automation'):
        raise ValueError('replay sources changed during measurement')
    summary = {'sdk_base_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(), 'sdk_source_sha256':sdk_pin, 'automation_source_sha256':automation_pin, 'native_source_file':hashlib.sha256((root/'src/convert/adapters/solidworks/Core/Native.py').read_bytes()).hexdigest(), 'tool_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'fingerprint_algorithm':'sha256 compact json of sorted relative python path and sha256 pairs rooted at src or re/automation', 'portable_complete':False, 'native_acceptance':'not_established', 'rows':rows}
    (output/'Summary.json').write_text(json.dumps(summary,indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--binding-root', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    replay(args.binding_root.resolve(), args.baseline.resolve(), args.output.resolve())
