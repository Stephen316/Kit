"""Envelope the annular feature stream and its genuinely linked configuration owners."""

from dataclasses import replace

from CmgrComposition import BuildCmgr, CmgrDocument, CmgrSolidBoss
from CmgrExternal import ExternalFile
from CmgrIndex import CmgrIndex, EncodeCmgrIndex, KConfigurationIndex
from CmgrOpening import CmgrNodeState, CmgrOpenFields, KFirstConfigurationId
from DefinitionStream import EncodePartDefinition
from HeaderSelf import HeaderSelf
from HeaderTail import HeaderTail, KReferenceFlags, WriteModelHdr
from OrdinaryPackage import KConfigManager, KDefinition, KHeaderCopy, KModelHeader
from PartFraming import BuildVersionedArchive
from AnnularConfig import annular_bounds, calc_annular_mass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Cmgr import FeatureStamp, Stamp
from convert.adapters.solidworks.Container.Format import KConfigStream, KResolvedFeaturesStream


def envelope_annular(model, config_state, config, resolved, terminal, logs, definition, file, modified_time):
    """Build the core research archive before kernel partition and native qualification."""
    atom = config.History.Atom
    body_stamp = config_state.Tail.BodyStamp
    bounds = annular_bounds(model)
    if (atom is None or atom.Body is not config_state.Boss or body_stamp is None
            or config_state.First.Model.Bounds != bounds
            or (atom.Body.FeatureId, model.boss_name) != (logs.Revisions[-1].TreeId, logs.Revisions[-1].Name)
            or logs.Revisions[-2].Name != model.profile_name
            or (terminal.document.title, terminal.document.configuration, terminal.document.saved_time)
            != (file.Title, file.ConfigName, file.SavedTime)
            or (file.Title, file.SavedTime) != (config_state.Root.Title, logs.HeaderTime)
            or modified_time < max(log.CreatedTime for log in logs.Revisions)):
        raise ValueError("the annular archive owners must come from the same fresh authored part")
    update = config_state.First.Model.Updates
    if update.Entries != ((logs.UpdateStamp, 1),):
        raise ValueError("the model header and configuration must share the actual rebuild stamp")
    tail = HeaderTail(
        body_stamp, file.SavedTime, modified_time, 4, 2, KReferenceFlags, True, 1, bounds)
    header = WriteModelHdr(KConfigGen, logs, HeaderSelf(replace(file, Flags=8), modified_time), tail).build()
    instant = config_state.Tail.Clock
    boss_clock = Stamp(*terminal.base.feature_time.filetime())
    boss = CmgrSolidBoss(
        atom.AtomId, FeatureStamp(atom.Body.FeatureId, boss_clock), body_stamp,
        calc_annular_mass(model, config_state.First.DensityKgM3))
    opening = CmgrOpenFields(file.ConfigName, CmgrNodeState(0, 0), CmgrNodeState(0, 0x200), instant)
    manager = CmgrDocument(
        opening, config_state.First.Visual, instant, logs.NextTreeId, logs.UpdateStamp, file, boss)
    index = CmgrIndex(
        KFirstConfigurationId, file.ConfigName, logs.UpdateStamp, update.GeometryStamp, modified_time)
    return BuildVersionedArchive(KConfigGen, modified_time, {
        KConfigStream: config.Framed.Data,
        KResolvedFeaturesStream: resolved.framed.Data,
        KModelHeader: header,
        KHeaderCopy: header,
        KConfigManager: BuildCmgr(KConfigGen, manager).build(),
        KConfigurationIndex: EncodeCmgrIndex(KConfigGen, index),
        KDefinition: EncodePartDefinition(definition),
    })
