# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path


def Prepare(source, output):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != "d626938ccd6c3734ad846053598cda87fafcd61033400bc1968befad3d6a0e5d":
        raise ValueError("unrecognized guard revision, inspect its admission and custody checks")
    text = raw.decode("utf-8").replace("\r\n", "\n")
    policy = Path(__file__).with_name("EvidenceRefill.py").read_text(encoding="utf-8")
    start = text.index("known=set(reserved)")
    end = text.index("def now()", start)
    text = text[:start] + policy + "\n" + text[end:]
    start = text.index("    mode=('qualification'")
    end = text.index("    name='Run'", start)
    text = text[:start] + """    selection=NextGrid(catalogue,pin,entries,reserved,{'P05','revolve-cut'})
    state['refill_evidence']={k:v for k,v in selection.items() if k!='cases'}
    cases=selection['cases']
    mode=selection['mode']
    if not cases:
        state['admission_wait']='no untouched executable scope; investigate retained evidence'
        return False
    cohort_root,cohort_pin,selected_host,actual_host=successor_inputs(mode,selected_host,host_receipt)
    if cohort_pin!=pin or cohort_root!=root:
        raise ValueError('refill source changed')
""" + text[end:]
    text = text.replace("'cases':128,", "'cases':len(cases),")
    text = text.replace("state.update(next_case_counter=counter,", "state.update(")
    text = text.replace("    case_file.write_text(json.dumps({'schema_version':1,'cases':cases},indent=2))",
                        """    with case_file.open('x',encoding='utf-8') as stream:
        json.dump({'schema_version':1,'cases':cases},stream,indent=2)""")
    text = text.replace("    entry={'generated_host':", """    sealed=json.loads((run/'AuthoringPlan.json').read_bytes())
    if (sealed['source_revision']!=pin or sealed['mode']!=mode
            or sorted(sealed['samples'])!=sorted(selection['identities'])):
        raise ValueError('prepared cohort differs from selected evidence')
    entry={'generated_host':""")
    text = text.replace("    state['adopted_supervisors']=adopted", """    parked=PendingHolds(entries)
    state['retained_feature_holds']=parked
    state['held_capture_batches']=sum(entry['counts']['capture_pending'] for entry in entries if entry['name'] in parked)
    state['adopted_supervisors']=adopted""")
    text = text.replace("and entry['name'] not in children]", "and entry['name'] not in children and entry['name'] not in parked]")
    text = text.replace("for entry in entries if not entry['settled'])",
                        "for entry in entries if not entry['settled'] and entry['name'] not in parked)")
    text = text.replace("def save():", """def save():
    if 'parked' in globals():
        state['pending_capture_batches']=sum(entry['counts']['capture_pending'] for entry in entries if not entry['settled'] and entry['name'] not in parked)""")
    if "and entry['name'] not in children and entry['name'] not in parked]" not in text:
        raise ValueError("guard admission did not match")
    compile(text, str(output), "exec")
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


if __name__ == "__main__":
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    Prepare(args.source, args.output)
