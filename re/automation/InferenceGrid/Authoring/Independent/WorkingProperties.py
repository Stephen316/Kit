# SPDX-License-Identifier: MIT
"""Read the keyed empty manager separately from the configuration mass cache."""
from hashlib import sha256
import re


def Check(ok,reason):
    if not ok:
        raise ValueError(reason)


def Information(archive):
    from convert.adapters.solidworks.Core.Properties.ReadPropRoot import ReadPropRoot
    from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.InfoSchema import KInfoNames
    from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.InfoValues import (
        KInfoNamespace,KInfoXml,KVariantNs,ReadInfoScalar)
    root=ReadPropRoot(archive.require(KInfoXml))
    section,=root
    Check(root.tag=="{"+KInfoNamespace+"}Properties" and not root.attrib and
          section.tag=="propertySection" and section.attrib==dict(name="UserDefinedProperties",
          fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}"),"invalid information section")
    page,*rows=section.findall("property")
    code,=page
    Check(page.attrib==dict(name="",pid="1") and code.tag=="{"+KVariantNs+"}i2"
          and not len(code) and not code.attrib and code.text=="65001","unsupported information encoding")
    key="SW-MassProp-Config-0"
    names=list(KInfoNames)
    result={}
    if len(rows)==len(names)+1:
        extra=rows.pop()
        scalar,=extra
        Check(extra.attrib==dict(name=key,pid="50") and scalar.tag=="{"+KVariantNs+"}lpstr"
              and not len(scalar) and not scalar.attrib,"unknown configuration cache")
        parts=(scalar.text or "").split(", ")
        Check(len(parts)==14 and all(re.fullmatch(r"-?[0-9]{1,24}\.[0-9]{16}" if i<12 else
              r"-?[0-9]{1,24}\.[0-9]{6}",v) for i,v in enumerate(parts)),"unsupported mass record")
        result["mass_record"]=parts
    values={name:ReadInfoScalar(row,i,name) for i,(name,row) in enumerate(zip(names,rows,strict=True),3)}
    expected={("","0")}|{(name,str(i)) for i,name in enumerate(names,3)}
    expected.update((name+"("+name.removeprefix("SW-")+")",str(i)) for i,name in enumerate(names[:15],3))
    if "mass_record" in result:
        expected.add((key,"50"))
    aliases=section.findall("propertyNameDictionaryElement")
    Check(len(aliases)==len(expected) and len(section)==len(aliases)+len(section.findall("property"))
          and all(len(t.attrib)==2 and not len(t) and not t.text for t in aliases)
          and {(t.get("name"),t.get("pid")) for t in aliases}==expected,"information dictionary mismatch")
    result["configuration"]=values["SW-Configuration Name"]
    result["unit_system"]=values["SW_UnitSystem"]
    Check(all(not values["SW-"+name] for name in ("Author","Title","Subject","Comments","Keywords")),
          "nonempty cached summary")
    return result


def EmptyKeyZeroManager(archive):
    from functools import partial
    from convert.adapters.solidworks.Archive.Properties.ReadPropManager import (
        ArchiveMaps,BinaryReader,BodyContext,GraphReader,KManagerFields,KManagerSchemas,
        KPropManager,KPropertyLayoutVersion,ReadNodeMut,ReadPropNodeMut)
    from convert.adapters.solidworks.Archive.Properties.CheckEmptyProps import RequireOwner,CheckEmptyProps
    data=archive.require("Contents/CusProps")
    context=BodyContext(KPropertyLayoutVersion,KManagerFields,{},KManagerSchemas)
    reader=GraphReader(BinaryReader(data),ArchiveMaps(1),partial(ReadPropNodeMut,context))
    root=ReadNodeMut(reader)
    Check(root is not None and root.ClassValue==KPropManager and not reader.Cursor.GetRemaining(),
          "unresolved property manager framing")
    fields=root.FieldsValue
    Check(tuple(fields[k] for k in ("f0c","f08","n20","f54"))==(-1,1,1,0),"unverified property graph")
    row,=fields["f20"]
    container=RequireOwner(row["o"],"moCusPropContainer_c")
    owner=RequireOwner(container["f08"],"moFilePropContainer_c")
    Check(row["key"]==0 and owner["f08"] is None and owner["f10"] is None and
          container["f18"] is None and container["f20"]==0,"nonempty or unsupported file property scope")
    if container["f10"] is None:
        manager="empty_key_zero_file_only";cut_list_owner="absent"
    else:
        cut=RequireOwner(container["f10"],"moCutListPropContainer_c")
        Check(type(cut["n08"]) is int and type(cut["n38"]) is int and cut["n08"]==cut["n38"]==0
              and type(cut["f08"]) is list and type(cut["f38"]) is list and not cut["f08"] and not cut["f38"],"nonempty cut-list property scope")
        CheckEmptyProps(root)
        manager="empty_key_zero_file_and_cut_list";cut_list_owner="empty_concrete_owner"
    return dict(manager=manager,cut_list_owner=cut_list_owner,property_stream_sha256=sha256(data).hexdigest())


def FileOnlyManager(archive):
    result=EmptyKeyZeroManager(archive)
    Check(result["cut_list_owner"]=="absent","not a file-only empty property manager")
    return result


def Properties(doc,source,pin):
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Container.Archive import ContainerMo
    from convert.adapters.solidworks.Core.Properties.ReadCoreProps import ReadCoreProps
    from convert.adapters.solidworks.Core.Properties.ReadCustomProps import ReadCustomProps
    from convert.adapters.solidworks.Core.Properties.ReadConfigProps import ReadConfigEmpty
    source=source.absolute()
    Check(source.resolve(strict=True)==source,"redirected property input")
    data=source.read_bytes()
    Check(sha256(data).hexdigest()==pin and doc.source.sha256==pin,"changed or mismatched property input")
    archive=SldprtArchive.from_bytes(data)
    Check(archive.format_version==4 and ContainerMo(archive.streams)==19000,"unsupported property version")
    proof=EmptyKeyZeroManager(archive);manager=proof["manager"]
    state=doc.metadata.get("solidworks.part_text_properties",{})
    marker=state.get("native_manager") if isinstance(state,dict) or hasattr(state,"get") else None
    Check(marker is None or marker==manager,"native property metadata contradicts source graph")
    owner=ReadConfigEmpty(doc,archive)
    Check(owner and owner["native_configuration_id"]==0 and
          not ReadCoreProps(archive.require("docProps/core.xml")) and
          not ReadCustomProps(archive.require("docProps/custom.xml"),False),"unresolved property scope")
    result=dict(resolved=sha256(archive.require("Contents/Config-0-ResolvedFeatures")).hexdigest(),owner=owner,manager=manager,summary={},custom={},configuration_custom={},
                source=pin,status="decoded_empty_scopes",native_acceptance="not_established")
    streams=("Contents/CusProps","docProps/core.xml","docProps/custom.xml","docProps/Config-0-Properties.xml")
    result["scope_stream_sha256"]={name:sha256(archive.require(name)).hexdigest() for name in streams}
    info=Information(archive)
    Check(info["configuration"]==owner["name"],"configuration names disagree")
    if proof["cut_list_owner"]=="absent":
        Check("mass_record" not in info,"unexpected mass cache on file-only property scope")
        result.update(proof,status="decoded_file_and_configuration_only")
    else:
        result.update(proof,cut_list_custom={})
    Check(source.read_bytes()==data,"property input changed during decoding")
    return dict(result,**info)


def AttachScopes(doc, evidence):
    from dataclasses import replace
    from interchange.Core.Common import FreezeMapping
    Check(evidence["source"]==doc.source.sha256 and
          evidence["status"] in ("decoded_empty_scopes","decoded_file_and_configuration_only"),
          "unbound working property evidence")
    owner=evidence["owner"]
    config,=doc.configurations
    native=config.attributes.get("native_configuration_id")
    Check(type(native) is int and native==owner["native_configuration_id"]==0 and
          config.id==owner["configuration_id"] and config.name==owner["name"],
          "configuration owner differs from working property evidence")
    metadata=dict(doc.metadata)
    attributes=dict(config.attributes)
    Check(metadata["solidworks.part_text_properties"]["status"]=="unsupported" and
          "solidworks.research_property_scopes" not in metadata and
          "custom_properties" not in attributes and
          not {"custom_properties","document_summary"}.intersection(metadata),
          "refusing to overwrite existing property fields")
    Check(all(evidence[key]=={} for key in ("summary","custom","configuration_custom")),
          "nonempty fields require a literal property reader")
    metadata["document_summary"]=evidence["summary"]
    metadata["custom_properties"]=evidence["custom"]
    attributes["custom_properties"]=evidence["configuration_custom"]
    metadata["solidworks.research_property_scopes"]={key:evidence[key] for key in
        ("status","owner","source","manager","resolved","native_acceptance")}
    if "cut_list_owner" in evidence:
        metadata["solidworks.research_property_scopes"]["cut_list_owner"]=evidence["cut_list_owner"]
    if "cut_list_custom" in evidence:
        Check(evidence["cut_list_owner"]=="empty_concrete_owner" and evidence["cut_list_custom"]=={},"unverified cut-list properties")
        metadata["solidworks.research_property_scopes"]["cut_list_custom"]=evidence["cut_list_custom"]
    if "property_stream_sha256" in evidence:
        metadata["solidworks.research_property_scopes"]["property_stream_sha256"]=evidence["property_stream_sha256"]
    if "scope_stream_sha256" in evidence:
        pins=evidence["scope_stream_sha256"];required={"Contents/CusProps","docProps/core.xml","docProps/custom.xml","docProps/Config-0-Properties.xml"}
        Check(isinstance(pins,dict) and set(pins)==required and all(isinstance(value,str) and re.fullmatch(r"[a-f0-9]{64}",value) for value in pins.values())
              and pins["Contents/CusProps"]==evidence.get("property_stream_sha256"),"invalid property scope pins")
        metadata["solidworks.research_property_scopes"]["scope_stream_sha256"]=pins
    return replace(doc,metadata=FreezeMapping(metadata),
                   configurations=(replace(config,attributes=FreezeMapping(attributes)),))


def LiteralProperties(doc,source,pin):
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Container.Archive import ContainerMo
    from convert.adapters.solidworks.Core.Properties.ReadPartText import ReadPartText
    source=source.absolute()
    Check(source.resolve(strict=True)==source,"redirected property input")
    data=source.read_bytes()
    Check(sha256(data).hexdigest()==pin and doc.source.sha256==pin,"changed or mismatched property input")
    archive=SldprtArchive.from_bytes(data)
    Check(archive.format_version==4 and ContainerMo(archive.streams)==19000,"unsupported property version")
    state=doc.metadata.get("solidworks.part_text_properties",{})
    Check(state.get("status")=="complete" and state.get("profile")=="compatible_literal_text" and
          tuple(state.get("configuration_ids",()))==(0,),"unqualified literal property profile")
    text=ReadPartText(doc,archive)
    Check(text is not None and text.SummaryFields is not None and text.DocumentFields is not None and
          set(text.ConfigFields)=={0},"unresolved literal property scopes")
    config,=doc.configurations
    Check(type(config.attributes.get("native_configuration_id")) is int and
          config.attributes.get("native_configuration_id")==0,"unresolved configuration owner")
    Check(doc.metadata.get("document_summary")==text.SummaryFields and
          doc.metadata.get("custom_properties")==text.DocumentFields and
          config.attributes.get("custom_properties")==text.ConfigFields[0],"property scope conflicts with working document")
    streams=("Contents/CusProps","docProps/core.xml","docProps/custom.xml","docProps/Config-0-Properties.xml","Contents/Config-0-ResolvedFeatures")
    pins={name:sha256(archive.require(name)).hexdigest() for name in streams}
    Check(source.read_bytes()==data,"property input changed during decoding")
    return dict(status="decoded_literal_scopes",source=pin,owner=dict(configuration_id=config.id,
        native_configuration_id=0,name=config.name),summary=text.SummaryFields,custom=text.DocumentFields,
        configuration_custom=text.ConfigFields[0],scope_stream_sha256=pins,
        cut_list_owner="not_established",information_cache="not_compared",native_acceptance="not_established")
