#!/usr/bin/env python3
"""
Proof of concept controller for ELK-BLEDOM07 lights using the 0x7e BLE protocol.

The device we tested exposes:
  - Service: 0000fff0-0000-1000-8000-00805f9b34fb
  - Write:   0000fff3-0000-1000-8000-00805f9b34fb (no response)
  - Notify:  0000fff4-0000-1000-8000-00805f9b34fb

Commands are unencrypted 0x7e-framed payloads. Some models require a short init
sequence before honoring power/color writes, so this PoC sends it by default.
"""

import argparse
import asyncio
from typing import Iterable, List, Optional

from bleak import BleakClient

WRITE_UUID = "0000fff3-0000-1000-8000-00805f9b34fb"


# Known working frames on ELK-BLEDOM07
INIT_FRAMES = [bytes.fromhex("7e0783"), bytes.fromhex("7e0404")]
POWER_ON = bytes.fromhex("7e00040100000000ef")
POWER_ON_ALT = bytes.fromhex("7e0404f00001ff00ef")
POWER_OFF = bytes.fromhex("7e0004000000ff00ef")


def color_frame(r: int, g: int, b: int) -> bytes:
    """Build a color packet: 7e 00 05 03 RR GG BB 00 ef."""
    for val in (r, g, b):
        if not (0 <= val <= 255):
            raise ValueError("RGB values must be 0-255")
    return bytes([0x7E, 0x00, 0x05, 0x03, r, g, b, 0x00, 0xEF])


PRESETS = {
    "on": POWER_ON,
    "on_alt": POWER_ON_ALT,
    "off": POWER_OFF,
    "red": color_frame(255, 0, 0),
    "green": color_frame(0, 255, 0),
    "blue": color_frame(0, 0, 255),
    "white": color_frame(255, 255, 255),
}


async def send_frames(address: str, frames: Iterable[bytes], *, delay: float = 0.4) -> None:
    async with BleakClient(address) as client:
        for frame in frames:
            await client.write_gatt_char(WRITE_UUID, frame, response=False)
            print(f"sent {frame.hex()}")
            await asyncio.sleep(delay)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ELK-BLEDOM07 BLE PoC (0x7e protocol)")
    parser.add_argument("--address", required=True, help="MAC address of the lamp (e.g. BE:67:00:62:1C:C7)")
    parser.add_argument("--skip-init", action="store_true", help="Skip init frames (use if already initialised)")
    sub = parser.add_subparsers(dest="command", required=True)

    for name in PRESETS:
        sub.add_parser(name, help=f"Send preset '{name}'")

    color = sub.add_parser("color", help="Send arbitrary RGB color")
    color.add_argument("r", type=int)
    color.add_argument("g", type=int)
    color.add_argument("b", type=int)

    return parser.parse_args()


def build_command_frames(args: argparse.Namespace) -> List[bytes]:
    frames: List[bytes] = []
    if not args.skip_init:
        frames.extend(INIT_FRAMES)

    if args.command == "color":
        frames.append(color_frame(args.r, args.g, args.b))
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
