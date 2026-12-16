# Pinned assembly mate sources

Disabling part resolution still leaves nested mates dependent on sibling
assemblies. The V8 engine references `ENSAMBLAJE TURBO.SLDASM`, absent from
the pinned corpus. Supply the verified dependency in a new corpus revision.
A similarly named turbo assembly has different mate identities.

The SDK includes resolved paths in semantic identity. Staging siblings in
a different private directory therefore changed two replay results even
after the displayed paths were normalized. Restore manifest paths before
recomputing the semantic hash and compare both output files across processes.
