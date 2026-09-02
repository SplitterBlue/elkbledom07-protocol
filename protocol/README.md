# ELK-BLEDOM07 BLE protocol

Condensed reference. Full detail and verification status in the top-level `README.md`.

GATT:
- Service: `0000fff0-0000-1000-8000-00805f9b34fb`
- Write:   `0000fff3-0000-1000-8000-00805f9b34fb` (no response)
- Notify:  `0000fff4-0000-1000-8000-00805f9b34fb`

No AES or pairing. Fixed 9-byte `7e … ef` frames, no checksum.

## Shared by both tested units (ELK and MELK)

```
POWER ON:  7e 00 04 01 00 00 00 00 ef
POWER OFF: 7e 00 04 00 00 00 ff 00 ef
COLOUR:    7e 00 05 03 RR GG BB 00 ef      channel order R,G,B (verified)

RED:       7e 00 05 03 ff 00 00 00 ef
GREEN:     7e 00 05 03 00 ff 00 00 ef
BLUE:      7e 00 05 03 00 00 ff 00 ef
```

Offset 6 of the off frame is fixed padding.

## Brightness: one protocol per device

| Device | Frame | Range |
|--------|-------|-------|
| ELK  | `7e 00 01 LL 00 00 00 00 ef` | 0–100, linear, clamps above |
| MELK | `7e 04 01 LL ff 00 ff 00 ef` | 0–100, clamps above |

Each device ignores the other's form, silently and with no error. `7e 04 01 LL ff ff ff 00
ef`, the form the vendor app's `changeBrightness()` builds, is also ignored by MELK.

MELK's bytes 4–6 are fixed control bytes. Brightness leaves colour unchanged on both units.

```
ELK:   7e 00 01 05 00 00 00 00 ef   very dim
       7e 00 01 32 00 00 00 00 ef   ~half
       7e 00 01 64 00 00 00 00 ef   full
MELK:  7e 04 01 32 ff 00 ff 00 ef   ~half
       7e 04 01 64 ff 00 ff 00 ef   full
```

## Init frames: MELK login

```
7e 07 83
7e 04 04
```

ELK accepts colour and brightness on a fresh connection with neither sent (verified).
Both fragments are 3 bytes with no `ef` terminator, and each is the truncated prefix of a
longer command in other variants. Gate them behind an identified MELK model.

## Colour temperature — `05 02`

`7e 00 05 02 <warm> <cold> 00 00 ef` (warm + cold = 100) drives colour channels on ELK:

| warm/cold | result |
|-----------|--------|
| 100 / 0 | green |
| 0 / 100 | cyan |
| 50 / 50 | blend of the two |

On MELK, warm 100 produced no output. Both units are RGB only; warm output must be
approximated in RGB, and the approximation differs per unit.

## Operational notes

- All writes unacknowledged (`response=False`).
- Notify was silent throughout testing; track state client-side.
- One central at a time — disconnect the vendor app first.
- Hold a persistent connection. Reconnecting per command on a constrained host produced
  frequent "device not found" failures with the lamp advertising normally, which reads as a
  protocol failure and is not one.
