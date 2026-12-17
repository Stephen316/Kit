# SPDX-License-Identifier: MIT
"""Recover spatial sketch point fields from counted arrays in pinned native parts."""
import base64,json,math,struct,sys
from hashlib import sha256
from pathlib import Path

def require(test,reason):
    if not test:raise ValueError(reason)

def xyz(data):
    if (len(data)<104 or data[:17]!=bytes.fromhex("ffff1f0003ffffffffffffffff000080bf")
        or data[23:27].hex() not in ("04000200","05000100","18000300")
        or data[27:37]!=bytes.fromhex("01000000000080bf0000")
        or struct.unpack_from("<I",data,37)[0] not in (4,5)
        or data[41:66]!=struct.pack("<7xddH",1.,0.,14)
        or data[94:104]!=bytes(6)+struct.pack("<i",-2)):
        return None
    values=struct.unpack_from("<ddd",data,66)
    require(all(math.isfinite(v*1000) for v in values),"nonfinite spatial point")
    return values

def points(doc,archive):
    result=[]
    for sketch in doc["sketches"]["$tuple"]:
        entities=sketch["entities"]["$tuple"]
        if not entities:continue
        def span(entity):
            spans=entity["provenance"]["spans"]["$tuple"]
            return spans[0] if len(spans)==1 and spans[0]["record_kind"]=="sketch-native-marker" else None
        first=span(entities[0])
        if not first or first["offset"]<14:continue
        name=first["stream"]
        if not name.endswith("-ResolvedFeatures"):continue
        stream=archive.require(name)
        count=struct.unpack_from("<i",stream,first["offset"]-14)[0]
        if not 0<count<=len(entities):continue
        spans=[span(t) for t in entities[:count]]
        if not all(s and s["stream"]==name for s in spans):continue
        if any(a["offset"]+a["length"]!=b["offset"] for a,b in zip(spans,spans[1:])):continue
        rows=[]
        for slot,s in enumerate(spans):
            entity=entities[slot]
            if entity["geometry"]["$type"]!="NativeGeometry":continue
            i,size=s["offset"],s["length"]
            if size not in (166,170,176,186):continue
            raw=stream[i:i+size]
            record=entity["geometry"]["data"].get("record_data")
            if not record:continue
            require(len(raw)==size and raw==base64.b64decode(record["$bytes"],validate=True),
                "native point span differs from paired document")
            values=xyz(raw)
            if values is None:continue
            number=struct.unpack_from("<i",stream,i-4)[0]
            require(entity["attributes"]["object_index"]==(number if number>=0 else None),
                "changed spatial point identity")
            rows.append(dict(entity=entity["id"],slot=slot,offset=i+66,xyz_m=values,
                xyz_mm=[v*1000 for v in values],object_index=number))
        if rows:
            by_value={}
            for row in rows:
                by_value.setdefault(struct.pack("<ddd",*row["xyz_m"]),[]).append(row)
            for s in spans:
                i=s["offset"]
                raw=stream[i:i+s["length"]]
                if raw[35:37]==bytes(2):continue
                j=raw.find(bytes.fromhex("fffeff"))
                if j<0 or j+4>len(raw):continue
                end=j+4+2*raw[j+3]
                if raw[end:end+29]!=struct.pack("<I7xddH",4,1.,0.,14):continue
                try:label=raw[j+4:end].decode("utf-16le")
                except UnicodeError:continue
                if label.count("@")!=1 or not all(label.split("@")):continue
                hits=by_value.get(raw[end+29:end+53],[])
                if len(hits)==1:
                    hits[0].setdefault("matching_references",[]).append(dict(label=label,offset=i+end+29))
            result.append(dict(sketch=sketch["id"],stream=name,count=count,
                count_offset=first["offset"]-14,points=rows))
    return result

def run():
    root=Path.cwd()
    sys.path[:0]=[str(root/"src"),str(root/"re/automation")]
    from SolidworksReader import load_manifest,read_tree,pinned_asset,read_pinned_blob,open_blob_batch,reader_state
    from convert.adapters.solidworks.Core.Adapter import SldprtArchive
    job=json.load(sys.stdin)
    spec=job["spec"]
    before=reader_state(root)
    manifest,raw=load_manifest(root/"re/automation/Corpus.json")
    require(before[2]==spec["revision"] and sha256(raw).hexdigest()==spec["manifest_sha256"],"changed reader")
    tree=read_tree(root,manifest["source_revision"])
    output=Path(job["output"]).resolve(strict=True)
    results={}
    with open_blob_batch(root) as process:
        for name,entry in job["documents"].items():
            try:
                asset=pinned_asset(manifest,tree,name)
                folder=output/entry["directory"]
                require(folder.resolve(strict=True)==folder and folder.parent.parent==output and
                    folder.name=="First","unexpected paired path")
                path=folder/"document.json"
                require(path.resolve(strict=True)==path and path.stat().st_size<=64*1024*1024,"invalid part document")
                data=path.read_bytes()
                require(sha256(data).hexdigest()==entry["sha256"]["document.json"],"changed document")
                doc=json.loads(data)
                require(doc["source"]["sha256"]==asset["sha256"] and asset["format"]=="sldprt","wrong part")
                archive=SldprtArchive.from_bytes(read_pinned_blob(process,asset))
                results[name]=dict(source_sha256=asset["sha256"],sketches=points(doc,archive))
            except (OSError,ValueError,TypeError,KeyError,struct.error) as error:
                results[name]=dict(error=str(error)[:200])
    require(before==reader_state(root) and raw==(root/"re/automation/Corpus.json").read_bytes(),"changed reader sources")
    print(json.dumps(results,sort_keys=True,allow_nan=False))

if __name__=="__main__":run()
