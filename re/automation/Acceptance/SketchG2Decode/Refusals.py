import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]).resolve(strict=True);manifest=Path(sys.argv[2]).resolve(strict=True);output=Path(sys.argv[3]).resolve()
sys.path[:0]=[str(root/'src'),str(root/'re/automation')]
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
from convert.adapters.solidworks.Archive.Resolved.ReadResolvedMut import ReadResolvedMut
from convert.adapters.solidworks.Archive.Header.ReadNativeHeader import ReadHeaderGraph
from convert.adapters.solidworks.Archive.Config.ReadConfigMut import ReadConfigMut
from convert.adapters.solidworks.Archive.Cmgr.ReadCmgrMut import ReadCmgrMut
from convert.adapters.solidworks.Archive.Config.MakeLinkContext import MakeLinkContext
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.ClassDescField import KClassDescWord,KClassNameCodec
from convert.adapters.solidworks.Archive.Tags.ReadTag import ReadTag
from convert.adapters.solidworks.Archive.Tags.EncodeTag import EncodeTag
from convert.adapters.solidworks.Archive.Tags.ArchiveTag import ArchiveTag
entry=next(r for r in json.loads(manifest.read_bytes())['inputs'] if r['source_sha256']=='8465a7d176150c80051b8ec18721bcfc3d77a552523a2487c71f3ace833ee4f5')
source=Path(entry['path']);raw=source.read_bytes();assert hashlib.sha256(raw).hexdigest()==entry['source_sha256'];archive=SldprtArchive.from_bytes(raw)
try:ReadNativeLink(archive,0,ReadSource=True);raise AssertionError('unexpected complete fillet grammar')
except (ValueError,TypeError,KeyError) as error:
 assert 'Fillet_c schema 1' in str(error)
 tb=error.__traceback__;entries=None
 while tb:
  if tb.tb_frame.f_code.co_name=='ReadResolvedMut' and 'ReaderValue' in tb.tb_frame.f_locals:entries=tuple(tb.tb_frame.f_locals['ReaderValue'].MapValue.EntryMap.values())
  tb=tb.tb_next
nodes=[e.EntryValue for e in entries if isinstance(e.EntryValue,ArchiveNode) and e.EntryValue.ClassValue.NameValue=='sgPntPntDist' and e.EntryValue.EndOffset is not None]
assert len(nodes)==2;node=min(nodes,key=lambda n:n.StartOffset);original=archive.require('Contents/Config-0-ResolvedFeatures')
tag,descriptor=ReadTag(original,node.StartOffset);assert tag.KindValue=='NewClass'
name_length=KClassDescWord.unpack_from(original,descriptor+KClassDescWord.size)[0];name_begin=descriptor+2*KClassDescWord.size;name_end=name_begin+name_length
assert original[name_begin:name_end].decode(KClassNameCodec)=='sgPntPntDist'
schema=bytearray(original);schema[descriptor:descriptor+KClassDescWord.size]=KClassDescWord.pack(2)
name='sgValG2Dim'.encode(KClassNameCodec);base=original[:descriptor+KClassDescWord.size]+KClassDescWord.pack(len(name))+name+original[name_end:]
null=original[:node.StartOffset]+EncodeTag(ArchiveTag('Null',None))+original[node.EndOffset:]
plane_offset=node.EndOffset-26;assert original[plane_offset:plane_offset+2]==EncodeTag(ArchiveTag('Null',None))
plane=original[:plane_offset]+EncodeTag(ArchiveTag('ObjectRef',node.IndexValue))+original[plane_offset+2:]
cases=[('unmeasured_schema',bytes(schema),19000,'sgPntPntDist schema 2'),('unadmitted_base_class',base,19000,'sgValG2Dim schema 1'),('null_array_element',null,19000,'archive object must be an archive node'),('non_null_plane',plane,19000,'non-null point distance planes are unsupported'),('truncated_vector',original[:node.EndOffset-1],19000,'direction'),('unmeasured_generation',original,18999,'unsupported SOLIDWORKS ordinary body archive version 18999')]
rows=[]
for label,buffer,version,expected in cases:
 header=ReadHeaderGraph(archive.require('Contents/Config-0-ModelHeader'),19000);config=ReadConfigMut(archive.require('Contents/Config-0'),19000,header);manager=ReadCmgrMut(archive.require('Contents/CMgr'),19000);context=MakeLinkContext(config,manager)
 try:ReadResolvedMut(buffer,version,config.MapValue,context,ReadSource=True)
 except (ValueError,TypeError,KeyError) as error:
  assert expected in str(error) and 'Fillet_c' not in str(error),(label,type(error).__name__,str(error));rows.append({'case':label,'fixture':'derived from authenticated resolved stream; not native acceptance evidence','buffer_sha256':hashlib.sha256(buffer).hexdigest(),'declared_generation':version,'error_type':type(error).__name__,'reason':str(error)})
 else:raise AssertionError('malformed/out-of-scope fixture admitted: '+label)
assert hashlib.sha256(source.read_bytes()).hexdigest()==entry['source_sha256']
result={'scope':'A08c-SketchG2','source_sha256':entry['source_sha256'],'cases':rows,'original_unchanged':True,'native_executed':False,'fixture_scope':'actual linked configuration reader to resolved-body reader; full authentic stream except one declared mutation'}
with output.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2);f.write('\n')
print(json.dumps({'refusals':len(rows),'native_executed':False}))
