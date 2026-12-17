# cv-dimmer

A 4-channel CV-controlled light dimmer for an installation. A Raspberry Pi Pico reads one control voltage (for example an LFO from a Music Thing Workshop System) and dims four channels of 12V lights through optocoupler-isolated MOSFET boards (JZK F5305S).

- Channels 1–3: 12V G4 halogen capsules (2–3 in parallel per channel)
- Channel 4: 12V warm-white COB LED strip
- Each channel has its own light type, offset and slew in `main.py`

## Files

- `main.py`: MicroPython firmware. Save it to the Pico as `main.py` so it runs on boot.
- `docs/breadboard.html`: breadboard layout for the CV input circuit, hole by hole. Open it in a browser.

## Pins

| Function | Pico pin |
|---|---|
| CV in (ADC0) | GP26, pin 31 |
| AGND | pin 33 |
| 3V3 out (clamp rail) | pin 36 |
| CH1 PWM | GP2, pin 4 |
| CH2 PWM | GP4, pin 6 |
| CH3 PWM | GP6, pin 9 |
| CH4 PWM | GP8, pin 11 |
| GND to board trigger GND | pin 3 (or any GND) |

## CV input circuit

```
Jack tip ── 10k ── 10k ──┬── 1k ──┬── GP26
                         │        ├── D1 1N5819 ── 3V3   (stripe towards 3V3)
                        10k       ├── D2 1N5819 ── AGND  (stripe towards GP26 node)
                         │        └── C1 100nF ── AGND
                        AGND
Jack sleeve ── AGND
```

- Divider ratio (20k + 10k) / 10k = 3.0, so `DIVIDER = 3.0`. Usable input 0–9.9V; protected to about ±24V.
- Two 10k in series stand in for a 20k.

## Power and outputs

- Bench supply +12V → 10A time-delay fuse → +12V Wago → each board's DC+.
- Bench supply − → GND Wago → each board's DC−.
- Board OUT+/OUT− → lamps. OUT+ is always live; OUT− is switched.
- Pico PWM pin → board PWM terminal; Pico GND → board trigger GND.
- PWM runs at about 1 kHz because the boards' optocouplers are slow.

## First run

1. In Thonny, install MicroPython on the Pico if needed (hold BOOTSEL while plugging in).
2. Open `main.py`, set `CALIBRATE = True`, save to the Pico as `main.py`, run.
3. With nothing plugged in the Shell should read about 0V. Patch the LFO and note the min and max.
4. Set `CV_MIN_V` and `CV_MAX_V` to match, set `CALIBRATE = False`, save again.
5. Connect one board and one G4 bulb, with the bench supply limited to about 1.5A, and test.

## Safety

- Never let a halogen capsule touch wood; leave air gaps and run a one-hour heat test.
- Use ceramic holders for halogens, not plastic.
- Keep the bench supply's current limit just above the load while testing.
