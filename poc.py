#!/usr/bin/env python3
"""
Proof of concept controller for ELK-BLEDOM07 style lights using the 0x7e BLE protocol.

The devices tested expose:
  - Service: 0000fff0-0000-1000-8000-00805f9b34fb
  - Write:   0000fff3-0000-1000-8000-00805f9b34fb (no response)
  - Notify:  0000fff4-0000-1000-8000-00805f9b34fb

Commands are unencrypted 0x7e-framed payloads. Power and colour are identical across the
two units tested; brightness is not, so pick the dialect with --device. See README.md.
"""

import argparse
import asyncio
from typing import Iterable, List

from bleak import BleakClient

WRITE_UUID = "0000fff3-0000-1000-8000-00805f9b34fb"

# MELK-specific login fragments. Not required on ELK -- verified: colour and brightness
# both work on a fresh connection without them. They are also not well-formed 9-byte
# frames (no 0xEF terminator), so they are opt-in via --init rather than sent by default.
INIT_FRAMES = [bytes.fromhex("7e0783"), bytes.fromhex("7e0404")]

POWER_ON = bytes.fromhex("7e00040100000000ef")
POWER_ON_ALT = bytes.fromhex("7e0404f00001ff00ef")  # untested
POWER_OFF = bytes.fromhex("7e0004000000ff00ef")

# Brightness is a 0-100 field on both units and clamps above 100 (255 is indistinguishable
# from 100). The two devices use incompatible frames: each one is completely inert on the
# other, silently and with no error.
BRIGHTNESS_MIN = 0
BRIGHTNESS_MAX = 100


def color_frame(r: int, g: int, b: int) -> bytes:
    """Build a colour packet: 7e 00 05 03 RR GG BB 00 ef. Channel order is R,G,B."""
    for val in (r, g, b):
        if not 0 <= val <= 255:
            raise ValueError("RGB values must be 0-255")
    return bytes([0x7E, 0x00, 0x05, 0x03, r, g, b, 0x00, 0xEF])


def brightness_frame(level: int, device: str) -> bytes:
    """Build a brightness packet for the given device dialect.

    ELK:  7e 00 01 LL 00 00 00 00 ef
    MELK: 7e 04 01 LL ff 00 ff 00 ef  -- bytes 4-6 are not RGB; they must be ff 00 ff.
    """
    if not BRIGHTNESS_MIN <= level <= BRIGHTNESS_MAX:
        raise ValueError(
            f"brightness must be {BRIGHTNESS_MIN}-{BRIGHTNESS_MAX}; "
            f"{level} is out of range and the device clamps rather than scaling"
        )
    if device == "melk":
        return bytes([0x7E, 0x04, 0x01, level, 0xFF, 0x00, 0xFF, 0x00, 0xEF])
    return bytes([0x7E, 0x00, 0x01, level, 0x00, 0x00, 0x00, 0x00, 0xEF])


PRESETS = {
    "on": POWER_ON,
    "on_alt": POWER_ON_ALT,
    "off": POWER_OFF,
    "red": color_frame(255, 0, 0),
    "green": color_frame(0, 255, 0),
    "blue": color_frame(0, 0, 255),
    "white": color_frame(255, 255, 255),
}


async def send_frames(
    address: str, frames: Iterable[bytes], *, delay: float = 0.4
) -> None:
    async with BleakClient(address) as client:
        for frame in frames:
            await client.write_gatt_char(WRITE_UUID, frame, response=False)
            print(f"sent {frame.hex()}")
            await asyncio.sleep(delay)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ELK-BLEDOM07 BLE PoC (0x7e protocol)")
    parser.add_argument("--address", required=True, help="MAC address of the lamp")
    parser.add_argument(
        "--device",
        choices=["elk", "melk"],
        default="elk",
        help="brightness dialect; power and colour are identical (default: elk)",
    )
    parser.add_argument(
        "--init",
        action="store_true",
        help="send the MELK login fragments first (not required on ELK)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for name in PRESETS:
        sub.add_parser(name, help=f"Send preset '{name}'")

    color = sub.add_parser("color", help="Send arbitrary RGB colour")
    color.add_argument("r", type=int)
    color.add_argument("g", type=int)
    color.add_argument("b", type=int)

    brightness = sub.add_parser(
        "brightness", help=f"Set brightness ({BRIGHTNESS_MIN}-{BRIGHTNESS_MAX})"
    )
    brightness.add_argument("level", type=int)

    return parser.parse_args()


def build_command_frames(args: argparse.Namespace) -> List[bytes]:
    frames: List[bytes] = list(INIT_FRAMES) if args.init else []

    if args.command == "color":
        frames.append(color_frame(args.r, args.g, args.b))
    elif args.command == "brightness":
        frames.append(brightness_frame(args.level, args.device))
    else:
        frames.append(PRESETS[args.command])
    return frames


def main() -> None:
    args = parse_args()
    frames = build_command_frames(args)
    print(f"Target: {args.address}")
    asyncio.run(send_frames(args.address, frames))


if __name__ == "__main__":
    main()
