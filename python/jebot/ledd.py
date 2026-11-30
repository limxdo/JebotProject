#!/usr/bin/env python3

from . import RUNTIME_PATH as _RUNTIME_PATH

import time
import threading

RUNTIME_PATH = _RUNTIME_PATH + "/ledd"
CMD_FIFO_PATH = RUNTIME_PATH + "/cmd"

def set_led(r:int, g:int, b:int):
    if (r < 0 or r > 255) or (g < 0 or g > 255) or (b < 0 or b > 255):
        raise ValueError("values must be >= 0 and <= 255")

    with open(CMD_FIFO_PATH, 'w') as f:
        f.write(f"{r} {g} {b}")


# jebot led here ^^
# made by Rfg6e :3

# threading vars
_running_thread = None
_running = False

# patterns vars
_FRAME = 0.02


def _pulse(r, g, b, speed):
    step = 0
    while _running:
        x = (step * speed) % 510
        if x > 255:
            x = 510 - x
        x = x * x // 255  # squared so jebot fades smooth and not ugly >_<
        lvl = 10 + x * 245 // 255  # jebot never fully sleeps just gets deep or smth idk
        set_led(r * lvl // 255, g * lvl // 255, b * lvl // 255)
        time.sleep(_FRAME)
        step = (step + 1) % 510


# base function
def _pattern_talking():
    # jebot is yapping so all the colors come out ^^
    step = 0
    while _running:
        p = (step * 2) % 256
        if p < 85:
            set_led(255 - p * 3, p * 3, 0)
        elif p < 170:
            p -= 85
            set_led(0, 255 - p * 3, p * 3)
        else:
            p -= 170
            set_led(p * 3, 0, 255 - p * 3)
        time.sleep(_FRAME)
        step = (step + 1) % 128

# thread function
def pattern_talking():
    global _running_thread, _running

    if _running_thread and _running_thread.is_alive():
        _running = False
        _running_thread.join()

    _running_thread = threading.Thread(target=_pattern_talking, daemon=True)
    _running = True
    _running_thread.start()
    

def _pattern_hearing():
    _pulse(255, 200, 0, 3)  # slow yellow breathing bc jebot is listening owo

def pattern_hearing():
    global _running_thread, _running

    if _running_thread and _running_thread.is_alive():
        _running = False
        _running_thread.join()

    _running_thread = threading.Thread(target=_pattern_hearing, daemon=True)
    _running = True
    _running_thread.start()


def _pattern_moving():
    _pulse(0, 0, 255, 5)  # blue and a bit faster bc jebot is going places ^^

def pattern_moving():
    global _running_thread, _running

    if _running_thread and _running_thread.is_alive():
        _running = False
        _running_thread.join()

    _running_thread = threading.Thread(target=_pattern_moving, daemon=True)
    _running = True
    _running_thread.start()


def _pattern_error():
    set_led(255, 0, 0)  # jebot messed up >_<
    while _running: time.sleep(0.01)

def pattern_error():
    global _running_thread, _running

    if _running_thread and _running_thread.is_alive():
        _running = False
        _running_thread.join()

    _running_thread = threading.Thread(target=_pattern_error, daemon=True)
    _running = True
    _running_thread.start()

def pattern_off():
    global _running_thread, _running

    if _running_thread and _running_thread.is_alive():
        _running = False
        _running_thread.join()
    set_led(0, 0, 0)

