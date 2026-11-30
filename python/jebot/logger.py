#!/usr/bin/env python3

import sys

debug = False

def log_print(*args, **kwargs):
    kwargs["flush"] = True
    kwargs["file"] = sys.stdout

    print(*args, **kwargs)

def log_info(*args, **kwargs):
    kwargs["flush"] = True
    kwargs["file"] = sys.stdout

    print("[INFO]", *args, **kwargs)

def log_warn(*args, **kwargs):
    kwargs["flush"] = True
    kwargs["file"] = sys.stderr

    print("[WARNING]", *args, **kwargs)

def log_err(*args, **kwargs):
    kwargs["flush"] = True
    kwargs["file"] = sys.stderr

    print("[ERROR]", *args, **kwargs)

def log_fatal(*args, **kwargs):
    kwargs["flush"] = True
    kwargs["file"] = sys.stderr

    print("[FATAL]", *args, **kwargs)

def log_debug(*args, **kwargs):
    if debug:
        kwargs["flush"] = True
        kwargs["file"] = sys.stdout
        
        print("[DEBUG]", *args, **kwargs)
