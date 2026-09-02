# ELK-BLEDOM07 Protocol Notes

Protocol recon for ELK-BLEDOM07 style lamps, verified against physical hardware.
These use `0x7e`-framed writes, unlike the MeRGBW `0x55` frames
([mergbw-protocol](https://github.com/SplitterBlue/mergbw-protocol)).

- Service: `0000fff0-0000-1000-8000-00805f9b34fb`
- Write:   `0000fff3-0000-1000-8000-00805f9b34fb` (write without response)
- Notify:  `0000fff4-0000-1000-8000-00805f9b34fb`

No AES, no pairing. Frames are fixed 9-byte payloads (`7e … ef`) with no checksum.

## Two devices, two brightness protocols

This family advertises under several names and they are **not interchangeable**. Two units
were tested here, referred to below as **ELK** (`ELK-BLEDOM07`) and **MELK**. They accept
identical power and colour frames, which makes them look like the same device — but their
brightness commands are completely different, and each one is inert on the other.

If you drive both with one implementation, brightness silently does nothing on one of them.

## Colour — identical on both

```
7e 00 05 03 RR GG BB 00 ef
```

Channel order is R, G, B. Verified on hardware on both units:

```
RED:   7e 00 05 03 ff 00 00 00 ef
GREEN: 7e 00 05 03 00 ff 00 00 ef
BLUE:  7e 00 05 03 00 00 ff 00 ef
```

## Power — identical on both

```
ON:  7e 00 04 01 00 00 00 00 ef
OFF: 7e 00 04 00 00 00 ff 00 ef
```

The `ff` at offset 6 of the off frame is fixed padding for that command, not a colour
channel. An alternate power-on frame `7e 04 04 f0 00 01 ff 00 ef` is recorded from earlier
recon but is untested.

## Brightness — different per device

### ELK: `7e 00 01 LL 00 00 00 00 ef`

Range **0–100**, linear, and it **clamps** above 100 — `255` is indistinguishable from
`100`. Verified by A/B comparison on hardware.

```
7e 00 01 05 00 00 00 00 ef    very dim
7e 00 01 32 00 00 00 00 ef    ~half
7e 00 01 64 00 00 00 00 ef    full
7e 00 01 ff 00 00 00 00 ef    identical to 100 (clamped)
```

This settles a disagreement between existing open-source implementations, which variously
claim 0–100 and 0–255 for this field. On this hardware it is 0–100.

### MELK: `7e 04 01 LL ff 00 ff 00 ef`

Note three differences: variant byte `04` rather than `00`, and the trailing bytes must be
`ff 00 ff`.

```
7e 04 01 32 ff 00 ff 00 ef    ~half
7e 04 01 64 ff 00 ff 00 ef    full
7e 04 01 ff ff 00 ff 00 ef    identical to 100 (clamped)
```

Also verified, and worth stating because plausible-looking alternatives fail silently:

- `7e 00 01 LL …` (ELK's form, variant `00`) is **completely inert** on MELK. No error, no
  effect — the bulb ignores it.
- `7e 04 01 LL ff ff ff 00 ef` — the trailing-byte form built by the vendor Android app's
  `changeBrightness()` — is **also inert**. Only `ff 00 ff` works.
- ELK's form is inert on MELK *and* MELK's form is inert on ELK. They do not overlap.

Bytes 4–6 of the MELK frame are **not** RGB, despite sitting where RGB sits in the colour
frame. Brightness changes leave the colour untouched. Any implementation packing a colour
into a brightness frame is doing something the device does not ask for.

## The init frames are not required

```
7e 07 83
7e 04 04
```

These 3-byte fragments are widely described as a mandatory login for this family. They are
documented in the elkbledom project as a workaround for advertised **MELK** controllers
specifically.

**On ELK they are unnecessary.** Verified: colour and brightness commands both work on a
fresh connection with no init frames sent. They are also not valid 9-byte frames for this
protocol — they carry no `ef` terminator, and each is the truncated prefix of a longer
command in other variants of the family.

Sending them to an ELK unit is at best a no-op. Treat them as MELK-only, gated behind a
positively identified MELK model, rather than a blanket prelude on every connection.

## `05 02` is not usable colour temperature

The family documents a CCT form `7e 00 05 02 <warm> <cold> 00 00 ef`, with warm and cold
summing to 100. **On the ELK unit tested it produces colours, not white:**

| Frame | Result |
|-------|--------|
| `7e 00 05 02 64 00 00 00 ef` (warm 100) | green |
| `7e 00 05 02 00 64 00 00 ef` (cold 100) | cyan |
| `7e 00 05 02 32 32 00 00 ef` (50/50)    | a blend of the two |

Reproducible from a known starting colour. The behaviour is consistent with a strip
controller whose white channels are wired to LEDs this fixture renders as green and cyan.

On the MELK unit, the same warm-100 frame produced **no output at all** — the lamp appeared
to switch off.

**Neither unit has a usable white or amber emitter.** The warmest either can produce is an
RGB approximation, and on MELK a nominal warm value such as `ff aa 5a` renders as plain
white rather than amber. If you need real amber, this hardware cannot do it — by contrast
the MeRGBW/LT-06 lamps have a dedicated amber emitter reachable as a scene.

## PoC

`poc.py` uses bleak:

```bash
python poc.py --address AA:BB:CC:DD:EE:FF red
python poc.py --address AA:BB:CC:DD:EE:FF color 255 0 0
python poc.py --address AA:BB:CC:DD:EE:FF brightness 50
python poc.py --address AA:BB:CC:DD:EE:FF --device melk brightness 50
```

`--device` selects the brightness dialect (`elk`, the default, or `melk`); it makes no
difference to power or colour. `--init` sends the MELK login fragments, off by default —
earlier versions of this PoC sent them on every command, which the testing above shows is
unnecessary.

## Verification status

- **Verified** — observed on physical ELK and MELK units on 2026-09-02, sending individual
  frames over BLE with a human watching the lamp. Covers: RGB channel order on both units,
  both brightness dialects and their ranges and clamping, the mutual inertness of the two
  brightness forms, colour and brightness working without init frames, and the `05 02`
  results above.
- **Untested** — the alternate power-on frame, notify-characteristic behaviour, and every
  command not listed here.

Notifications were silent during testing, so state must be tracked client-side. Only one
central can hold a connection — make sure the vendor app is disconnected first.
