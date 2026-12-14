# Rib bulb lamp — test print v1

Mood glow lamp for the LED Lamp Kit-001 puck (Ø59.4 × 8 mm, USB). Source: `../2026-12-14-lamp-concepts.blend`, scene "Rib bulb v1".

![render](rib-bulb-v1.png)

## Parts (print in this order)

| File | Print | Notes |
|---|---|---|
| `rib-bulb-puck-fit-test.stl` | Any PLA, 0.2 mm, ~23 min | Top 10 mm of the base. Check the puck press-fits and the cable sits in the slot before printing the full base. |
| `rib-bulb-base.stl` | Dark PLA, 0.2 mm, 3 walls, 15% infill, no supports | Ø78 × 28 mm. Puck pocket Ø59.9 × 8.4 mm, 5 mm cable slot, 6 mm locating lip (Ø73.2). |
| `rib-bulb-diffuser.stl` | White PLA, 0.2 mm, flat | Ø72 × 0.8 mm disc. Rests on top of the lip, hides the puck when looking down into the shade. |
| `rib-bulb-shade-vase-mode.stl` | White/translucent PLA, **spiral vase mode**, 0.2 mm layers, 0.6 mm line width, **0 bottom layers** | Ø121 × 140 mm, 32 ribs. Max overhang 28° outward / 37° inward. Bottom opening Ø75 slips over the lip. |

## Assembly

1. Press the puck into the base pocket, lens up, cable through the slot.
2. Drop the diffuser disc onto the lip.
3. Set the shade over the lip.

## What to check on the test print

- Puck fit: too tight → scale pocket up (0.25 mm radial clearance now).
- Shade fit over lip: relies on 0.6 mm vase wall (shade inner Ø73.8 vs lip Ø73.2). A thinner line width makes it looser, which is fine.
- Glow: even, or a bright ring near the bottom? If hot spot, raise the lip (more gap between puck and diffuser).
- Light leaking through the cable slot under the shade.

## Sliced for Bambu Lab A1 (0.4 nozzle, Bambu PLA Basic 220 °C — check plate type in Bambu Studio)

`sliced/<part>/<part>.gcode.3mf` — open in Bambu Studio and send.

| Part | Time | Filament |
|---|---|---|
| fit-test | 23 min | 18 g |
| base | 42 min | 36 g |
| diffuser | 6 min | 4 g |
| shade (vase mode) | 1 h 17 min | 33 g |
