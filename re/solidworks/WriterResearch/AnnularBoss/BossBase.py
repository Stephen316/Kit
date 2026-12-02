"""Generate bounded inherited save and visibility state for an ordinary Boss."""

from dataclasses import dataclass
from math import isfinite
from struct import pack

from BlindBossRecords import KBossClass, PROFILE_CLASS, require_alias, require_intent
from CmgrInherited import KFeatureDisplay
from convert.adapters.solidworks.Container.Archive import EncodeString


@dataclass(frozen=True)
class FeatureRelease:
    file_version: int
    date_code: int
    service_pack: int
    subservice_pack: int
    parasolid_version: int


@dataclass(frozen=True)
class FeatureInstant:
    unix_seconds: int
    fraction_100ns: int

    def filetime(self):
        if (type(self.unix_seconds) is not int or not 0 <= self.unix_seconds <= 0xFFFFFFFF
                or type(self.fraction_100ns) is not int or not 0 <= self.fraction_100ns < 10_000_000):
            raise ValueError("feature history requires a valid registration instant and fractional ticks")
        ticks = (self.unix_seconds + 11644473600) * 10_000_000 + self.fraction_100ns
        return ticks >> 32, ticks & 0xFFFFFFFF


@dataclass(frozen=True)
class BossBaseState:
    boss: object
    profile: object
    creation_release: FeatureRelease
    last_update_version: tuple[int, int]
    update_stamp: int
    feature_time: FeatureInstant
    regeneration_seconds: float
    visible: bool


def write_boss_base(writer, generation, intent, boss_object, profile_object, state):
    """File the reached feature body between its single parent and configured output roster."""
    require_intent(generation, intent)
    require_alias(writer, boss_object, KBossClass)
    require_alias(writer, profile_object, PROFILE_CLASS)
    if type(state) is not BossBaseState or state.boss is not intent or state.profile is not intent.profile:
        raise ValueError("saved base state must belong to the actual Boss and profile")
    if state.visible is not True:
        raise ValueError("only the independently observed visible Boss base can be filed")
    write_inherited_feature(writer, generation, state)
    writer.raw(pack("<i3H", 0, 0, 0, 0))


def write_inherited_feature(writer, generation, state):
    """Write the ordinary inherited fields shared by the circular profile and Boss."""
    release = state.creation_release
    if (type(release) is not FeatureRelease or type(state.last_update_version) is not tuple
            or len(state.last_update_version) != 2 or type(state.feature_time) is not FeatureInstant):
        raise ValueError("Boss base requires explicit creation, update and registration state")
    signed = (*state.last_update_version, release.file_version, release.date_code, release.parasolid_version)
    if (any(type(value) is not int or not 0 <= value <= 0x7FFFFFFF for value in signed)
            or not 0 < release.file_version <= generation or not 0 < state.last_update_version[0] <= generation
            or any(type(value) is not int or not 0 <= value <= 0xFF for value in (release.service_pack, release.subservice_pack))
            or type(state.update_stamp) is not int or not 0 <= state.update_stamp <= 0xFFFFFFFF
            or type(state.regeneration_seconds) is not float or not isfinite(state.regeneration_seconds)
            or state.regeneration_seconds < 0):
        raise ValueError("Boss base has out-of-range feature version, update or regeneration state")
    high, low = state.feature_time.filetime()
    writer.raw(pack("<iiIBiiiidiH", 0, 0, state.update_stamp, 0, 0, *state.last_update_version,
                    release.file_version, state.regeneration_seconds, release.date_code, 0))
    writer.raw(EncodeString(""))
    writer.raw(pack("<BHHBIHhf", *KFeatureDisplay))
    writer.raw(pack("<2iHIBBiiiIIHii", 0, 0, 0, 0, release.service_pack, release.subservice_pack,
                    0, int(not state.visible), -1, high, low, 2, release.parasolid_version, 1))
