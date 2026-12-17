import json
import pathlib
import tempfile

from CheckBundleOps import Fixture
from CheckSeedCoverage import populate


def check(directory):
    fixture=Fixture(directory,'RoutineInstallRefusal')
    populate(fixture,routine=False)
    baseline=fixture.runtime_bytes()
    for attempt in ('missing','wrong-candidate','missing-native-evidence'):
        receipt=fixture.stage/'RoutineAccepted.json'
        if attempt=='wrong-candidate':
            receipt.write_text(json.dumps({'candidate':'0'*40}))
        if attempt=='missing-native-evidence':
            receipt.write_text(json.dumps({'candidate':fixture.ops.MANIFEST['candidate_pin']}))
        try:
            fixture.ops.install()
        except (FileNotFoundError,ValueError) as error:
            if attempt=='missing' and 'RoutineAccepted.json' not in str(error):
                raise
            if attempt=='wrong-candidate' and 'different candidate' not in str(error):
                raise
            if attempt=='missing-native-evidence' and not (isinstance(error,FileNotFoundError) and 'RoutineProof' in str(error)):
                raise
            print(attempt, type(error).__name__, str(error))
        else:
            raise RuntimeError('install accepted invalid routine evidence')
        if fixture.runtime_bytes()!=baseline or (fixture.stage/'InstalledArchive').exists():
            raise RuntimeError('install mutated runtime before evidence validation')

    populated=Fixture(directory,'AlteredRoutineBundle')
    populate(populated)
    before=populated.runtime_bytes()
    receipt=json.loads((populated.stage/'RoutineAccepted.json').read_bytes())
    pin=receipt['bundle']['sha256']
    bundle=populated.stage/'RoutineProof/Run/Store/objects'/pin[:2]/pin
    bundle.write_bytes(b'altered operator fixture')
    try:
        populated.ops.install()
    except ValueError as error:
        assert str(error)=='seed native bundle content differs from its descriptor',error
    else:
        raise AssertionError('install accepted altered routine bundle')
    assert populated.runtime_bytes()==before and not (populated.stage/'InstalledArchive').exists()
    print('altered routine bundle refused before install')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        check(pathlib.Path(temp))
