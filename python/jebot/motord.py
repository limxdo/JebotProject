#!/usr/bin/env python3

from . import RUNTIME_PATH as _RUNTIME_PATH

RUNTIME_PATH = _RUNTIME_PATH + "/motord"

CMD_FIFO          = RUNTIME_PATH + "/cmd"
REPLY_FIFO        = RUNTIME_PATH + "/reply"
MOTORS_STATE_FILE = RUNTIME_PATH + "/motors_state"

REPLY_SUCCESS = 0
REPLY_BLOCKED = 1
REPLY_SKIPPED = 2
REPLY_FAILED  = 3

MOTORS_STATE_RUNNING = "running"
MOTORS_STATE_IDLE = "idle"

def _get_reply():
    with open(REPLY_FIFO_PATH, 'r') as f:
        tmp = f.read().strip().split()

    rep, moved = None, None

    rep = {
        "SUCCESS": REPLY_SUCCESS,
        "BLOCKED": REPLY_BLOCKED,
        "SKIPPED": REPLY_SKIPPED,
        "FAILED":  REPLY_FAILED
    }.get(tmp[0], None)

    if len(tmp) == 2:
        moved = int(tmp[1])

    return rep, moved

def move_forward(dist_cm:int, reply=False):
    with open(CMD_FIFO_PATH, 'w') as f:
        f.write(f"MOVE_FORWARD {dist_cm}{" --reply" if reply else ''}")

    return _get_reply() if reply else None

def move_backward(dist_cm:int, reply=False):
    with open(CMD_FIFO_PATH, 'w') as f:
        f.write(f"MOVE_BACKWARD {dist_cm}{" --reply" if reply else ''}")

    return _get_reply() if reply else None

def turn_right(angle:int, reply=False):
    with open(CMD_FIFO_PATH, 'w') as f:
        f.write(f"TURN_RIGHT {angle}{" --reply" if reply else ''}")

    return _get_reply() if reply else None

def turn_left(angle:int, reply=False):
    with open(CMD_FIFO_PATH, 'w') as f:
        f.write(f"TURN_LEFT {angle}{" --reply" if reply else ''}")

    return _get_reply() if reply else None

def stop(reply=False):
    with open(CMD_FIFO_PATH, 'w') as f:
        f.write(f"STOP{" --reply" if reply else ''}")

    return _get_reply() if reply else None


def motors_state():
    with open(MOTORS_STATE_FILE, 'r') as f:
        return f.read().strip()
