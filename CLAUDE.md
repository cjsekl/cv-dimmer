# cv-dimmer

Context for Claude Code working in this repo.

## What this is

A 4-channel CV-controlled light dimmer for a sound and light installation. One control voltage (first version: a slow LFO from the Music Thing Workshop System, Slopes) drives both a filter/FX on the audio side and the brightness of the lights. The input is source-agnostic: any CV on a 3.5mm mono jack.

- Controller: Raspberry Pi Pico H (RP2040), MicroPython, edited and uploaded with Thonny.
- Outputs: 4× IRLZ44N logic-level MOSFETs as low-side switches (one per channel), with heatsinks. The JZK F5305S optocoupler boards were tried first and rejected: they take 10–30ms to switch off, so they could not dim at any usable PWM frequency.
- Lights:
  - CH1–CH3: 12V 10W G4 halogen capsules (Levidon 2700K), 2–3 in parallel per channel.
  - CH4: BERIXDEEP 12V COB LED strip, 2700K, 9W/m, about 2m used.
- Power: bench supply with croc clips → 10A time-delay 5×20mm fuse on +12V → Wago 221-415 rails (+12V, GND) → boards.

## Files

- `main.py`: the firmware. Saved to the Pico as `main.py` so it runs on boot.
- `README.md`: pin map, circuit, wiring and first-run steps (user-facing).
- `docs/breadboard.html`: breadboard layout for the CV input on a 30-row half-size breadboard.
- `docs/solder-boards.html`: hole-by-hole layouts for the ElectroCookie Large boards (board 1 logic, board 2 power with 4 channels), system wiring, board-to-board links, build order and meter checks. Generated SVG; edit the HTML directly.

## Firmware design (main.py)

- Reads CV on GP26 (ADC0), averages `SAMPLES` reads, converts with `ADC_REF_V = 3.3` and `DIVIDER = 3.0`.
- `CV_MIN_V` / `CV_MAX_V` map the CV range to 0..1. `DEADBAND` treats tiny values as off.
- `CALIBRATE = True` prints volts and min/max seen every 250ms instead of driving lights.
- `LIGHT_TYPES` presets: `halogen`, `incandescent` (gamma 1.6, floor 0.05 preheat), `led_strip` (gamma 2.6), `led_bulb` (gamma 2.2), `off`.
- `CHANNELS`: GP2, GP4, GP6 (halogen) and GP8 (led_strip), each on a separate PWM slice. Per-channel `offset` and `slew` override the type defaults; per-channel slew differences make the lights drift apart rather than move in lockstep.
- PWM is about **1 kHz on every channel**. With the IRLZ44N this dims smoothly and no audible whine was heard on the first test. If whine appears later, the MOSFETs can run much faster (e.g. 20 kHz) with 100Ω gate resistors instead of 1k.
- Output per loop: `level += (target - level) * slew`, duty = `level ** gamma * 65535`.
- Keep it MicroPython-safe: no walrus operator, no f-strings with complex expressions, no external libraries.

## Pins

| Function | Pico |
|---|---|
| CV in | GP26, pin 31 |
| AGND | pin 33 |
| 3V3 out (clamp rail) | pin 36 |
| CH1–CH4 PWM | GP2 (pin 4), GP4 (pin 6), GP6 (pin 9), GP8 (pin 11) |
| GND to MOSFET sources (single ground join) | pin 3 |

GP0/GP1, GP27 and GP28 are kept free for v2.

## CV input circuit (as built)

Jack tip → 10k → 10k (series, = 20k, R1) → node → 1k (R3) → GP26.
Node → 10k (R2) → AGND. At GP26: D1 1N5819 to 3V3 (stripe at 3V3), D2 1N5819 to AGND (stripe at GP26), C1 100nF to AGND. Jack sleeve → AGND.

- Usable range 0–9.9V, protected to about ±24V, about 30k load on the source.
- For a 0–5V source: R1 = 5.1k and `DIVIDER = 1.51`.
- The 10k resistors are 5% and the 1N5819s leak a little, so calibrate with `CALIBRATE = True` rather than trusting nominal values.
- Built and checked on the breadboard: resistance test passed (tip→node 20k, node→GND 10k, node→GP26 node 1k) and both diodes read about 175mV forward, high reverse.
- Jack is a Thonkiconn (WQP518MA / PJ398SM). On the user's jacks, the bent third leg is the sleeve; of the other two, one is tip and one is the normalling switch.

