# SPDX-License-Identifier: MIT
"""Bind a qualified hole support candidate to an exact working document receipt."""
import json
import math
from hashlib import sha256
from pathlib import Path


class Hold(ValueError):
    pass


def Need(condition,reason):
    if not condition:raise Hold(reason)


def Pin(value):
    return isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value)


def Read(path):
    path=Path(path).absolute();Need(path.resolve(strict=True)==path and path.is_file(),"redirected working evidence")
    return path.read_bytes()


def Tuple(value):
    Need(isinstance(value,dict) and set(value)=={'$tuple'} and isinstance(value['$tuple'],list),"malformed serialized tuple")
    return value['$tuple']


def Vector(value):
    return [value[k] for k in ('x','y','z')]


def Near(a,b):
    return len(a)==len(b) and all(type(x) in (int,float) and type(y) in (int,float) and math.isfinite(x) and math.isfinite(y) and math.isclose(x,y,rel_tol=1e-10,abs_tol=1e-8) for x,y in zip(a,b,strict=True))


def Bind(entry,folder,cycle_path,cycle_sha256):
    try:
        Need(isinstance(entry,dict) and entry.get('strict') is True and Pin(entry.get('sha256')) and Pin(entry.get('document'))
             and Pin(cycle_sha256),"working binding pins missing")
        pin=entry['sha256'];source=Path(entry['source']).absolute();source_raw=Read(source)
        Need(sha256(source_raw).hexdigest()==pin,"working source changed")
        folder=Path(folder).absolute();Need(folder.resolve(strict=True)==folder and folder.is_dir(),"working document folder changed")
        document_path=folder/'document.json';doc_raw=Read(document_path);Need(sha256(doc_raw).hexdigest()==entry['document'],"working document changed")
        doc=json.loads(doc_raw);Need(doc['source']['sha256']==pin,"working document source differs")
        cycle_path=Path(cycle_path).absolute();Need(cycle_path.name=='HoleSupportCycle.json',"unexpected cycle artifact")
        cycle_raw=Read(cycle_path);Need(sha256(cycle_raw).hexdigest()==cycle_sha256,"qualification artifact changed")
        cycle=json.loads(cycle_raw);Need(cycle.get('status')=='qualified_candidate' and cycle.get('publication') is False
            and cycle.get('capture_authorized') is False and cycle.get('native_acceptance')=='not_established'
            and pin in cycle.get('sources',[]) and Pin(cycle.get('plan_sha256')) and Pin(cycle.get('proof_sha256')),
            "qualified cycle evidence missing")
        transfer=cycle['support_projection'];Need(transfer.get('status')=='complete' and transfer.get('publication') is False
            and transfer.get('native_acceptance')=='not_established' and transfer.get('proof_sha256')==cycle['proof_sha256']
            and Pin(transfer.get('graph_sha256')),"qualified projection evidence missing")
        projected=transfer['targets'].get(pin);Need(isinstance(projected,dict) and projected.get('status')=='provisional'
            and projected.get('source')==pin and projected.get('proof_sha256')==cycle['proof_sha256']
            and projected.get('graph_sha256')==transfer['graph_sha256'] and projected.get('publication') is False
            and projected.get('native_acceptance')=='not_established',"source projection is held or differs")
        proof_path=Path(cycle['proof_path']).absolute();Need(proof_path.name=='HoleSupportQualification.json',"unexpected qualification proof")
        proof_raw=Read(proof_path);Need(sha256(proof_raw).hexdigest()==cycle['proof_sha256'],"qualification proof changed")
        proof=json.loads(proof_raw);Need(proof.get('status')=='qualified_candidate' and proof.get('plan_sha256')==cycle['plan_sha256']
            and proof.get('publication') is False and proof.get('native_acceptance')=='not_established',"qualification proof differs")
        att=projected['build_attestation'];Need(att.get('source')==pin and att.get('build')==proof['model']['build']
            and isinstance(att.get('evidence'),list) and att['evidence'] and all(e.get('source')==pin
            and e.get('build')==att['build'] and e.get('provenance') in ('retained','owner_report')
            and Pin(e.get('checkpoint')) and Pin(e.get('native')) for e in att['evidence']),"source build attestation differs")
        local=entry.get('hole_profile');Need(isinstance(local,dict) and local.get('status')=='provisional'
            and local.get('source')==pin and local.get('document')==entry['document'] and local.get('build')==att['build']
            and local.get('build_basis')=='source_attestation' and local.get('publication') is False
            and local.get('native_acceptance')=='not_established',"bound local hole evidence missing")
        graph=projected['graph'];signature=graph['signature'];model=proof['model']
        Need(graph.get('status')=='qualified_graph_candidate' and graph.get('face_occurrence_status')=='not_established'
            and signature.get('shape')==model['shape']==['moSketchHole','boss_positive_cap']
            and signature.get('axes')==model['axes'] and model.get('relation')=='seed_positive_end_cap'
            and model.get('status')=='training_candidate',"qualified graph differs from model")
        features=Tuple(doc['feature_timeline']);sketches=Tuple(doc['sketches']);planes=Tuple(doc['support_planes'])
        holes=[f for f in features if f['id']==graph['hole']];bosses=[f for f in features if f['id']==graph['support_owner']]
        Need(len(holes)==len(bosses)==1,"serialized feature owner ambiguous");hole=holes[0];boss=bosses[0];ha=hole['attributes'];ba=boss['attributes']
        Need(entry['hole_owners']==[hole['id']] and hole['sketch_id']==graph['owner']==local['fields']['owner']
            and hole['id']==local['fields']['feature'] and not hole['suppressed'] and not boss['suppressed']
            and ba['native_type']=='Extrusion' and ha['native_type']=='Cut' and ba['native_object_id']==graph['support_owner_native_id']
            and ba['family_code']==signature['seed_family']==320 and ba['schema_code']==signature['seed_schema']
            and ba['operation_code']==0 and ba['termination_code']==0 and ba['direction_multiplier']==1
            and ha['family_code']==signature['hole_family']==458 and ha['schema_code']==signature['hole_schema']
            and ha['operation_code']==2 and ha['termination_code']==signature['hole_termination'] and boss['order']<hole['order']
            and boss['id'] in Tuple(hole['input_feature_ids']),"serialized support feature graph differs")
        definition=hole['definition']
        Need(definition.get('$type')=='HoleFeature' or definition.get('object_data',{}).get('native_class')=='moSketchHole',
             "serialized hole feature class differs")
        refs=[Tuple(ref) for ref in Tuple(ha['native_selection_references'])]
        Need(refs and all(len(ref)==2 and ref[0]==ba['native_object_id'] for ref in refs)
             and sorted(ref[1] for ref in refs)==signature['face_occurrences'],"serialized face references differ")
        hole_sketch=[s for s in sketches if s['id']==graph['owner']];seed_sketch=[s for s in sketches if s['id']==boss['sketch_id']]
        Need(len(hole_sketch)==len(seed_sketch)==1,"serialized sketch owner ambiguous");hole_sketch=hole_sketch[0];seed_sketch=seed_sketch[0]
        Need(hole_sketch['attributes'].get('support_plane_source')=='stream-order',"hole support is outside fallback scope")
        circles=[e for e in Tuple(hole_sketch['entities']) if e['kind']['value']=='circle']
        Need(len(circles)==1 and circles[0]['id']==graph['circle']==local['fields']['circle'],"serialized hole circle differs")
        circle=circles[0]['geometry'];center=[circle['center']['x'],circle['center']['y']];radius=circle['radius']
        Need(Near(center,graph['center_local_mm']) and Near(center,signature['circle_center'])
             and math.isclose(radius,graph['radius_mm'],rel_tol=1e-10,abs_tol=1e-9)
             and math.isclose(radius,local['fields']['radius_mm'],rel_tol=1e-10,abs_tol=1e-9),"serialized hole geometry differs")
        lines=[e for e in Tuple(seed_sketch['entities']) if not e['construction']]
        Need(len(lines)==4 and all(e['kind']['value']=='line' for e in lines),"serialized seed boundary differs")
        edges=sorted([sorted([[e['geometry']['start']['x'],e['geometry']['start']['y']],
                              [e['geometry']['end']['x'],e['geometry']['end']['y']]]) for e in lines])
        Need(edges==signature['seed_edges'],"serialized seed boundary changed")
        seed_planes=[p for p in planes if p['id']==seed_sketch['support_plane_id']];Need(len(seed_planes)==1,"serialized seed plane ambiguous")
        seed_plane=seed_planes[0];transform=seed_plane['transform'];origin=Vector(transform['origin']);x=Vector(transform['x_axis']);y=Vector(transform['y_axis']);normal=Vector(transform['z_axis'])
        Need(seed_plane['support_selection_id'] is None and seed_sketch['attributes'].get('support_plane_source') in ('plane-reference','typed-archive-reference')
            and seed_sketch['attributes'].get('support_plane_native_id')==seed_plane['attributes'].get('native_object_id')
            and Near(origin,signature['seed_origin']) and all(Near(axis,signature['axes'][key]) for axis,key in ((x,'x_axis'),(y,'y_axis'),(normal,'normal'))),"serialized seed frame differs")
        scalar=graph['depth_scalar'];parameters=[p for p in Tuple(doc['parameters']) if p['id'] in Tuple(boss['parameter_ids']) and p['name']==scalar['name']]
        Need(len(parameters)==1 and scalar['name']==signature['depth_scalar']=='seed_height_mm',"serialized seed depth owner differs")
        param=parameters[0];spans=Tuple(param['provenance']['spans'])
        Need(param['attributes'].get('native_role')=='native' and param['attributes'].get('native_unit')=='m'
            and math.isclose(param['attributes']['native_value'],scalar['value'],rel_tol=1e-10,abs_tol=1e-12)
            and any(s['stream']=='Contents/Config-0-ResolvedFeatures' and s['record_kind']=='dimension-scalar'
                    and s['offset']==scalar['offset'] and s['length']==8 for s in spans),"serialized seed scalar differs")
        depth=scalar['value']*1000;frame=graph['frame'];expected=[origin[i]+normal[i]*depth for i in range(3)]
        world=[expected[i]+center[0]*x[i]+center[1]*y[i] for i in range(3)]
        Need(math.isclose(depth,graph['depth_mm'],rel_tol=1e-10,abs_tol=1e-8) and Near(frame['origin'],expected)
            and Near(frame['center_world_mm'],world) and all(Near(frame[k],v) for k,v in (('x_axis',x),('y_axis',y),('normal',normal))),"qualified frame differs from serialized graph")
        Need(Read(source)==source_raw and Read(document_path)==doc_raw and Read(cycle_path)==cycle_raw and Read(proof_path)==proof_raw,"working evidence changed during binding")
        return dict(status='provisional',source=pin,document=entry['document'],hole_owner=hole['id'],sketch_owner=hole_sketch['id'],
                    support_owner=boss['id'],support_owner_status='qualified_graph_candidate',face_occurrence_status='not_established',
                    frame=frame,build=att['build'],proof_sha256=cycle['proof_sha256'],graph_sha256=transfer['graph_sha256'],
                    publication=False,native_acceptance='not_established')
    except (ValueError,TypeError,KeyError,OSError,AttributeError,OverflowError) as error:
        return dict(status='held',reason=str(error)[:300],publication=False,native_acceptance='not_established')
