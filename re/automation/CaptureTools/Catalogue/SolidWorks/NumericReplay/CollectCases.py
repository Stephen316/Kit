from json import loads, dumps
from pathlib import Path
import sys

rows = []
run12 = Path(sys.argv[1])
for path in sorted(run12.glob('NativeAttempts/*/Capture/*/ConfiguredCase.json')):
    case = loads(path.read_bytes())
    measurement = path.parent / case['recipe'] / 'measurements.json'
    if not measurement.exists():
        continue
    observed = loads(measurement.read_bytes())['observations']['edits']
    edits = {row['parameter']: row['value'] for row in case['options']['program']['edits']}
    for edit in observed:
        rows.append(dict(cohort='Run12', recipe=case['recipe'], case=path.parent.name, parameter=edit['parameter'],
                         compiled=edits[edit['parameter']], recorded=edit['value']))
for case in loads(Path(sys.argv[2]).read_bytes())['cases']:
    rows.append(dict(cohort='Run13', recipe=case['recipe'], case=case['case'], parameter=case['parameter'],
                     compiled=case['compiled_value'], recorded=case['recorded_requested_value']))
Path(sys.argv[3]).write_text('[\n' + ',\n'.join('  ' + dumps(row) for row in rows) + '\n]\n', encoding='utf-8', newline='\n')
print(dumps({'rows': len(rows), 'mismatches': sum(row['compiled'] != row['recorded'] for row in rows)}))
