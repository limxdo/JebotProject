#!/usr/bin/env python3

from . import RUNTIME_PATH as _RUNTIME_PATH
import os

RUNTIME_PATH = _RUNTIME_PATH + "/sttd"

TEXT_PATH             = RUNTIME_PATH + "/text"
LANG_PATH             = RUNTIME_PATH + "/lang"
LISTENING_PATH        = RUNTIME_PATH + "/listening"
STTD_LISTEN_MUTE_FILE = RUNTIME_PATH + "/listen_mute"

def listening():
    with open(LISTENING_PATH, 'r') as f:
        return bool(int(f.read().strip()))

def text():
    cmd = None

    # temporary fix: check size before read to avoid losing commands
    # written by sttd between the read and clear
    if os.path.getsize(TEXT_PATH) > 0:
        with open(TEXT_PATH, 'r') as f:
            cmd = f.read().strip()

        # temporary method to delete the command after reading it (this will be changed later).
        with open(TEXT_PATH, 'w') as f:
            f.write("")

    return cmd

def lang():
    with open(LANG_PATH, 'r') as f:
        return f.read().strip()

def listen_mute(mute:bool):
    try:
        with open(STTD_LISTEN_MUTE_FILE, 'w') as f:
            f.write(f"{int(mute)}\n")
    except FileNotFoundError:
        pass # ignore it temporary
