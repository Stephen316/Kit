"""Build the ordinary fresh configuration with the annular solid's own physical frame."""

from dataclasses import replace
from math import isfinite, pi

from AnnularModel import AnnularModel
from CmgrBossMass import BossMass
from ConfigMass.CacheList import SolidMassCache
from HeaderTail import HeaderBounds
from OrdinaryConfig import BuildOrdinaryConfig, OrdinaryConfig


def annular_bounds(model):
    if type(model) is not AnnularModel:
        raise TypeError("annular bounds need the typed single-body Front profile")
    x, y = model.geometry.center_m
    outer = model.geometry.outer_radius_m
    return HeaderBounds((x - outer, y - outer, 0.0), (x + outer, y + outer, model.depth_mm / 1000))


def calc_annular_mass(model, density):
    bounds = annular_bounds(model)
    if type(density) not in (int, float) or not isfinite(density) or density <= 0:
        raise ValueError("the body must own a positive finite material density")
    inner = model.geometry.inner_radius_m
    outer = model.geometry.outer_radius_m
    height = bounds.Maximum[2]
    base = pi * (outer - inner) * (outer + inner)
    volume = base * height
    area = 2 * base + 2 * pi * (outer + inner) * height
    mass = density * volume
    square_radius_sum = outer * outer + inner * inner
    transverse = mass * (3 * square_radius_sum + height * height) / 12
    axial = mass * square_radius_sum / 2
    centroid = (*model.geometry.center_m, height / 2)
    if not all(isfinite(value) for value in (*bounds.Minimum, *bounds.Maximum, *centroid)) or not all(
        isfinite(value) and value > 0 for value in (volume, area, mass, transverse, axial)
    ):
        raise ValueError("annular physical properties exceed the finite domain")
    return BossMass(centroid, volume, area, mass, (transverse, transverse, axial), (0.0, 0.0, 0.0))


def build_annular_config(generation, state, model):
    if type(state) is not OrdinaryConfig or state.Boss is None or state.Tail.BodyStamp is None:
        raise ValueError("annular configuration requires one explicitly allocated authored solid")
    if state.Tail.HasStaleCache:
        raise ValueError("fresh annular generation cannot invent an original cache selector")
    bounds = annular_bounds(model)
    prior = state.First.Model.Bounds
    if prior is not None and prior != bounds:
        raise ValueError("the attached configuration bounds belong to another shape")
    density = state.First.DensityKgM3
    mass = calc_annular_mass(model, density)
    first = replace(state.First, Model=replace(state.First.Model, Bounds=bounds))
    state = replace(state, First=first)

    def bind_mass(owned, history):
        binding = history.Atom
        if binding is None or binding.Body is not owned.Boss:
            raise ValueError("the annular mass cache requires the actual generated Boss atom")
        return SolidMassCache(binding, owned.Tail.BodyStamp, density, mass)

    return BuildOrdinaryConfig(generation, state, CacheFactory=bind_mass)
