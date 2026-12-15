"""Procedurally assembled, editable Ursina mesh for the T-01 test aircraft."""

from ursina import Cylinder, Entity, color


def build_test_aircraft():
    """Build a small generic twin-engine jet from Ursina mesh primitives.

    Local convention: aircraft nose points along +Z, wings extend along X, and
    positive Y points upward. The hierarchy can be replaced by imported CAD
    parts later without changing the flight dynamics code.
    """
    aircraft = Entity(name="UUZZUU T-01")
    Entity(parent=aircraft, name="fuselage", model="sphere", color=color.hex("#DAE4EB"),
           scale=(0.30, 0.28, 2.65), position=(0, 0, -0.05))
    Entity(parent=aircraft, name="radome", model="sphere", color=color.hex("#78C9E0"),
           scale=(0.23, 0.22, 0.48), position=(0, 0.015, 1.20))
    Entity(parent=aircraft, name="wing", model="cube", color=color.hex("#58AAC0"),
           scale=(2.30, 0.075, 0.58), position=(0, -0.035, -0.12))
    Entity(parent=aircraft, name="left_wingtip", model="cube", color=color.hex("#E6AC50"),
           scale=(0.25, 0.08, 0.34), position=(-1.20, -0.03, -0.02))
    Entity(parent=aircraft, name="right_wingtip", model="cube", color=color.hex("#E6AC50"),
           scale=(0.25, 0.08, 0.34), position=(1.20, -0.03, -0.02))
    Entity(parent=aircraft, name="tailplane", model="cube", color=color.hex("#58AAC0"),
           scale=(0.88, 0.055, 0.34), position=(0, 0.015, -1.03))
    Entity(parent=aircraft, name="vertical_stabilizer", model="cube", color=color.hex("#78C9E0"),
           scale=(0.09, 0.56, 0.58), position=(0, 0.31, -1.03))
    engine_cylinder = Cylinder(resolution=16)
    for side, x in (("left", -0.48), ("right", 0.48)):
        Entity(parent=aircraft, name=f"{side}_engine", model=engine_cylinder,
               color=color.hex("#5C6A78"), scale=(0.19, 0.62, 0.19),
               rotation_x=90, position=(x, -0.19, -0.17))
        Entity(parent=aircraft, name=f"{side}_intake", model=engine_cylinder,
               color=color.hex("#28313D"), scale=(0.20, 0.045, 0.20),
               rotation_x=90, position=(x, -0.19, 0.17))
    return aircraft
