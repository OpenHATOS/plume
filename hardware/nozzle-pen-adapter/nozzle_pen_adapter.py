# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["cadquery>=2.5"]
# ///
"""Nozzle pen adapter (collet) for the Prusa MK4 Nextruder.

The adapter replaces the Prusa Nozzle (brass, MK4). It screws into the M6 x 1.0
thread of the heater block. It holds a BIC Round Stic M refill with the ball
point down.

Load path: ball -> refill nose shoulder -> collet bottom face -> thread ->
heater block -> load cell. Thus the pen is a rigid load-cell probe.

Units: mm. Origin: the seat face that touches the bottom of the heater block.
+Z points up, into the heater block. The collet is below Z = 0.

Default refill dimensions come from the GrabCAD model "Bic Round Stic pen"
(Stefano Gaivota, 2017), measured with tools/profile.py:
  ink tube (CARTRIDGE)     OD 3.0
  blue nose (INSERT)       OD 6.3 x 13.0 long, then shoulder ring OD 7.8
  shoulder top to ball tip 19.7
Measure your own refill and change the values with --set if they differ.

Run and export: uv run nozzle_pen_adapter.py
Inspect:        uv run <cadquery-skill>/scripts/inspect_model.py nozzle_pen_adapter.py --png out.png
"""

from pathlib import Path

import cadquery as cq

# --------------------------------------------------------------------------- #
# Parameters (top-level literals, so --set NAME=VALUE can change them).
# --------------------------------------------------------------------------- #
# Refill (BIC Round Stic M). Measure these values on your refill.
ink_tube_d = 3.0  # ink tube outer diameter
nose_d = 6.3  # blue nose diameter, above the shoulder ring
nose_len = 13.0  # blue nose length from its top to the shoulder ring
shoulder_d = 7.8  # shoulder ring diameter (sits under the collet)
shoulder_to_ball = 19.7  # shoulder ring top face to ball tip

# Fits (FDM). Holes print small, so the clearances are positive.
ink_tube_clearance = 0.3  # diametral clearance for the ink tube bore
nose_clearance = 0.1  # diametral clearance for the nose bore (slots grip)
nose_bore_extra = 0.4  # extra bore depth, so the shoulder (not the nose top) takes the load

# Heater block interface (from the E3D drawing of the Prusa Nozzle).
thread_major_d = 6.0  # M6
thread_pitch = 1.0  # x 1.0
thread_len = 8.0  # engaged length. The nozzle thread is about 12 mm long.
thread_relief = 0.8  # plain length at the seat, so the thread can seat fully
modeled_thread = True  # False: plain rod at plain_rod_d, then cut the thread with an M6 die
plain_rod_d = 5.9

# Collet body
roof = 1.5  # material between the nose bore and the seat face
body_hex_af = 10.0  # hex across flats (10 mm wrench)
slot_count = 3
slot_width = 0.8
slot_len = 9.0  # slot length from the bottom face
oring_groove_w = 1.6  # groove for an O-ring or a rubber band that closes the fingers
oring_groove_depth = 0.6
oring_groove_z = 2.5  # groove center, above the bottom face
bottom_chamfer = 0.4

# --------------------------------------------------------------------------- #
# Calculated values and checks
# --------------------------------------------------------------------------- #
thread_depth = 0.6134 * thread_pitch
thread_minor_d = thread_major_d - 2 * thread_depth
tube_bore_d = ink_tube_d + ink_tube_clearance
nose_bore_d = nose_d + nose_clearance
nose_bore_depth = nose_len + nose_bore_extra
body_h = nose_bore_depth + roof
wall_at_thread = (thread_minor_d - tube_bore_d) / 2
wall_at_nose = (body_hex_af - nose_bore_d) / 2
ball_z = -(body_h + shoulder_to_ball)  # ball tip, relative to the heater block bottom

assert tube_bore_d < thread_minor_d - 1.0, "less than 0.5 mm wall in the threaded stem"
assert nose_bore_d < body_hex_af - 2.4, "collet wall thinner than 1.2 mm"
assert shoulder_d > nose_bore_d + 0.6, "the shoulder ring cannot bear on the collet face"
assert slot_len < nose_bore_depth, "the slots cut through the roof"
assert oring_groove_depth < wall_at_nose - 0.6, "the O-ring groove is too deep"
assert oring_groove_z + oring_groove_w / 2 < slot_len, "put the groove on the slotted fingers"
assert thread_relief < thread_len, "the relief is longer than the thread"


