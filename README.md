# ELK-BLEDOM07 Protocol

BLE protocol for ELK-BLEDOM07 style lamps.

- Service: `0000fff0-0000-1000-8000-00805f9b34fb`
- Write:   `0000fff3-0000-1000-8000-00805f9b34fb` (write without response)
- Notify:  `0000fff4-0000-1000-8000-00805f9b34fb`

Connect and write. Frames are plaintext, 9 bytes, `7e … ef`.

## Two devices, two brightness protocols

This family advertises under several names. Two units are documented here, called **ELK**
(`ELK-BLEDOM07`) and **MELK**. They accept identical power and color frames. Their
brightness frames are separate protocols: each device ignores the other's form.

Drive both with one brightness implementation and it will silently do nothing on one of
them.

## Color

```
7e 00 05 03 RR GG BB 00 ef
```

Channel order is R, G, B.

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

Offset 6 of the off frame is fixed padding.

An alternate power-on frame `7e 04 04 f0 00 01 ff 00 ef` appears in earlier recon —
**untested**.

## Brightness

### ELK: `7e 00 01 LL 00 00 00 00 ef`

`LL` is 0–100, linear. Values above 100 clamp to full.

```
7e 00 01 05 00 00 00 00 ef    very dim
7e 00 01 32 00 00 00 00 ef    ~half
7e 00 01 64 00 00 00 00 ef    full
7e 00 01 ff 00 00 00 00 ef    full (clamped)
```

### MELK: `7e 04 01 LL ff 00 ff 00 ef`

Variant byte `04` and trailing bytes `ff 00 ff` are both required. `LL` is 0–100 and clamps
above 100.

```
7e 04 01 32 ff 00 ff 00 ef    ~half
7e 04 01 64 ff 00 ff 00 ef    full
7e 04 01 ff ff 00 ff 00 ef    full (clamped)
```

MELK ignores two other forms, with no error:

- `7e 00 01 LL 00 00 00 00 ef`, the ELK form.
- `7e 04 01 LL ff ff ff 00 ef`, the form the vendor Android app's `changeBrightness()`
  builds.

Bytes 4–6 of the MELK frame are fixed control bytes. Brightness leaves the color unchanged.

## Init frames

```
7e 07 83
7e 04 04
```

A MELK login sequence. Both are 3 bytes with no `ef` terminator, and each is the truncated
prefix of a longer command in other variants of the family.

ELK accepts color and brightness on a fresh connection with neither fragment sent. Gate
them behind a positively identified MELK model.

## Color temperature — `05 02`

`7e 00 05 02 <warm> <cold> 00 00 ef`, warm and cold summing to 100. On ELK it drives color
channels:

| Frame | Result |
|-------|--------|
| `7e 00 05 02 64 00 00 00 ef` (warm 100) | green |
| `7e 00 05 02 00 64 00 00 ef` (cold 100) | cyan |
| `7e 00 05 02 32 32 00 00 ef` (50/50)    | a blend of the two |

The behavior fits a strip controller whose white channels are wired to LEDs this fixture
renders as green and cyan.

On MELK, warm 100 produces no output — the lamp appears to switch off.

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

`--device` selects the brightness dialect (`elk`, the default, or `melk`). Power and color
are the same for both. `--init` sends the MELK login fragments and is off by default.

## Operational notes

- Writes are unacknowledged (`response=False`).
- Notify stays silent; track state client-side.
- One central at a time — disconnect the vendor app first.
- Hold a persistent connection. Reconnecting per command on a constrained host produces
  frequent "device not found" failures with the lamp advertising normally, which reads as
  a protocol failure and is not one.
