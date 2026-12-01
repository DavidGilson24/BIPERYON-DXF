import ezdxf
from ezdxf import units

from geometry import (PintleParams, Line, Arc, build_profile, axis_line,
                      validate)

LAYER_COLORS = {"PINTLE": 1, "POST": 5, "WALL": 3, "AXIS": 8}  # ACI colours


def generate_pintle_dxf(p: PintleParams, half_profile: bool = True,
                        filename: str = "pintle_injector.dxf") -> str:
    errors = validate(p)
    if errors:
        raise ValueError("; ".join(errors))

    doc = ezdxf.new("R2010", setup=True)
    doc.units = units.MM                      # millimetres
    msp = doc.modelspace()

    for name, color in LAYER_COLORS.items():
        doc.layers.add(name, color=color)
    doc.layers.get("AXIS").dxf.linetype = "CENTER"

    shapes = build_profile(p, half_profile) + [axis_line(p)]
    for s in shapes:
        if isinstance(s, Line):
            msp.add_line(s.start, s.end, dxfattribs={"layer": s.layer})
        elif isinstance(s, Arc):
            msp.add_arc(center=s.center, radius=s.radius,
                        start_angle=s.start_angle_deg, end_angle=s.end_angle_deg,
                        dxfattribs={"layer": s.layer})

    doc.saveas(filename)
    return filename


if __name__ == "__main__":
    path = generate_pintle_dxf(PintleParams())
    print("Wrote", path)