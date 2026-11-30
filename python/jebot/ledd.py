#!/usr/bin/env python3

from . import RUNTIME_PATH as _RUNTIME_PATH

RUNTIME_PATH = _RUNTIME_PATH + "/ledd"
CMD_FIFO_PATH = RUNTIME_PATH + "/cmd"

def set_led(r:int, g:int, b:int):
    if (r < 0 or r > 255) or (g < 0 or g > 255) or (b < 0 or b > 255):
        raise ValueError("values must be >= 0 and <= 255")

    with open(CMD_FIFO_PATH, 'w') as f:
        f.write(f"{r} {g} {b}")