# --------------------------------------------------------------------------- #
# Model
# --------------------------------------------------------------------------- #
def make_stem() -> cq.Workplane:
    """Threaded stem from Z = 0 up to Z = thread_len."""
    if not modeled_thread:
        return cq.Workplane("XY").circle(plain_rod_d / 2).extrude(thread_len)
    minor_r = thread_minor_d / 2
    core = cq.Workplane("XY").circle(minor_r + 0.01).extrude(thread_len)
    helix_h = thread_len - thread_relief - thread_pitch
    helix = cq.Wire.makeHelix(pitch=thread_pitch, height=helix_h, radius=minor_r)
    tooth = (
        cq.Workplane("XZ")
        .polyline(
            [
                (minor_r, -0.45 * thread_pitch),
                (thread_major_d / 2, -0.05 * thread_pitch),
                (thread_major_d / 2, 0.05 * thread_pitch),
                (minor_r, 0.45 * thread_pitch),
            ]
        )
        .close()
        .sweep(cq.Workplane().add(helix), isFrenet=True)
        .translate((0, 0, thread_relief + thread_pitch / 2))
    )
    stem = core.union(tooth)
    # Lead-in at the top: a cone that removes the first partial turn.
    lead = (
        cq.Workplane("XY")
        .workplane(offset=thread_len - thread_pitch)
        .circle(thread_major_d)
        .circle(minor_r)
        .extrude(thread_pitch + 0.1)
    )
    return stem.cut(lead)


def make_adapter() -> cq.Workplane:
    # Hex collet body, from Z = -body_h to Z = 0.
    body = (
        cq.Workplane("XY")
        .workplane(offset=-body_h)
        .polygon(6, body_hex_af / 0.8660254)  # polygon() takes the circumscribed diameter
        .extrude(body_h)
    )
    body = body.faces("<Z").edges().chamfer(bottom_chamfer)
    adapter = body.union(make_stem())

    # Ink tube bore, through the full part.
    adapter = adapter.cut(
        cq.Workplane("XY")
        .workplane(offset=-body_h - 1)
        .circle(tube_bore_d / 2)
        .extrude(body_h + thread_len + 2)
    )
    # Nose bore from the bottom, with a 45 degree cone at the top (prints without support).
    cone_h = (nose_bore_d - tube_bore_d) / 2
    nose_bore = (
        cq.Workplane("XY")
        .workplane(offset=-body_h - 0.01)
        .circle(nose_bore_d / 2)
        .extrude(nose_bore_depth + 0.01)
        .faces(">Z")
        .workplane()
        .circle(nose_bore_d / 2)
        .workplane(offset=cone_h)
        .circle(tube_bore_d / 2)
        .loft()
    )
    adapter = adapter.cut(nose_bore)

    # Collet slots from the bottom face.
    for i in range(slot_count):
        slot = (
            cq.Workplane("XY")
            .workplane(offset=-body_h - 0.01)
            .center(body_hex_af / 2, 0)
            .rect(body_hex_af, slot_width)
            .extrude(slot_len + 0.01)
            .rotate((0, 0, 0), (0, 0, 1), i * 360.0 / slot_count + 30.0)
        )
        adapter = adapter.cut(slot)

    # O-ring / rubber band groove around the fingers.
    groove_z0 = -body_h + oring_groove_z - oring_groove_w / 2
    groove = (
        cq.Workplane("XY")
        .workplane(offset=groove_z0)
        .circle(body_hex_af)
        .circle(body_hex_af / 2 - oring_groove_depth)
        .extrude(oring_groove_w)
    )
    return adapter.cut(groove)


result = make_adapter()

if "show_object" in globals():
    show_object(result, name="nozzle_pen_adapter")  # noqa: F821

if __name__ == "__main__":
    out = Path(__file__).with_suffix("")
    solid = result.val()
    assert solid.isValid(), "the generated shape is not valid"
    bb = solid.BoundingBox()
    print(f"bbox {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f} mm, volume {solid.Volume():.1f} mm^3")
    print(f"wall at thread {wall_at_thread:.2f} mm, wall at nose {wall_at_nose:.2f} mm")
    print(f"ball tip at Z = {ball_z:.1f} mm below the heater block bottom")
    cq.exporters.export(result, f"{out}.step")
    # Print orientation: collet face down. Rotate 180 deg about X and put it on Z = 0.
    printable = result.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, thread_len))
    cq.exporters.export(printable, f"{out}.stl", tolerance=0.005, angularTolerance=0.05)
    print(f"wrote {out}.step and {out}.stl (STL is in print orientation)")
