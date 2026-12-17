from pathlib import Path
from json import dumps, loads
from random import Random
from struct import pack, unpack
from math import isfinite
from subprocess import run
from tempfile import TemporaryDirectory
import argparse
import sys


def NumericTree(value):
    if isinstance(value, dict):
        return {key: NumericTree(item) for key, item in value.items()}
    if isinstance(value, list):
        return [NumericTree(item) for item in value]
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return pack('>d', float(value)).hex()
    return value


def CheckArchive(case, observed):
    from CaptureTools.Catalogue.SolidWorks.CheckProgramReads import CheckProgramReads
    try:
        return ('accepted', sorted(CheckProgramReads(case, observed)))
    except ValueError as error:
        return ('rejected', str(error))


def Replay():
    parser = argparse.ArgumentParser()
    parser.add_argument('--legacy', action='store_true')
    parser.add_argument('--cases', type=Path, default=Path(__file__).with_name('Cases.json'))
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--interop', type=Path)
    parser.add_argument('--archive', type=Path)
    args = parser.parse_args()
    folder = Path(__file__).resolve().parent
    cases = loads(args.cases.read_bytes())
    assert sum(row['compiled'] != row['recorded'] for row in cases) == 28
    assert sum(row['compiled'] != row['recorded'] and row['recipe'] == 'revolve-midplane' for row in cases) == 8
    values = [row['compiled'] for row in cases]
    values += [0.0, -0.0, 5e-324, -5e-324, 2.2250738585072014e-308,
               1.7976931348623157e308, 1e-300, -1e200]
    random = Random(741923)
    for index in range(20000):
        value = unpack('>d', random.getrandbits(64).to_bytes(8, 'big'))[0]
        if isfinite(value):
            values.append(value)
    if args.legacy:
        values = values[:len(cases)]
    payload = {'escaped': '"\\ -0.0 1e-300 \u0000', 'array': [True, None, 1, -1],
               'nested': {'number': 49.077420000000004}, 'token': 'KitNumericToken0'}
    failures = []
    archives = {'accepted_unchanged': 0, 'rejected_unchanged': 0, 'records_bit_exact': 0}
    with TemporaryDirectory(prefix='KitNumericReplay') as temp:
        temp = Path(temp)
        executable = temp / 'Replay.exe'
        sources = [folder / 'Replay.cs']
        if not args.legacy:
            sources += [folder.parent / 'Programs' / 'CaptureJson.cs',
                        folder.parent / 'Programs' / 'BinaryNumber.cs']
        compiler = Path('C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe')
        command = [str(compiler), '/nologo', '/r:System.Web.Extensions.dll', '/r:System.Numerics.dll',
                   '/out:' + str(executable)]
        if args.legacy:
            command.append('/define:LEGACY')
        if args.interop:
            assert not args.legacy
            root = folder.parents[5]
            sources = [folder / 'Replay.cs', root / 're/automation/CaptureTools/SolidWorksAuthoring/SolidWorksCapture.cs',
                       folder.parent / 'ConfiguredCapture.cs', folder.parent / 'SolidOwner.cs']
            sources += sorted((folder.parent / 'Programs').rglob('*.cs'))
            command += ['/define:CAPTURE', '/r:' + str(args.interop)]
            (temp / args.interop.name).write_bytes(args.interop.read_bytes())
        compiled = run(command + list(map(str, sources)), capture_output=True)
        if compiled.returncode:
            raise RuntimeError(compiled.stdout.decode(errors='replace') + compiled.stderr.decode(errors='replace'))
        invalid = temp / 'other'
        invalid.mkdir()
        (temp / 'Input.json').write_text('{}', encoding='utf-8')
        for input_path, output_path in ((invalid / 'Input.json', temp / 'Output.json'),
                                        (temp / 'Input.json', invalid / 'Output.json')):
            rejected = run([str(executable), str(input_path), str(output_path), 'en-US'], capture_output=True)
            if rejected.returncode == 0 or output_path.exists():
                raise RuntimeError('numeric replay accepted an unowned input or output path')
        for culture, scientific in (('en-US', False), ('fr-FR', False), ('en-US', True), ('fr-FR', True)):
            input_path, output_path = temp / 'Input.json', temp / 'Output.json'
            literals = [format(value, '.17e') if scientific else repr(value) for value in values]
            if not scientific and not args.legacy:
                literals[len(cases) + 1] = '-0'
            payload_text = dumps(payload).replace('KitNumericToken0', '\\u004bitNumericToken0')
            input_path.write_text('{"values":[' + ','.join(literals) + '],"payload":' + payload_text + '}', encoding='utf-8')
            process = run([str(executable), str(input_path), str(output_path), culture], capture_output=True)
            if process.returncode:
                raise RuntimeError(process.stderr.decode(errors='replace'))
            result = loads(output_path.read_bytes())
            assert result['payload'] == payload
            for index, (expected, observed, bits) in enumerate(zip(values, result['edits'], result['bits'], strict=True)):
                expected_bits = pack('>d', expected).hex()
                if expected_bits != bits or pack('>d', observed['value']).hex() != expected_bits:
                    failures.append({'culture': culture, 'scientific': scientific, 'index': index, 'expected': repr(expected),
                                     'observed': repr(observed['value']), 'expected_bits': expected_bits, 'native_bits': bits})
        if args.archive:
            sys.path.insert(0, str(folder.parents[3]))
            for case_path in sorted(args.archive.glob('NativeAttempts/*/Capture/*/ConfiguredCase.json')):
                case = loads(case_path.read_bytes())
                record_path = case_path.parent / case['recipe'] / 'measurements.json'
                if not record_path.exists():
                    continue
                original = loads(record_path.read_bytes())
                input_path.write_text(dumps(original, allow_nan=False), encoding='utf-8')
                process = run([str(executable), str(input_path), str(output_path), 'en-US'], capture_output=True)
                if process.returncode:
                    raise RuntimeError(process.stderr.decode(errors='replace'))
                replayed = loads(output_path.read_bytes())
                assert NumericTree(original) == NumericTree(replayed)
                before = CheckArchive(case, original['observations'])
                after = CheckArchive(case, replayed['observations'])
                assert before == after
                archives[before[0] + '_unchanged'] += 1
                archives['records_bit_exact'] += 1
    report = {'legacy': args.legacy, 'values_per_culture': len(values), 'cultures': 2, 'literal_forms': 2,
              'recorded_regressions': 28, 'previously_matching': len(cases)-28,
              'full_capture_sources': bool(args.interop), 'archive_replay': archives, 'failures': failures, 'passed': not failures}
    args.report.write_text(dumps(report, indent=2)+'\n', encoding='utf-8')
    print(dumps({key: value for key, value in report.items() if key != 'failures'}))
    raise SystemExit(bool(failures))


if __name__ == '__main__':
    Replay()
