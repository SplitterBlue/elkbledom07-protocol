# ELK-BLEDOM07 Protocol Notes

Protocol recon for ELK-BLEDOM07 style lamps, verified against physical hardware.

- Service: `0000fff0-0000-1000-8000-00805f9b34fb`
- Write:   `0000fff3-0000-1000-8000-00805f9b34fb` (write without response)
- Notify:  `0000fff4-0000-1000-8000-00805f9b34fb`

No AES, no pairing. Frames are fixed 9-byte payloads (`7e … ef`) with no checksum.

## Two devices, two brightness protocols

This family advertises under several names. Two units were tested here, called **ELK**
(`ELK-BLEDOM07`) and **MELK** below. They accept identical power and colour frames. Their
brightness frames are separate protocols: each device ignores the other's form.

Drive both with one brightness implementation and it will silently do nothing on one of
them.

## Colour

```
7e 00 05 03 RR GG BB 00 ef
```

Channel order is R, G, B. Verified on hardware on both units:

```
RED:   7e 00 05 03 ff 00 00 00 ef
GREEN: 7e 00 05 03 00 ff 00 00 ef
BLUE:  7e 00 05 03 00 00 ff 00 ef
```

## Power

```
ON:  7e 00 04 01 00 00 00 00 ef
OFF: 7e 00 04 00 00 00 ff 00 ef
```

Offset 6 of the off frame is fixed padding for that command. An alternate power-on frame
`7e 04 04 f0 00 01 ff 00 ef` is recorded from earlier recon and is untested.

## Brightness

### ELK: `7e 00 01 LL 00 00 00 00 ef`

`LL` is 0–100, linear. Values above 100 clamp to full. Verified by A/B comparison on
hardware:

```
7e 00 01 05 00 00 00 00 ef    very dim
7e 00 01 32 00 00 00 00 ef    ~half
7e 00 01 64 00 00 00 00 ef    full
7e 00 01 ff 00 00 00 00 ef    full (clamped)
```

### MELK: `7e 04 01 LL ff 00 ff 00 ef`

Variant byte `04`, and trailing bytes `ff 00 ff`. Both are required. `LL` is 0–100 and
clamps above 100.

```
7e 04 01 32 ff 00 ff 00 ef    ~half
7e 04 01 64 ff 00 ff 00 ef    full
7e 04 01 ff ff 00 ff 00 ef    full (clamped)
```

Two other forms were tested on MELK and are inert — the bulb ignores them with no error:

- `7e 00 01 LL 00 00 00 00 ef`, the ELK form.
- `7e 04 01 LL ff ff ff 00 ef`, the form built by the vendor Android app's
  `changeBrightness()`.

Bytes 4–6 of the MELK frame are fixed control bytes. Brightness leaves the colour
unchanged.

## Init frames

```
7e 07 83
7e 04 04
```

These two 3-byte fragments are a MELK login sequence. They carry no `ef` terminator, and
each is the truncated prefix of a longer command in other variants of the family.

**ELK works without them.** Verified: colour and brightness commands both succeed on a
fresh connection with neither fragment sent. Gate them behind a positively identified MELK
model.

## Colour temperature — `05 02`

The family documents a CCT form `7e 00 05 02 <warm> <cold> 00 00 ef`, with warm and cold
summing to 100. On the ELK unit tested it drives colour channels:

| Frame | Result |
|-------|--------|
| `7e 00 05 02 64 00 00 00 ef` (warm 100) | green |
| `7e 00 05 02 00 64 00 00 ef` (cold 100) | cyan |
| `7e 00 05 02 32 32 00 00 ef` (50/50)    | a blend of the two |

Reproducible from a known starting colour, and consistent with a strip controller whose
white channels are wired to LEDs this fixture renders as green and cyan.

On the MELK unit, the warm-100 frame produced no output — the lamp appeared to switch off.

Both units are RGB only. Warm output has to be approximated in RGB, and the approximation
is per-unit: `ff aa 5a` renders as plain white on MELK and as cyan on ELK.

## PoC

`poc.py` uses bleak:

```bash
python poc.py --address AA:BB:CC:DD:EE:FF red
python poc.py --address AA:BB:CC:DD:EE:FF color 255 0 0
python poc.py --address AA:BB:CC:DD:EE:FF brightness 50
python poc.py --address AA:BB:CC:DD:EE:FF --device melk brightness 50
```

`--device` selects the brightness dialect (`elk`, the default, or `melk`). Power and colour
are the same for both. `--init` sends the MELK login fragments and is off by default.

## Verification status

- **Verified** — observed on physical ELK and MELK units on 2026-09-02, sending individual
  frames over BLE with a human watching the lamp. Covers: RGB channel order on both units,
  both brightness dialects with their ranges and clamping, the inert forms listed above,
  colour and brightness working without init frames, and the `05 02` results.
- **Untested** — the alternate power-on frame, notify-characteristic behaviour, and every
  command outside those listed here.

Notifications were silent during testing, so track state client-side. Only one central can
hold a connection — disconnect the vendor app first.
