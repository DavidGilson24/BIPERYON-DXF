import math
from dataclasses import dataclass, asdict


@dataclass
class PintleParams:
    D_shaft: float = 10.0
    D_tip: float = 18.0
    H_tip_cyl: float = 3.0
    H_slot: float = 2.0
    W_annulus: float = 2.0
    T_post: float = 2.0
    L_post: float = 40.0
    W_fuel: float = 1.50
    T_wall: float = 3.0
    L_wall: float = 60.0

    @property
    def R_tip(self) -> float:
        return self.D_tip / 2

    @property
    def L_shaft(self) -> float:
        return self.L_post + self.H_slot + self.H_tip_cyl

    @property
    def R_shaft(self) -> float:
        return self.D_shaft / 2

    @property
    def R_post_in(self) -> float:
        return self.R_shaft + self.W_annulus

    @property
    def R_post_out(self) -> float:
        return self.R_post_in + self.T_post

    @property
    def R_wall_in(self) -> float:
        return self.R_post_out + self.W_fuel

    @property
    def R_wall_out(self) -> float:
        return self.R_wall_in + self.T_wall


@dataclass
class Line:
    start: tuple
    end: tuple
    layer: str


@dataclass
class Arc:
    center: tuple
    radius: float
    start_angle_deg: float
    end_angle_deg: float
    layer: str


def validate(Pint: PintleParams) -> list:
    errors = []
    for name, value in asdict(Pint).items():
        if value <= 0:
            errors.append(f"{name} must be > 0 (got {value})")
    if errors:
        return errors

    if Pint.R_tip <= Pint.R_shaft:
        errors.append("tip must be wider than shaft")
    if Pint.R_tip >= Pint.R_wall_in:
        errors.append(f"tip hits the housing wall "
                      f"(R_tip {Pint.R_tip:.2f} >= R_wall_in {Pint.R_wall_in:.2f} mm)")
    return errors


def _rect(x0, x1, y0, y1, layer):
    return [
        Line((x0, y0), (x1, y0), layer),
        Line((x1, y0), (x1, y1), layer),
        Line((x1, y1), (x0, y1), layer),
        Line((x0, y1), (x0, y0), layer),
    ]


def build_half_profile(Pint: PintleParams) -> list:
    r_shaft    = Pint.R_shaft
    r_post_in  = Pint.R_post_in
    r_post_out = Pint.R_post_out
    r_wall_in  = Pint.R_wall_in
    r_wall_out = Pint.R_wall_out
    r_tip      = Pint.R_tip

    y_top         = 0.0
    y_post_bot    = -Pint.L_post
    y_tip_top     = y_post_bot - Pint.H_slot
    y_tip_cyl_bot = y_tip_top - Pint.H_tip_cyl
    y_tip_bot     = y_tip_cyl_bot - r_tip
    y_wall_bot    = -Pint.L_wall

    shapes = []

    L = "PINTLE"
    shapes += [
        Line((0, y_top), (r_shaft, y_top), L),                     # top edge
        Line((r_shaft, y_top), (r_shaft, y_tip_top), L),           # shaft side
        Line((r_shaft, y_tip_top), (r_tip, y_tip_top), L),         # tip shoulder
        Line((r_tip, y_tip_top), (r_tip, y_tip_cyl_bot), L),       # cylindrical land
        Arc((0, y_tip_cyl_bot), r_tip, 270.0, 360.0, L),           # nose
        Line((0, y_tip_bot), (0, y_top), L),                       # closes on axis
    ]

    shapes += _rect(r_post_in, r_post_out, y_top, y_post_bot, "POST")
    shapes += _rect(r_wall_in, r_wall_out, y_top, y_wall_bot, "WALL")

    return shapes


def _is_axis_line(s) -> bool:
    return isinstance(s, Line) and s.start[0] == 0 and s.end[0] == 0


def mirror(shapes: list) -> list:
    out = []
    for s in shapes:
        if isinstance(s, Line):
            if _is_axis_line(s):
                continue
            (x0, y0), (x1, y1) = s.start, s.end
            out.append(Line((-x0, y0), (-x1, y1), s.layer))
        else:
            out.append(Arc((-s.center[0], s.center[1]), s.radius,
                           180.0 - s.end_angle_deg, 180.0 - s.start_angle_deg,
                           s.layer))
    return out


def build_profile(Pint: PintleParams, half_profile: bool = True) -> list:
    half = build_half_profile(Pint)
    if half_profile:
        return half
    return [s for s in half if not _is_axis_line(s)] + mirror(half)


def axis_line(Pint: PintleParams) -> Line:
    return Line((0, 5.0), (0, -(Pint.L_shaft + Pint.R_tip) - 5.0), "AXIS")


def arc_points(arc: Arc, n: int = 40):
    a0 = math.radians(arc.start_angle_deg)
    a1 = math.radians(arc.end_angle_deg)
    if a1 < a0:
        a1 += 2 * math.pi
    xs, ys = [], []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        xs.append(arc.center[0] + arc.radius * math.cos(a))
        ys.append(arc.center[1] + arc.radius * math.sin(a))
    return xs, ys


if __name__ == "__main__":
    Pint = PintleParams()
    print("errors:", validate(Pint))
    print(f"L_shaft = {Pint.L_shaft}, R_tip = {Pint.R_tip}, R_wall_in = {Pint.R_wall_in}")
    for s in build_half_profile(Pint):
        print(s)
    