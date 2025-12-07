# ELK-BLEDOM07 Protocol Notes

Protocol recon for the ELK-BLEDOM07 light (BLE UUID service `fff0`, write `fff3`, notify `fff4`). This model uses 0x7e-framed writes instead of the MeRGBW 0x55 frames.

## Packet examples (all unencrypted, write to `fff3`)
- Init 1: `7e0783`
- Init 2: `7e0404`
- Power on: `7e00040100000000ef`
- Power off: `7e0004000000ff00ef`
- Power on (alt): `7e0404f00001ff00ef`
- Color (red): `7e000503ff000000ef`
- Color (green): `7e00050300ff0000ef`
- Color (blue): `7e0005030000ff00ef`

Working sequence (from live testing): send `7e0783`, then `7e0404`, then power/color commands.

## PoC
See `poc.py` for a simple controller using bleak. Examples:

```bash
python poc.py --address BE:67:00:62:1C:C7 on
python poc.py --address BE:67:00:62:1C:C7 color 255 0 0
```

Set `--skip-init` if the lamp is already initialised for the session.
