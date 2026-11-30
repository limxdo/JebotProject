#!/usr/bin/env python3

from . import RUNTIME_PATH as _RUNTIME_PATH

RUNTIME_PATH = _RUNTIME_PATH + "/ultrasonicd"

FRONT_RIGHT_PATH = RUNTIME_PATH + "/front_right"
FRONT_LEFT_PATH  = RUNTIME_PATH + "/front_left"

ULTRASONIC_OUT_OF_RANGE = 0.0

def front_right_distance():
    with open(FRONT_RIGHT_PATH, 'r') as f:
        return float(f.read())

def front_left_distance():
    with open(FRONT_LEFT_PATH, 'r') as f:
        return float(f.read())
