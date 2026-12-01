#!/usr/bin/env python3

import sys
sys.dont_write_bytecode = True

# remove script's directory so `import jebot` finds the package, not 'jebot.py' file
# (jebot.py shadows jebot/ otherwise)
del sys.path[0]

import jebot
import jebot.logger as logger
import jebot.ultrasonicd as ultrasonicd
import jebot.motord as motord
import jebot.stt as stt

import os
import signal
from time import sleep
import json

# constants
STT_DATA_PATH = jebot.SHARE_PATH + "/stt"

STTD_RUNTIME_PATH     = jebot.RUNTIME_PATH + "/sttd"
STTD_PID_PATH         = STTD_RUNTIME_PATH + "/pid"
STTD_LISTENING_FILE   = STTD_RUNTIME_PATH + "/listening"
STTD_TEXT_FILE        = STTD_RUNTIME_PATH + "/text"
STTD_LANG_FILE        = STTD_RUNTIME_PATH + "/lang"
STTD_LISTEN_MUTE_FILE = STTD_RUNTIME_PATH + "/listen_mute"
STTD_LAST_LANG_FILE   = jebot.VAR_PATH + "/last_lang"
STT_MODELS_PATH       = STT_DATA_PATH + "/models"
STTD_DATA_FILE        = STT_DATA_PATH + "/simple_data.json"

# listening
LISTENING_DISTANCE = 30 # cm

try:
    running = True
    custom_words_en = set()

    # signal handler
    def handler(signum, frame):
        global running
        running = False
        stt.TimeEnd = 0 # stop listening

    # set signals function
    signal.signal(signal.SIGINT, handler)
    signal.signal(signal.SIGTERM, handler)

    with open(STTD_DATA_FILE, "r") as f:
        data = json.load(f)

    Lang = None

    # paths
    if not os.path.exists(jebot.RUNTIME_PATH):
        os.mkdir(jebot.RUNTIME_PATH, 0o755);
    os.chmod(jebot.RUNTIME_PATH, 0o755)

    if not os.path.exists(STTD_RUNTIME_PATH):
        os.mkdir(STTD_RUNTIME_PATH, 0o755)
    os.chmod(STTD_RUNTIME_PATH, 0o755)

    if not os.path.exists(jebot.VAR_PATH):
        os.mkdir(jebot.VAR_PATH, 0o755)
    os.chmod(jebot.VAR_PATH, 0o755)

    # listening
    def set_listening(listen:bool):
        # write atomicly
        with open(STTD_LISTENING_FILE + ".tmp", 'w') as f:
            f.write(f"{int(listen)}\n")

        try:
            os.rename(STTD_LISTENING_FILE + ".tmp", STTD_LISTENING_FILE)
        except Exception:
            try:
                os.remove(STTD_LISTENING_FILE + ".tmp")
            except Exception:
                pass

    # create STTD_TEXT_FILE
    def write_text(text):
        with open(STTD_TEXT_FILE, "w") as Text_file:
            Text_file.write(text)

    def listening_condition():
        try:
            with open(STTD_LISTEN_MUTE_FILE, 'r') as f:
                tmp = f.read().strip()
            listen_mute = bool(int(tmp))
        except (ValueError, FileNotFoundError):
            with open(STTD_LISTEN_MUTE_FILE, 'w') as f:
                f.write("0")
            listen_mute = False

        try:
            motors_state = motord.motors_state()
        except FileNotFoundError:
            motors_state = motord.MOTORS_STATE_IDLE # default

        try:
            right = ultrasonicd.front_right_distance()
            left = ultrasonicd.front_left_distance()
        except FileNotFoundError:
            right = 0.0
            left = 0.0

        if running and not listen_mute and ((right != ultrasonicd.ULTRASONIC_OUT_OF_RANGE and right <= LISTENING_DISTANCE) or (left != ultrasonicd.ULTRASONIC_OUT_OF_RANGE and left <= LISTENING_DISTANCE)) and motors_state == motord.MOTORS_STATE_IDLE:
            set_listening(True)
            return True

        set_listening(False)
        return False

    if os.path.exists(STTD_LAST_LANG_FILE):
        with open(STTD_LAST_LANG_FILE, 'r') as f:
            Lang = f.read().strip()

    if Lang != "en" and Lang != "ar":
        Lang = "en"
        with open(STTD_LAST_LANG_FILE, 'w') as f:
            f.write(Lang + '\n')

    # write lang
    with open(STTD_LANG_FILE, 'w') as f:
        f.write(Lang + '\n')

    # write pid
    with open(STTD_PID_PATH, 'w') as f:
        f.write(f"{os.getpid()}\n")

    for keys in data["en"]:
        for words in keys.split():
            custom_words_en.add(words)

    custom_words_en = list(custom_words_en)


    # create files
    write_text("")
    set_listening(False)

    with open(STTD_LISTEN_MUTE_FILE, 'w') as f:
        f.write("0\n") # default is unmuted

    os.chmod(STTD_LISTEN_MUTE_FILE, 0o666)
    os.chmod(STTD_TEXT_FILE, 0o644)
    os.chmod(STTD_LISTENING_FILE, 0o644)

    # check model
    if not os.path.exists(f"{STT_MODELS_PATH}/{"en"}"):
        raise FileNotFoundError(f"model 'en' not found")

    if not os.path.exists(f"{STT_MODELS_PATH}/{"ar"}"):
        raise FileNotFoundError(f"model 'ar' not found")

    # load model
    stt.load_model(f"{STT_MODELS_PATH}/en", "en")
    stt.load_model(f"{STT_MODELS_PATH}/ar", "ar")

except Exception as e:
    logger.log_fatal(e)
    sys.exit(1)


while running:
    try:
        RandomText = None

        if Lang == "en":
            RandomText = stt.listen(Lang, condition=listening_condition, custom_words=custom_words_en)
        elif Lang == "ar":
            RandomText = stt.listen(Lang, condition=listening_condition)
            
        if isinstance(RandomText, str):
            key = stt.simple(RandomText, data[Lang])
            if key and key in data[Lang]:
                logger.log_info(f"text: {data[Lang][key]}")
                write_text(f"{data[Lang][key]}\n")

                if data[Lang][key] == "CHANGE_LANG":
                    if Lang == "ar":
                        logger.log_info(f"changed language from {Lang} to en")
                        Lang = "en"
                    elif Lang == "en":
                        logger.log_info(f"changed language from {Lang} to ar")
                        Lang = "ar"

                    with open(STTD_LANG_FILE, 'w') as f:
                        f.write(Lang + '\n')
                    with open(STTD_LAST_LANG_FILE, 'w') as f:
                        f.write(Lang + '\n')

            else:
                logger.log_info("text: NOT_UNDERSTAND")
                write_text("NOT_UNDERSTAND\n")

        sleep(0.01)
    except Exception as e:
        logger.log_err(e)

# exit
try:
    os.remove(STTD_TEXT_FILE)
    os.remove(STTD_LANG_FILE)
    os.remove(STTD_LISTENING_FILE)
    os.remove(STTD_LISTEN_MUTE_FILE)
    os.remove(STTD_PID_PATH)
    os.rmdir(STTD_RUNTIME_PATH)

    try: os.rmdir(jebot.RUNTIME_PATH)
    except OSError: pass # if other programs uses this path
except Exception as e:
    logger.log_err(f"exit: {e}")

sys.exit(0)
