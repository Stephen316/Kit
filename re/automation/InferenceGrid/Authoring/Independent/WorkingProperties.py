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


def Properties(doc,source,pin):
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Container.Archive import ContainerMo
    from convert.adapters.solidworks.Core.Properties.ReadCoreProps import ReadCoreProps
    from convert.adapters.solidworks.Core.Properties.ReadCustomProps import ReadCustomProps
    from convert.adapters.solidworks.Core.Properties.ReadConfigProps import ReadConfigEmpty
    data=source.read_bytes()
    Check(sha256(data).hexdigest()==pin,"changed property input")
    archive=SldprtArchive.from_bytes(data)
    Check(ContainerMo(archive.streams)==19000,"unsupported property version")
    manager=doc.metadata["solidworks.part_text_properties"]["native_manager"]
    Check(manager=="empty_key_zero_file_and_cut_list","unverified property graph")
    owner=ReadConfigEmpty(doc,archive)
    Check(owner and owner["native_configuration_id"]==0 and
          not ReadCoreProps(archive.require("docProps/core.xml")) and
          not ReadCustomProps(archive.require("docProps/custom.xml"),False),"unresolved property scope")
    result=dict(resolved=sha256(archive.require("Contents/Config-0-ResolvedFeatures")).hexdigest(),owner=owner,manager=manager,summary={},custom={},configuration_custom={},
                source=pin,status="decoded_empty_scopes",native_acceptance="not_established")
    info=Information(archive)
    Check(info["configuration"]==owner["name"],"configuration names disagree")
    return dict(result,**info)
