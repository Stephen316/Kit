# SPDX-License-Identifier: MIT
"""Compare saved assembly dependency metadata with a pinned candidate part."""
import sys
from hashlib import sha256
from pathlib import Path, PureWindowsPath

from ProgressCapture import Worktree


def Check(assembly_path, assembly_sha256, definition_id, candidate_path, candidate_sha256, reader):
    assembly = Path(assembly_path).resolve(strict=True)
    candidate = Path(candidate_path).resolve(strict=True)
    parent_raw, child_raw = assembly.read_bytes(), candidate.read_bytes()
    if (assembly.suffix.casefold() != '.sldasm' or candidate.suffix.casefold() != '.sldprt'
            or sha256(parent_raw).hexdigest()!=assembly_sha256
            or sha256(child_raw).hexdigest()!=candidate_sha256 or type(definition_id) is not int):
        raise ValueError('source pins or requested part definition are invalid')
    root = Path(reader['root']).resolve(strict=True)
    Worktree(root,reader['revision'])
    if sha256((root/'re/automation/Corpus.json').read_bytes()).hexdigest()!=reader['manifest_sha256']:
        raise ValueError('reader manifest changed')
    sys.path.insert(0,str(root/'src'))
    import convert
    if not Path(convert.__file__).resolve(strict=True).is_relative_to(root/'src'):
        raise ValueError('wrong reader already loaded')
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Assembly.Assembly import Elements, Files, Models, XmlRoot

    def Parse(raw, stream):
        archive = SldprtArchive.from_bytes(raw)
        xml = XmlRoot(archive.streams[stream])
        files = Files(xml)
        if len({f.object_id for f in files}) != len(files):
            raise ValueError('duplicate file references')
        by_id = {f.object_id:f for f in files}
        models,_ = Models(xml,by_id)
        elements = Elements(xml,'swFile')
        attributes = {int(e.attrib['id']):e.attrib for e in elements}
        if len(attributes)!=len(elements):
            raise ValueError('duplicate file metadata')
        return archive,by_id,models,attributes

    parent,parent_files,parent_models,parent_attrs = Parse(parent_raw,'swXmlContents/COMPINSTANCETREE')
    choices = [m for m in parent_models if m.object_id==definition_id]
    if len(choices)!=1:
        raise ValueError('assembly definition is absent or ambiguous')
    ref, = choices
    if ref.document_type != 'PART':
        raise ValueError('only part dependencies are supported')
    child,child_files,child_models,child_attrs = Parse(child_raw,'swXmlContents/Features')
    if len(child_files)!=1:
        raise ValueError('candidate part file identity is ambiguous')
    part, = child_files.values()
    candidates = [m for m in child_models if m.file_id==part.object_id
                  and m.configuration_name == ref.configuration_name]
    if len(candidates)!=1:
        raise ValueError('candidate configuration is absent or ambiguous')
    model, = candidates
    required_model = {'swConfigurationName','swConfigurationId','swConfigurationFlags','swLastModifiedStamp'}
    required_file = {'swCreationTime','swDocType'}
    if (not required_model.issubset(dict(ref.attributes)) or not required_model.issubset(dict(model.attributes))
            or not required_file.issubset(parent_attrs[ref.file_id])
            or not required_file.issubset(child_attrs[part.object_id])
            or parent_files[ref.file_id].creation_time<=0 or part.creation_time<=0
            or not ref.configuration_name or ref.configuration_id<0 or model.configuration_id<0
            or ref.last_modified_stamp<0 or model.last_modified_stamp<0):
        raise ValueError('dependency metadata is incomplete')
    parent_file = parent_files[ref.file_id]
    fields = {
        'document_type':(parent_file.document_type,part.document_type),
        'creation_time':(parent_file.creation_time,part.creation_time),
        'configuration_name':(ref.configuration_name,model.configuration_name),
        'configuration_id':(ref.configuration_id,model.configuration_id),
        'configuration_flags':(ref.configuration_flags,model.configuration_flags),
        'last_modified_stamp':(ref.last_modified_stamp,model.last_modified_stamp),
    }
    comparisons = {name:dict(assembly=a,candidate=b,match=a==b) for name,(a,b) in fields.items()}
    source_path_equal = PureWindowsPath(parent_file.source_path) == PureWindowsPath(part.source_path)
    if assembly.read_bytes()!=parent_raw or candidate.read_bytes()!=child_raw:
        raise ValueError('assembly or candidate changed during comparison')
    Worktree(root,reader['revision'])
    return dict(status='metadata_consistent' if all(v['match'] for v in comparisons.values()) else 'metadata_conflict',
                assembly_sha256=assembly_sha256,definition_id=definition_id,candidate_sha256=candidate_sha256,
                reader_revision=reader['revision'],fields=comparisons,stored_path_equal=source_path_equal,
                assembly_local_file_ref=ref.file_id,candidate_local_file_ref=part.object_id,
                assembly_container_file_id=parent.file_id,candidate_container_file_id=child.file_id,
                revision_identity='not_established',native_acceptance='not_established')
