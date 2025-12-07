# ELK-BLEDOM07 BLE protocol

Device tested: `ELK-BLEDOM07` (MAC `BE:67:00:62:1C:C7`). GATT:
- Service: `0000fff0-0000-1000-8000-00805f9b34fb`
- Write:   `0000fff3-0000-1000-8000-00805f9b34fb` (no response)
- Notify:  `0000fff4-0000-1000-8000-00805f9b34fb`

No AES or pairing required. Commands are short 0x7e-framed payloads.

## Command bytes observed
- Init 1: `7e0783`
- Init 2: `7e0404`
- Power on: `7e00040100000000ef`
- Power off: `7e0004000000ff00ef`
- Power on (alt): `7e0404f00001ff00ef`
- Color red: `7e000503ff000000ef`
- Color green: `7e00050300ff0000ef`
- Color blue: `7e0005030000ff00ef`

### Working flow
1. Send Init 1 then Init 2 (some MELK/ELK models ignore commands without this).
2. Send a power-on frame (either variant works on this device).
3. Send a color frame (`7e000503RRGGBB00ef`).

### Notes
- All writes are unacknowledged (`response=False`).
- Notifications were silent during testing; state must be tracked client-side.
- Only one central can hold a connection; ensure the mobile app is disconnected.
