import ast
import gc
import hashlib
import json
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import types

from PatchParallel import PatchParallel


def CheckRefill(source):
    patched = PatchParallel(pathlib.Path(source).read_text())
    for fixed in (False, True):
        text = patched if fixed else patched.replace("    entry['counts']=counts(entry)\n    entries.append(entry)", '    entries.append(entry)', 1)
        tree = ast.parse(text)
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in ('prepare_next','counts')]
        with tempfile.TemporaryDirectory() as temporary:
            home = pathlib.Path(temporary)
            guard = home / 'Guard'
            guard.mkdir()
            root = home / 'Source'
            tool = root / 're/automation/InferenceGrid/RunFeatureCatalogue.py'
            tool.parent.mkdir(parents=True)
            tool.write_text("""import json,pathlib,sqlite3,sys
run=pathlib.Path(sys.argv[sys.argv.index('--directory')+1])
(run/'Store').mkdir(parents=True)
for name in ['AuthoringPlan.json','AuthoringRun.json','Supervisor.json','Registry.json','SolidWorksHost.json','AuthoringSubmissions.json']:
    (run/name).write_text('{}')
connection=sqlite3.connect(run/'Store/ledger.sqlite3')
connection.execute('CREATE TABLE jobs (kind TEXT,state TEXT)')
connection.execute("INSERT INTO jobs VALUES ('capture.catalogue.solidworks.batch','waiting_application')")
connection.commit()
connection.close()
""")
            saved = []
            sample = dict(feature='block',case=dict(recipe='P01',parameters={'width_mm':1},options={}))
            scope = dict(pathlib=pathlib,sqlite3=sqlite3,hashlib=hashlib,json=json,subprocess=subprocess,sys=sys,
                home=home,guard=guard,root=root,pin='fixture',catalogue={},files=['AuthoringPlan.json','AuthoringRun.json','Supervisor.json','Registry.json','SolidWorksHost.json','AuthoringSubmissions.json'],
                entries=[dict(name='Run09',counts={'completed':0,'capture_pending':0},settled=True)],
                state={'next_case_counter':1},known=set(),
                host_policy=types.SimpleNamespace(observe=lambda entries:None,select=lambda:(home/'Host.json',{})),
                BuildAuthorPlan=lambda *args,**kwargs:{'samples':{'block':sample}},
                MakeCase=lambda application,feature,override,mode,**kwargs:{'case':{'id':str(override['parameters']['width_mm'])}},
                prioritize=lambda entry:None,save=lambda:saved.append(True))
            exec(compile(ast.Module(body=functions,type_ignores=[]),'<guard functions>','exec'),scope)
            scope['prepare_next'](213)
            try:
                pending=sum(entry['counts']['capture_pending'] for entry in scope['entries'] if not entry['settled'])
            except KeyError:
                assert not fixed
            else:
                assert fixed and pending == 1 and len(saved) == 1
                assert scope['state'] == {'next_case_counter':129,'last_refill_completed':213}
            scope.clear()
            gc.collect()
    print('full prepare_next process boundary and same-loop summary: original reproduced; fix passed')


if __name__ == '__main__':
    CheckRefill(sys.argv[1])
