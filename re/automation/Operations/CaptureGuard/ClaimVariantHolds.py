import hashlib
import json


def ClaimVariantHolds(ledger):
    path=ledger.objects.root.parent/'CaptureAdmission.json'
    if not path.exists():
        return None
    try:
        record=json.loads(path.read_bytes())
        completed=ledger.db.execute("SELECT id,result FROM jobs WHERE kind='capture.catalogue.solidworks.batch' AND state='completed' ORDER BY id").fetchall()
        token=hashlib.sha256(json.dumps([(row[0],row[1]) for row in completed],separators=(',',':')).encode()).hexdigest()
        if record['status']!='capture' or record['token']!=token:
            return dict(blocked=True,held=[])
        held=record.get('held_jobs',{})
        if not isinstance(held,dict):
            raise ValueError('invalid per variant admission holds')
        for identity,proof in held.items():
            row=ledger.db.execute('SELECT definition_hash FROM jobs WHERE id=?',(identity,)).fetchone()
            if row is None or row[0]!=proof['definition_hash']:
                raise ValueError('held sealed batch definition changed')
        return dict(blocked=False,held=list(held))
    except (OSError,ValueError,TypeError,KeyError):
        return dict(blocked=True,held=[])