## Output stage (per channel, as tested)

- IRLZ44N low-side switch. Leg order with the printed side facing you, legs down: Gate, Drain, Source. The tab is the drain.
- Pico PWM pin → 1k → gate; 10k gate → source (holds the lamp off during boot/reset).
- Lamp + → +12V; lamp − → drain (or the tab); source → supply −.
- Not isolated: Pico GND joins supply − at the source legs, at one point only. The jack sleeve and Workshop System ground are therefore on the same ground. Lamp return current must only flow through the supply − connection; patch the Workshop System in after 12V is on and unpatch before changing lamp wiring.
- At a 3.3V gate the IRLZ44N is not fully enhanced; with 2–3 halogens per channel expect it to run warm, so fit the heatsinks and keep tabs (drains) from touching each other.
- Tested 17 Dec 2026 on the breadboard (CH1, one G4): smooth fade with the LFO from the Workshop System (Slopes), no whine, no damage concerns found.

## Current budget and safety

- 9× 10W halogens is about 7.5A, plus about 1.5A for 2m of strip, about 9A total: close to the 10A fuse. Two halogens per channel (about 6.5A total) is the safer option.
- Per channel limit is about 5A (60W) on an F5305S without a heatsink.
- Fuse is time-delay because cold halogen filaments draw a surge at switch-on.
- Halogens get very hot: never touching wood, ceramic holders only (the plastic Ieron G4 sockets are for bench tests), air gaps, one-hour heat test before leaving it running.
- While breadboarding, the bench supply current limit (about 1.5A for one bulb) stands in for the fuse. Lamp current never goes through the breadboard.

## Status (Dec 2026)

- BoM is a Sheets artifact: https://claude.ai/artifact/8KkT6KhZacTmfLRK7zS2sK
- CV input built and calibrated on the breadboard; CH1 with an IRLZ44N tested and working with Slopes.
- Ordered: ElectroCookie Large solderable breadboards (3-pack) and 22AWG solid hookup wire.
- Solder-board layout drawn in `docs/solder-boards.html`: board 2 channels repeat every 12 rows (CH n = 1, 13, 25, 37): PWM in a n, 1k b n–b n+4, IRLZ44N G/D/S at e n+4/n+5/n+6 (printed side toward column a, heatsink over the centre gap), 10k c n+4–c n+6, lamp − at d n+5, source jumper d n+6 → left − rail. Bare bus wire under the left − rail rows 1–45, supply − in at row 22, Pico GND in at row 3. Board 1 keeps the breadboard input holes; Pico on 2×20 female headers (not yet bought); outputs a3 GND, a4/a6/a9/a11 PWM.
- Next: move to the solderable boards. Plan: board 1 = Pico + CV input (room for v2 inputs + ADS1115); board 2 = 4 MOSFET channels (room for a 12V→5V converter); board 3 spare. Lamp current on wires soldered to the MOSFET legs, source legs joined by a thick bus, never along board traces.
- Still to buy: 1.5mm² wire for the main 9A feed, 9 ceramic G4 holders for the housings (the Ieron sockets are plastic, bench only).

## Ideas and v2 (not started)

- 4 independent CV inputs: GP26/27/28 plus an ADS1115 on I2C (GP0 SDA, GP1 SCL, powered from 3V3, ADDR to GND) for the 4th. Jacks 2–4 normalled to jack 1 via the Thonkiconn switch legs.
- A built-in test mode (internal slow sine, no CV) for checking the 12V side.
- Power the Pico from 12V: buck converter or 7805 to 5V, into VSYS (pin 39) through a 1N5819, plus 10–100µF. Loses the optocoupler isolation unless an isolated DC-DC (B1205S) is used.
- Case with GX16 2-pin aviation connectors per channel (pin 1 = +12V, pin 2 = switched −).
- Visual ideas: lamps reflecting off a hammered brass singing bowl (driven by an exciter, possibly with water), 12V festoon bulbs under glass cloches.
