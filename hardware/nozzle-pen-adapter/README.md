# Nozzle pen adapter (rev A, untested)

A printed collet that replaces the Prusa MK4 brass nozzle. It holds a BIC Round Stic M
refill with the ball point down. The pen writes at the nozzle position, and the load
cell senses the pen as a rigid probe. Design notes: wiki page
[Nozzle Pen Adapter](https://github.com/OpenHATOS/plume/wiki/Nozzle-Pen-Adapter).

| File | Contents |
|---|---|
| `nozzle_pen_adapter.py` | Parametric CadQuery model (source of truth) |
| `nozzle_pen_adapter.step` | Model in installed orientation (Z+ into the heater block) |
| `nozzle_pen_adapter.stl` | Model in print orientation (collet face on the bed) |

Rebuild: `uv run nozzle_pen_adapter.py`. Change a dimension with the cadquery skill's
`inspect_model.py nozzle_pen_adapter.py --set nose_d=6.25`.

## Geometry (defaults)

- M6 x 1.0 thread, 8 mm long, with 0.8 mm relief at the seat. It screws into the heater block.
- 10 mm hex collet, 14.9 mm high. Nose bore 6.4 mm x 13.4 mm deep, with 3 slots and an
  O-ring or rubber-band groove.
- Ink tube bore 3.3 mm through the full part.
- The refill shoulder ring (7.8 mm) bears on the collet face. The ball tip is 34.6 mm
  below the heater block bottom.

Refill defaults come from the GrabCAD model
[Bic Round Stic pen](https://grabcad.com/library/bic-round-stic-pen-1) (Stefano Gaivota,
2017). A fit check with those STEP parts shows no interference. The model is not a
precision measurement. **Measure your refill.**

## Print

- PETG or PC, 0.1 mm layers, 100 % infill (the part is small), collet face on the bed, no
  supports. The nose bore has a 45° top cone, so it prints without support.
- If the M6 thread is rough, set `modeled_thread=False`. Then print a 5.9 mm plain stem and
  cut the thread with an M6 x 1.0 die.

## Install (proposed, untested)

1. Remove the Prusa Nozzle. Follow the Prusa MK4 nozzle-change guide.
2. Cut the refill ink tube flush with the top of the adapter (about 38 mm above the
   shoulder ring). The cut tube cannot reach the drive gears or bind in the heatsink bore.
3. Push the refill into the collet from below until the shoulder ring touches the collet face.
   Put an O-ring or a rubber band in the groove.
4. Screw the adapter in by hand until the hex touches the heater block. Do not use force.

**WARNING:** Do not heat the hotend with the adapter installed. The adapter and the refill
melt. Do not preheat from the LCD or PrusaLink, and do not send `M104` or `M109`.

## Open items

- The heater block may need support when the nozzle is out. Check before you plot.
- Confirm the clearance between the 10 mm hex and the fan shroud and heater-block sock.
- Measure the refill: nose diameter and length, shoulder diameter, ink tube diameter.
