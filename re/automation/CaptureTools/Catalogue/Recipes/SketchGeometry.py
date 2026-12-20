# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import cos, sin, pi, dist, sqrt, asinh

from CaptureTools.Catalogue.Recipes.SketchRegistry import KSketchBuilders


def SketchGeometry(Recipe, Params):
    Entities = []

    def Line(Start, End, Construction=False):
        Entities.append(
            dict(
                kind="line",
                start_mm=[*Start, 0],
                end_mm=[*End, 0],
                construction=Construction,
                length_mm=dist(Start, End),
            )
        )

    def Chain(Points, Closed=False):
        for First, Second in zip(Points, Points[1:] + (Points[:1] if Closed else [])):
            Line(First, Second)

    def Arc(Center, Start, End, Radius, Sweep, Circle=False, Construction=False):
        Entities.append(
            dict(
                kind="circle" if Circle else "arc",
                center_mm=[*Center, 0],
                start_mm=[*Start, 0],
                end_mm=[*End, 0],
                radius_mm=Radius,
                construction=Construction,
                length_mm=Radius * Sweep,
            )
        )

    Area, Regions = None, 0
    Points = []
    if Recipe == "sketch-3d":
        for Start,End in (([0,0,0],[30,0,0]),([30,0,0],[30,20,10])):
            Entities.append(dict(kind="line",start_mm=Start,end_mm=End,construction=False,length_mm=dist(Start,End)))
    elif Recipe == "spline":
        Entities.append(dict(kind="spline",construction=False,fit_points_mm=[[0,0,0],[10,10,0],[20,0,0],[30,10,0]]))
    elif Recipe == "sk-linear-pattern":
        for Index in range(4):
            X=5+Index*Params["spacing_mm"]
            Arc((X,5),(X+2,5),(X+2,5),2,2*pi,True)
        # SOLIDWORKS carries the pattern spacing on a construction line from the seed to the second instance
        Entities.append(dict(kind="line",start_mm=[5,5,0],end_mm=[5+Params["spacing_mm"],5,0],construction=True,length_mm=Params["spacing_mm"]))
        Area,Regions=16*pi,4
    elif Recipe == "sketch-planar":
        Base,Height=Params["base_mm"],Params["height_mm"]
        Chain([(0,0),(Base,0),(0,Height)],True)
        Area,Regions=Base*Height/2,1
    elif Recipe == "sk-segment":
        Chain([(0,0),(10,0),(20,0),(30,0)])
    elif Recipe in ("sk-rectangle-circles-independent", "sk-rectangle-circles-lines"):
        Corners=[(0,0),(30,0),(30,20),(0,20)]
        for X,Y in Corners:
            Arc((X,Y),(X+2,Y),(X+2,Y),2,2*pi,True)
        if Recipe == "sk-rectangle-circles-lines":
            Chain(Corners,True)
            Area,Regions=600+12*pi,9
        else:
            Area,Regions=16*pi,4
    elif Recipe == "sk-circular-pattern":
        for Index in range(6):
            Angle=Index*pi/3; Center=(10*cos(Angle),10*sin(Angle))
            Arc(Center,(Center[0]+2,Center[1]),(Center[0]+2,Center[1]),2,2*pi,True)
        Area,Regions=24*pi,6
    elif Recipe in ("sk-mirror", "sk-dynamic-mirror"):
        Line((0,-10),(0,20),True)
        Line((5,0),(15,10)); Line((-5,0),(-15,10))
    elif Recipe == "sk-path":
        Chain([(0,0),(30,0),(30,20),(0,20)],True)
        Area, Regions = 600, 1
    elif Recipe == "sk-chamfer":
        Chain([(0,0),(30,0),(30,15),(25,20),(0,20)],True)
        Area, Regions = 587.5, 1
    elif Recipe == "sk-fillet":
        Radius=Params["radius_mm"]
        Line((0,0),(30,0)); Line((30,0),(30,20-Radius))
        Arc((30-Radius,20-Radius),(30,20-Radius),(30-Radius,20),Radius,pi/2)
        Entities[-1]["midpoint_mm"]=[30-Radius+Radius/sqrt(2),20-Radius+Radius/sqrt(2),0]
        Line((30-Radius,20),(0,20)); Line((0,20),(0,0))
        Area, Regions = 600-Radius**2*(1-pi/4), 1
    elif Recipe == "sk-trim":
        Line((0,0),(20,20))
        Line((0,20),(10,10))
    elif Recipe == "sk-extend":
        Line((20,0),(20,20))
        Line((0,10),(20,10))
    elif Recipe == "sk-split":
        Line((0,0),(15,0))
        Line((15,0),(30,0))
    elif Recipe == "sk-rotate":
        Line((0,0),(0,20))
    elif Recipe in ("sk-move", "sk-copy", "sk-scale"):
        Bounds = {"sk-move": [(5,5,15,15)], "sk-copy": [(0,0,10,10),(15,0,25,10)], "sk-scale": [(0,0,20,20)]}[Recipe]
        for Left,Bottom,Right,Top in Bounds:
            Chain([(Left,Bottom),(Right,Bottom),(Right,Top),(Left,Top)],True)
        Area, Regions = sum((Right-Left)*(Top-Bottom) for Left,Bottom,Right,Top in Bounds), len(Bounds)
    elif Recipe == "dim-arc-length":
        Angle = Params["arc_length_mm"] / 10
        Arc((0,0),(10,0),(10*cos(Angle),10*sin(Angle)),10,Angle)
        Entities[-1]["midpoint_mm"] = [10*cos(Angle/2),10*sin(Angle/2),0]
    elif Recipe == "dim-ordinate":
        Points = [[0,0,0],[10,0,0],[25,0,0]]
    elif Recipe == "dim-driven":
        Width, Height = Params["width_mm"], Params["height_mm"]
        Chain([(0,0),(Width,0),(Width,Height),(0,Height)],True)
        Area, Regions = Width*Height, 1
    elif Recipe == "dim-linked":
        Length = Params["len_mm"]
        Line((0,0),(Length,0))
        Line((0,10),(Length,10))
    elif Recipe == "dim-tolerance":
        Line((0,0),(30,0))
    elif Recipe == "dim-angular":
        Angle = Params["angle_deg"] * pi / 180
        Line((0,0), (20,0))
        Line((0,0), (20*cos(Angle), 20*sin(Angle)))
    elif Recipe == "dim-radius":
        Radius = Params["radius_mm"]
        Arc((0,0),(Radius,0),(Radius*cos(2*pi/3),Radius*sin(2*pi/3)),Radius,2*pi/3)
        Entities[-1]["midpoint_mm"] = [Radius/2, Radius*sin(pi/3), 0]
        Line((0,0),(-5,10*sin(2*pi/3)), True)
    elif Recipe in ("ellipse", "partial-ellipse") or "fixed_ellipse_angles_deg" in KSketchBuilders.get(Recipe, {}):
        Major = Params.get("major_mm", 20)
        Minor = Params.get("minor_mm", 10)
        Count = 2048
        Step = pi / (2 * Count)
        Speed = lambda T: sqrt((Major*sin(T))**2 + (Minor*cos(T))**2)
        Quarter = Step / 3 * (Speed(0) + Speed(pi/2) + sum(
            (4 if i % 2 else 2) * Speed(i*Step) for i in range(1, Count)))
        Full = Recipe == "ellipse"
        Entity = dict(kind="ellipse", construction=False, center_mm=[0,0,0],
                      major_mm=[Major,0,0], minor_mm=[0,Minor,0], length_mm=Quarter*(4 if Full else 1))
        if not Full:
            Entity.update(start_mm=[Major,0,0], end_mm=[0,Minor,0])
        if "fixed_ellipse_angles_deg" in KSketchBuilders.get(Recipe, {}):
            Start, End = (value*pi/180 for value in KSketchBuilders[Recipe]["fixed_ellipse_angles_deg"])
            Sweep = (End-Start) % (2*pi)
            Step = Sweep / Count
            Entity.update(start_mm=[Major*cos(Start),Minor*sin(Start),0],
                          end_mm=[Major*cos(End),Minor*sin(End),0],
                          length_mm=Step/3*(Speed(Start)+Speed(Start+Sweep)+sum(
                              (4 if i % 2 else 2)*Speed(Start+i*Step) for i in range(1,Count))))
        Entities.append(Entity)
        Area, Regions = (pi*Major*Minor, 1) if Full else (None, 0)
    elif "fixed_focus_mm" in KSketchBuilders.get(Recipe, {}):
        Focus = KSketchBuilders[Recipe]["fixed_focus_mm"]
        if type(Focus) not in (int, float) or not 1 <= Focus <= 100:
            raise ValueError("fixed parabola focus must be in [1, 100] mm")
        Height = 25 / Focus
        T = 5 / Focus
        Entities.append(dict(kind="parabola",construction=False,apex_mm=[0,0,0],focus_mm=[0,Focus,0],
                             start_mm=[-10,Height,0],end_mm=[10,Height,0],
                             length_mm=2*Focus*(T*sqrt(1+T*T)+asinh(T))))
    elif Recipe in ("straight-slot", "centerpoint-straight-slot", "centerpoint-straight-slot-width"):
        Left, Right = (0, 30) if Recipe == "straight-slot" else (-15, 15)
        Radius = Params.get("width_mm", 10) / 2
        Line((Left,-Radius), (Right,-Radius))
        Line((Right,Radius), (Left,Radius))
        Arc((Left,0), (Left,-Radius), (Left,Radius), Radius, pi)
        Entities[-1]["midpoint_mm"] = [Left-Radius,0,0]
        Arc((Right,0), (Right,-Radius), (Right,Radius), Radius, pi)
        Entities[-1]["midpoint_mm"] = [Right+Radius,0,0]
        Line((Left,0), (Right,0), True)
        Area, Regions = (Right-Left)*2*Radius + pi*Radius*Radius, 1
    elif Recipe in ("three-point-arc-slot", "centerpoint-arc-slot"):
        Radius, HalfWidth = 20, 3
        if Recipe == "three-point-arc-slot":
            Start, End, Sweep = (-1,0), (1,0), pi
            Mid = (0,1)
            CapMid = ((-20,-3), (20,-3))
        else:
            Start, End, Sweep = (1,0), (0,1), pi/2
            Mid = (2**-0.5, 2**-0.5)
            CapMid = ((20,-3), (-3,20))
        Scale = lambda Point, R: (Point[0]*R,Point[1]*R)
        for R in (Radius-HalfWidth,Radius+HalfWidth):
            Arc((0,0),Scale(Start,R),Scale(End,R),R,Sweep)
            Entities[-1]["midpoint_mm"] = [*Scale(Mid,R),0]
        for Point, Outer in zip((Start,End), CapMid):
            Center = Scale(Point, Radius)
            Arc(Center,Scale(Point,Radius-HalfWidth),Scale(Point,Radius+HalfWidth),HalfWidth,pi)
            Entities[-1]["midpoint_mm"] = [*Outer,0]
        Arc((0,0),Scale(Start,Radius),Scale(End,Radius),Radius,Sweep,Construction=True)
        Entities[-1]["midpoint_mm"] = [*Scale(Mid,Radius),0]
        Area, Regions = Radius*Sweep*2*HalfWidth + pi*HalfWidth**2, 1
    elif Recipe == "center-rectangle":
        Width, Height = Params["width_mm"], Params["height_mm"]
        PointsValue = [(-Width/2, -Height/2), (Width/2, -Height/2),
                       (Width/2, Height/2), (-Width/2, Height/2)]
        Chain(PointsValue, True)
        Line(PointsValue[0], PointsValue[2], True)
        Line(PointsValue[1], PointsValue[3], True)
        Area, Regions = Width * Height, 1
    elif Recipe == "polygon":
        Radius = Params["diameter_mm"] / 2
        PointsValue = [(Radius*cos(2*pi*i/6), Radius*sin(2*pi*i/6)) for i in range(6)]
        Chain(PointsValue, True)
        Arc((0,0), (Radius,0), (Radius,0), Radius, 2*pi, True, True)
        Area, Regions = 3 * (3**0.5) * Radius * Radius / 2, 1
    elif Recipe == "line":
        Length = Params["length_mm"]
        Line((0, 0), (0.6 * Length, 0.8 * Length))
        Line((0, 0), (10, 0), True)
    elif Recipe == "midpoint-line":
        Length = Params["length_mm"]
        Line((-Length / 2, 0), (Length / 2, 0))
    elif Recipe == "sketch-point":
        Points = [[Params["x_mm"], Params["y_mm"], 0]]
    elif Recipe == "centerline":
        Line((0, -10), (0, 10), True)
    elif Recipe == "sketch-open":
        Chain([(0, 0), (20, 0), (20, 10), (30, 10)])
    elif Recipe == "sketch-closed":
        Chain([(0, 0), (30, 0), (30, 10), (10, 10), (10, 20), (0, 20)], True)
        Area, Regions = 400, 1
    elif Recipe == "sketch-multi":
        for Left in (0, 20):
            Chain([(Left, 0), (Left + 10, 0), (Left + 10, 10), (Left, 10)], True)
        Area, Regions = 200, 2
    elif Recipe == "sketch-construction":
        Chain([(0, 0), (20, 0), (20, 10), (0, 10)], True)
        Line((0, 0), (20, 10), True)
        Area, Regions = 200, 1
    elif Recipe == "three-point-corner-rectangle":
        Chain([(0, 0), (24, 18), (18, 26), (-6, 8)], True)
        Area, Regions = 300, 1
    elif Recipe == "three-point-center-rectangle":
        Along, Across = (15 * cos(pi / 6), 15 * sin(pi / 6)), (
            -5 * sin(pi / 6),
            5 * cos(pi / 6),
        )
        Chain(
            [
                (A * Along[0] + B * Across[0], A * Along[1] + B * Across[1])
                for A, B in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ],
            True,
        )
        Area, Regions = 300, 1
    elif Recipe in ("parallelogram", "parallelogram-width"):
        Width = Params["width_mm"] if Recipe == "parallelogram-width" else 30
        Chain([(0, 0), (Width, 0), (Width + 10, 20), (10, 20)], True)
        Area, Regions = 20 * Width, 1
    elif Recipe in ("perimeter-circle", "perimeter-circle-radius"):
        Radius = Params["radius_mm"] if Recipe == "perimeter-circle-radius" else 10
        Arc((0, 0), (Radius, 0), (Radius, 0), Radius, 2 * pi, True)
        Area, Regions = Radius * Radius * pi, 1
    elif Recipe == "centerpoint-arc":
        Radius = Params["radius_mm"]
        Arc((0, 0), (Radius, 0), (0, Radius), Radius, pi / 2)
    elif Recipe == "three-point-arc":
        Arc((0, 0), (-10, 0), (10, 0), 10, pi)
    elif Recipe == "tangent-arc":
        Line((0, 0), (20, 0))
        Arc((20, 10), (20, 0), (30, 10), 10, pi / 2)
    else:
        raise ValueError("unbound sketch geometry recipe")
    return dict(
        entities=Entities, points_mm=Points, area_mm2=Area, region_count=Regions
    )
