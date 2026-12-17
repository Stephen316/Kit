# SPDX-License-Identifier: MIT
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CaptureTools.Catalogue.SolidWorks.CheckSolidReads import CheckSolidReads

if __name__ == '__main__':
    payload = json.loads(Path(sys.argv[1]).read_text())
    case = ValidateSolid(payload['case'])
    archives = CheckSolidReads(case, payload['observed'])
    print(json.dumps({'archives': sorted(archives), 'fixture_only': True, 'native_executed': False}))
