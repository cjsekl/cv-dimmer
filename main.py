from machine import ADC, Pin, PWM
import time

# --- Input calibration -------------------------------------------------
# Volts at the CV jack that should mean "fully off" and "fully on".
# Set CALIBRATE = True and read the printed volts in Thonny while the LFO cycles.
CV_PIN = 26                  # ADC0, from the input scaling circuit
CV_MIN_V = 0.0
CV_MAX_V = 10.0
DIVIDER = 3.0                # input divider ratio: (R1 + R2) / R2. 20k/10k = 3.0, 5.1k/10k = 1.51
ADC_REF_V = 3.3
CALIBRATE = False            # True: print the measured CV volts and the min/max seen

# --- Light types -------------------------------------------------------
# Each type sets sensible defaults for that kind of light. A channel can
# override any of these values by adding the same key to its own entry.
#   gamma  perceptual curve. Filaments need less (they're already non-linear),
#          LEDs need more or they look bright at the bottom of the range
#   floor  minimum level while the CV is above the deadband. Keeps filaments
#          warm, which softens switch-on and cuts inrush current
#   freq   PWM frequency in Hz. The JZK F5305S boards switch through a slow
#          optocoupler, so stay around 1 kHz. Try 500-2000 if the low end flickers.
#          (With fast MOSFET modules, LEDs can go to 10-20 kHz to avoid camera flicker.)
#   slew   1.0 = follow the CV exactly, smaller = more lag
LIGHT_TYPES = {
    "halogen":      {"gamma": 1.6, "floor": 0.05, "freq": 1000,  "slew": 0.15},
    "incandescent": {"gamma": 1.6, "floor": 0.05, "freq": 1000,  "slew": 0.15},
    "led_strip":    {"gamma": 2.6, "floor": 0.0,  "freq": 1000,  "slew": 0.10},
    "led_bulb":     {"gamma": 2.2, "floor": 0.0,  "freq": 1000,  "slew": 0.10},
    "off":          {"gamma": 1.0, "floor": 0.0,  "freq": 1000,  "slew": 1.0},
}

# --- Channels ----------------------------------------------------------
# One entry per MOSFET module. Set "type" to any key in LIGHT_TYPES.
# "offset" (-1..1) pushes a channel brighter or darker than the CV.
# Example overrides: {"type": "halogen", "slew": 0.05} for a slower halogen.
CHANNELS = [
    {"pin": 2, "type": "halogen",   "offset": 0.0, "slew": 0.20},
    {"pin": 4, "type": "halogen",   "offset": 0.0, "slew": 0.10},
    {"pin": 6, "type": "halogen",   "offset": 0.0, "slew": 0.05},
    {"pin": 8, "type": "led_strip", "offset": 0.0},
]
# GP2, GP4, GP6 and GP8 are on separate PWM slices, so each channel can run
# at its own frequency.

DEADBAND = 0.02              # CV levels below this switch every channel fully off
SAMPLES = 16                 # ADC readings averaged per loop
LOOP_MS = 5


def build_channel(entry):
    if entry["type"] not in LIGHT_TYPES:
        raise ValueError("Unknown light type: %s" % entry["type"])
    settings = dict(LIGHT_TYPES[entry["type"]])
    settings["offset"] = 0.0
    settings.update(entry)
    pwm = PWM(Pin(settings["pin"]))
    pwm.freq(settings["freq"])
    pwm.duty_u16(0)
    settings["pwm"] = pwm
    settings["level"] = 0.0
    return settings


adc = ADC(Pin(CV_PIN))
channels = [build_channel(c) for c in CHANNELS]

seen_min = 1e9
seen_max = -1e9
last_print = time.ticks_ms()


def read_cv_volts():
    total = 0
    for _ in range(SAMPLES):
        total += adc.read_u16()
    return total / SAMPLES / 65535 * ADC_REF_V * DIVIDER


def normalise(volts):
    span = CV_MAX_V - CV_MIN_V
    if span <= 0:
        return 0.0
    return max(0.0, min(1.0, (volts - CV_MIN_V) / span))


while True:
    volts = read_cv_volts()
    cv = normalise(volts)

    if CALIBRATE:
        seen_min = min(seen_min, volts)
        seen_max = max(seen_max, volts)
        if time.ticks_diff(time.ticks_ms(), last_print) > 250:
            print("CV %.2f V   min %.2f   max %.2f" % (volts, seen_min, seen_max))
            last_print = time.ticks_ms()

    for ch in channels:
        if ch["type"] == "off" or cv < DEADBAND:
            target = 0.0
        else:
            target = max(ch["floor"], min(1.0, cv + ch["offset"]))
        ch["level"] += (target - ch["level"]) * ch["slew"]
        ch["pwm"].duty_u16(int((ch["level"] ** ch["gamma"]) * 65535))
    time.sleep_ms(LOOP_MS)
