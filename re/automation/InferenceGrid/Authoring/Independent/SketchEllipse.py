# SPDX-License-Identifier: MIT
from math import cos, dist, floor, fsum, hypot, isfinite, pi, sin


TOLERANCE = 1e-6


def _point(value):
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise ValueError("native ellipse point must have three coordinates")
    if any(type(x) not in (int, float) or not isfinite(x) for x in value) or abs(value[2]) > 1e-7:
        raise ValueError("native ellipse point must be finite and planar")
    return value[:2]


def _integral(a, b, major, minor):
    def speed(t):
        return hypot(major * sin(t), minor * cos(t))

    def estimate(lo, hi):
        return (hi - lo) * (speed(lo) + 4 * speed((lo + hi) / 2) + speed(hi)) / 6

    def refine(lo, hi, whole, tolerance, depth):
        mid = (lo + hi) / 2
        left, right = estimate(lo, mid), estimate(mid, hi)
        correction = (left + right - whole) / 15
        if abs(correction) <= tolerance:
            return left + right + correction
        if depth == 0:
            raise ValueError("ellipse arc length did not converge")
        return (refine(lo, mid, left, tolerance / 2, depth - 1)
                + refine(mid, hi, right, tolerance / 2, depth - 1))

    quarter = pi / 2
    cuts = [a]
    for index in range(floor(a / quarter) + 1, floor(b / quarter) + 1):
        split = index * quarter
        if a < split < b:
            cuts.append(split)
    cuts.append(b)
    tolerance = TOLERANCE / (32 * (len(cuts) - 1))
    return fsum(refine(lo, hi, estimate(lo, hi), tolerance, 24)
                for lo, hi in zip(cuts, cuts[1:]))


def PartialEllipse(native, entity):
    try:
        if native.get("kind") != "ellipse" or entity.kind.value != "arc_ellipse" or entity.construction is not native.get("construction"):
            return False
        center, major, minor, start, end = (_point(native[name]) for name in ("center_mm", "major_mm", "minor_mm", "start_mm", "end_mm"))
        length = native["length_mm"]
        if type(length) not in (int, float) or not isfinite(length) or length <= 0 or dist(start, end) <= 1e-7:
            return False
        g = entity.geometry
        cx, cy = g.center.x, g.center.y
        ux, uy = g.major_axis.x, g.major_axis.y
        a, b, t0, t1 = g.major_radius, g.minor_radius, g.start_angle, g.end_angle
        if not all(type(v) in (int, float) and isfinite(v) for v in (cx,cy,ux,uy,a,b,t0,t1)) or a <= 0 or b <= 0:
            return False
        axis = (major[0]-center[0], major[1]-center[1])
        minor_axis = (minor[0]-center[0], minor[1]-center[1])
        if (dist((cx,cy),center) > 1e-7 or abs(hypot(ux,uy)-1) > 1e-7 or
            abs(a-hypot(*axis)) > 1e-7 or abs(b-hypot(*minor_axis)) > 1e-7 or
            abs(ux*axis[1]-uy*axis[0]) > 1e-7 or
            abs(axis[0]*minor_axis[0]+axis[1]*minor_axis[1]) > 1e-7):
            return False
        def at(t):
            return (cx+a*ux*cos(t)-b*uy*sin(t),cy+a*uy*cos(t)+b*ux*sin(t))
        first, last = at(t0), at(t1)
        if not ((dist(first,start)<=1e-7 and dist(last,end)<=1e-7) or
                (dist(first,end)<=1e-7 and dist(last,start)<=1e-7)):
            return False
        sweep = (t1-t0) % (2*pi)
        if sweep <= 1e-12 or sweep >= 2*pi-1e-12:
            return False
        measured = _integral(t0,t0+sweep,a,b)
        full = _integral(0,2*pi,a,b)
        return abs(measured-length) <= TOLERANCE and abs(2*measured-full) > 2*TOLERANCE
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        return False
