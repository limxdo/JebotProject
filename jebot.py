#!/usr/bin/env python3

import sys
# remove python's cache & bytecode
sys.dont_write_bytecode = True

# remove script's directory so `import jebot` finds the package, not this file
# (jebot.py shadows jebot/ otherwise)
del sys.path[0]

import jebot
import jebot.logger as logger
import jebot.control as control
import jebot.ledd as ledd
import jebot.motord as motord
import jebot.powerd as powerd
import jebot.sttd as sttd

import os
import signal
import json
import time
import numpy as np


# map constants
MAP_SHARE_PATH = jebot.SHARE_PATH + "/map"
MAP_SHARE_FILE = MAP_SHARE_PATH + "/map.json"
MAP_STATE_FILE = jebot.VAR_PATH + "/cache_points.json"

# constants for motord commands, for less RAM used or anything else
MOVE_FORWARD = 1
TURN_LEFT = 2
TURN_RIGHT = 3
MOVE_BACKWARD = 4
STEP = 40
ANGLE = 90

# greating
GREATING_TIMER = 5
GREATING_SOUND = "hallo_in_school.wav"

# setup, any exceptions based on 'Exception' here is fatal
try:
    # init vars
    running = True # main loop condition
    child_pid = None
    sounds_path = None
    now = 0 # now time in the loop

    # use dicts as a container/struct to store data cleaner
    sttd_vars = {
        "text": None,
        "listening": False,
        "lang": None,

        "text_excepted": False,
        "listening_excepted": False,
        "lang_excepted": False
    }

    led_vars = {
        "led_handled": False,
        "error_led_start_time": 0 # temporary time var until add error sound later
    }

    powerd_vars = {
        "ina219_low_battery": False,
        "ina219_power_lost": False,
        "x1201_low_battery": False,

        # if an exception occurs due to powerd, this vars make anti-spam logging
        "ina219_low_battery_excepted": False,
        "ina219_power_lost_excepted": False,
        "x1201_low_battery_excepted": False,

        # timers to control logging & sound
        "ina219_low_battery_timer": 0,
        "ina219_power_lost_timer": 0,
        "x1201_low_battery_timer": 0
    }

    greating_vars = {
        "greated": False,
        "timer": 0
    }

    # signal handler
    def handler(signum, frame):
        global running
        running = False

    signal.signal(signal.SIGINT, handler)
    signal.signal(signal.SIGTERM, handler)
    signal.signal(signal.SIGPIPE, signal.SIG_IGN)

    # waiting the daemons to starting (when program run's in boot)
    logger.log_info("waiting for the daemons...")
    time.sleep(3) # 3 seconds to aviod any problems

    # function to play sound from sounds_path using aplay as child process without wait
    def play_sound(sound_name:str, device="default"):
        global child_pid, led_vars

        if not os.path.exists(f"{sounds_path}/{sound_name}"):
            raise FileNotFoundError(f"sound: {sounds_path}/{sound_name} not found")

        if child_pid:
            os.kill(child_pid, signal.SIGTERM)
            os.waitpid(child_pid, 0)
            child_pid = None

        logger.log_debug(f"sound: {sound_name}")
        sttd.listen_mute(True)
        logger.log_debug("sttd.listen_mute muted")

        child_pid = os.fork()

        if child_pid == 0:
            null = os.open("/dev/null", os.O_RDWR)

            os.dup2(null, 0)
            os.dup2(null, 1)
            os.dup2(null, 2)

            os.execlp("aplay", "aplay", "-q", "-D", device, f"{sounds_path}/{sound_name}")
        else:
            ledd.pattern_talking()
            led_vars["led_handled"] = True
            logger.log_debug("led on 'talking'")

    # map
    def save_point(current_point:list,vector:str) -> None: # write current point in MAP_STATE_FILE
        dct_state = {
            "current_point":current_point,
            "vector":vector
        }
        with open(MAP_STATE_FILE,"w") as fp:
            json.dump(dct_state,fp=fp)
            fp.write("\n")

    def get_state() -> dict: # read from cache file
        if not os.path.exists(MAP_STATE_FILE):
            return None
        
        with open(MAP_STATE_FILE) as fp:
            return json.load(fp)
    

    def current_point(last_point:list,vector:str,last_command:str) -> tuple:
        # turn_right -> 1
        # turn_left -> -1

        # numbering vectors for use it in algorithm & connect each vector with it new point if last_command was MOVE_FORWARD or MOVE_BACKWARD
        dct_numb_vector = { 
        "up" : [2 , [last_point[0] - 1, last_point[1]]],
        "right" : [3 , [last_point[0], last_point[1]+1]],
        "down" : [0 , [last_point[0] + 1, last_point[1]]],
        "left" : [1 , [last_point[0], last_point[1] - 1]],
        0:"down",
        1:"left",
        2:"up",
        3:"right"
        }

        dct_BACKWARD_new_point = { # get new point by use vectors
            "up" : "down",
            "down":"up",
            "right" : "left",
            "left":"right"
        }

        dct_numb_commands = {
            "MOVE_FORWARD" : 0,
            "MOVE_BACKWARD" : 0,
            "TURN_LEFT":-1,
            "TURN_RIGHT":1
        }

        new_vector = dct_numb_vector[vector][0] + dct_numb_commands[last_command]
        new_vector = new_vector if -1 < new_vector < 4 else 3 if new_vector == -1 else 0 # handel unlogical values
        new_point = last_point

        if last_command == "MOVE_FORWARD" or last_command == "MOVE_BACKWARD": 
            new_point = dct_numb_vector[vector][1] if last_command == "MOVE_FORWARD" else dct_numb_vector[dct_BACKWARD_new_point[vector]][1]
        
        return new_point,dct_numb_vector[new_vector]


    # load USER_COMMANDS_FILE
    with open(jebot.USER_COMMANDS_FILE, "r") as f:
        user_commands = json.load(f)

    # read map.json file to get map of the plase & points
    with open(MAP_SHARE_FILE) as fp:
        dct_map = json.load(fp)
        dct_map["maps"]["school_hall"] = np.array(dct_map["maps"]["school_hall"],dtype=np.int8)

    # create paths
    if not os.path.exists(jebot.CACHE_PATH):
        os.mkdir(jebot.CACHE_PATH, 0o755)
    os.chmod(jebot.CACHE_PATH, 0o755)

    if not os.path.exists(jebot.VAR_PATH):
        os.mkdir(jebot.VAR_PATH, 0o755)
    os.chmod(jebot.VAR_PATH, 0o755)

    # The order of the vars here is important !!! 
    goal_point = None 
    now_point = None
    vector = None
    goal_vector = None # if robot arrive to the goal point , it will adjust its vector to goal vector
    dct_state = get_state() # get cuurant data from cache    

    # check if tjere is chache file
    if dct_state:
        vector = dct_state["vector"]
        now_point = dct_state["current_point"]
    else:
        logger.log_info("there is no cache file")

    sttd.listen_mute(False) # default

    
    # functions to handle anything cleaner
    def powerd_get_values():
        global powerd_vars

        try:
            powerd_vars["ina219_low_battery"] = powerd.ina219_low_battery()
            powerd_vars["ina219_low_battery_excepted"] = False
        except Exception as e:
            powerd_vars["ina219_low_battery"] = False
            if not powerd_vars["ina219_low_battery_excepted"]:
                logger.log_err(f"powerd.ina219_low_battery: {e}")
                powerd_vars["ina219_low_battery_excepted"] = True
        try:
            powerd_vars["ina219_power_lost"] = powerd.ina219_power_lost()
            powerd_vars["ina219_power_lost_excepted"] = False
        except Exception as e:
            powerd_vars["ina219_power_lost"] = False
            if not powerd_vars["ina219_power_lost_excepted"]:
                logger.log_err(f"powerd.ina219_power_lost: {e}")
                powerd_vars["ina219_power_lost_excepted"] = True
        try:
            powerd_vars["x1201_low_battery"] = powerd.x1201_low_battery()
            powerd_vars["x1201_low_battery_excepted"] = False
        except Exception as e:
            powerd_vars["x1201_low_battery"] = False
            if not powerd_vars["x1201_low_battery_excepted"]:
                logger.log_err(f"powerd.x1201_low_battery: {e}")
                powerd_vars["x1201_low_battery_excepted"] = True

    def sttd_get_values():
        global sttd_vars

        # text
        try:
            sttd_vars["text"] = sttd.text()
            sttd_vars["text_excepted"] = False
        except Exception as e:
            sttd_vars["text"] = None
            if not sttd_vars["text_excepted"]:
                logger.log_err(f"sttd.text: {e}")
                sttd_vars["text_excepted"] = True

        # lang
        try:
            sttd_vars["lang"] = sttd.lang()
            sttd_vars["lang_excepted"] = False
        except Exception as e:
            sttd_vars["lang"] = "en" # default
            if not sttd_vars["lang_excepted"]:
                logger.log_err(f"sttd.lang: {e}")
                sttd_vars["lang_excepted"] = True

        # listening
        try:
            sttd_vars["listening"] = sttd.listening()
            sttd_vars["listening_excepted"] = False
        except Exception as e:
            sttd_vars["listening"] = False
            if not sttd_vars["listening_excepted"]:
                logger.log_err(f"sttd.listening: {e}")
                sttd_vars["listening_excepted"] = True

except Exception as e:
    logger.log_fatal(e)
    sys.exit(1)


# main loop, any exceptions based on 'Exception' here just be log as error
while running:
    try:
        # update data
        now = time.time()

        sttd_get_values()
        powerd_get_values()

        sounds_path = jebot.BASE_SOUNDS_PATH + f"/{sttd_vars["lang"]}"
        lst_map = dct_map["maps"]["school_hall"].copy() # get map from map.json

        # if we dont take data from cache file we will use default value
        if not now_point:
            now_point = dct_map["points"]["home"]["coordinates"] # default value
        
        if not vector:
            vector = dct_map["points"]["home"]["vector"]  # default value


        # powerd batteries warnings logic
        if powerd_vars["ina219_power_lost"]:
            if not powerd_vars["ina219_power_lost_timer"] or powerd_vars["ina219_power_lost_timer"] <= time.time():
                # warning sound will added later
                logger.log_warn("main battery power lost")
                powerd_vars["ina219_power_lost_timer"] = now + 60 # 1.0 minute timer
        else:
            powerd_vars["ina219_power_lost_timer"] = 0 # reset the timer

        if powerd_vars["ina219_low_battery"]:
            if not powerd_vars["ina219_low_battery_timer"] or powerd_vars["ina219_low_battery_timer"] <= time.time():
                # warning sound will added later
                logger.log_warn("main battery is low")
                powerd_vars["ina219_low_battery_timer"] = now + 120 # 2.0 minute
        else:
            powerd_vars["ina219_low_battery_timer"] = 0

        if powerd_vars["x1201_low_battery"]:
            if not powerd_vars["x1201_low_battery_timer"] or powerd_vars["x1201_low_battery_timer"] <= time.time():
                # critical warning sound will added later
                logger.log_warn("backup battery is low!, the system will shutting down soon")
                powerd_vars["x1201_low_battery_timer"] = now + 20 # 20 seconds timer becase this critical
        else:
            powerd_vars["x1201_low_battery_timer"] = 0


        # greating logic
        if now_point[0] == dct_map["points"]["home"]["coordinates"][0] and now_point[1] == dct_map["points"]["home"]["coordinates"][1]: # if jebot in the home
            if not child_pid and not led_vars["error_led_start_time"]:
                if sttd_vars["listening"]:
                    if not greating_vars["greated"]:
                        play_sound(GREATING_SOUND)
                        greating_vars["greated"] = True
                        logger.log_info("greating")

                    greating_vars["timer"] = 0
                else:
                    if not greating_vars["timer"]:
                       greating_vars["timer"] = now + GREATING_TIMER
                    elif greating_vars["timer"] <= now:
                        if greating_vars["greated"]:
                            greating_vars["greated"] = False
                            logger.log_info("greating reseted")
        else:
            if greating_vars["greated"] or greating_vars["timer"]:
                greating_vars["timer"] = 0
                greating_vars["greated"] = False
                logger.log_info("greating reseted")

        # turn on the led if listening
        if sttd_vars["listening"] and not led_vars["led_handled"]:
            logger.log_info("listening")
            ledd.pattern_hearing()
            led_vars["led_handled"] = True
            logger.log_debug("led on 'hearing'")
        # turn off if handled from listening and not listening
        elif not sttd_vars["listening"] and led_vars["led_handled"] and not child_pid and not led_vars["error_led_start_time"]:
            logger.log_info("not listening")
            ledd.pattern_off()
            led_vars["led_handled"] = False
            logger.log_debug("led off")

        # get data from user_commands using sttd text
        if sttd_vars["text"]:
            logger.log_info(f"sttd_text: '{sttd_vars["text"]}'")
            if sttd_vars["text"] in user_commands:
                sound = user_commands[sttd_vars["text"]]["sound"]

                goal_point = user_commands[sttd_vars["text"]]["point"]
                if goal_point:
                    if isinstance(goal_point, str):
                        goal_vector = dct_map["points"][goal_point]["vector"]
                        goal_point = dct_map["points"][goal_point]["coordinates"]
                    
                    height,width = np.shape(lst_map)

                    if (height <= goal_point[0] or width <= goal_point[1]) or lst_map[goal_point[0]][goal_point[1]] == 1:
                        logger.log_err(f"invalid point {goal_point}")
                        goal_point = None
                        goal_vector = None

                if sound:
                    play_sound(sound)
                else:
                    logger.log_info("there is no sound")

            else:
                logger.log_err(f"'{sttd_vars["text"]}' not in user_commands")

        # clean child process if finished and close led if it on and unmute sttd
        if child_pid and os.waitpid(child_pid, os.WNOHANG)[0]:
            child_pid = None
            logger.log_debug("sound ended")
            sttd.listen_mute(False)
            logger.log_debug("sttd.listen_mute unmuted")
            if led_vars["led_handled"]:
                ledd.pattern_off()
                led_vars["led_handled"] = False
                logger.log_debug("led off")

        # temporary error led timer until error sound
        if led_vars["error_led_start_time"] and led_vars["led_handled"] and led_vars["error_led_start_time"] <= time.time():
            logger.log_debug("led error timeouted, led off")
            ledd.pattern_off()
            led_vars["error_led_start_time"] = 0
            led_vars["led_handled"] = False


        # moving logic
        if goal_point and not child_pid: # do not move while speaking
            ledd.pattern_moving()
            led_vars["led_handled"] = True
            logger.log_debug("led on 'moving'")
            while goal_point and ((now_point[0] != goal_point[0]) or (now_point[1] != goal_point[1])) and running: 
                way = control.command(lst_points=control.path(Map=lst_map,start_point=now_point,end_point=goal_point),vector=vector)
                keys = {MOVE_FORWARD:"MOVE_FORWARD",TURN_LEFT:"TURN_LEFT",TURN_RIGHT:"TURN_RIGHT"} # dict keys for convert each num with it command


                if way is None:
                    logger.log_err("there is no way")
                    break

                command_ptr = 0 # pointer to current command in the robots
                while command_ptr != len(way): # loop to send commands from list ways
                        
                    if not running: # if program takes a SIGTERM , it will off
                        break

                    try:
                        reply = {
                            MOVE_FORWARD : motord.move_forward,
                            TURN_LEFT : motord.turn_left,
                            TURN_RIGHT : motord.turn_right
                        }.get(way[command_ptr]) # send command & get replay

                        if reply is None:
                            logger.log_err(f"invalid command in way var with number {way[command_ptr]}.")
                            goal_point = None
                            break
                        
                        reply,move = reply(STEP if way[command_ptr] == MOVE_FORWARD else ANGLE,reply=True)
                        

                    except Exception as e:
                        logger.log_err(f"motord error: {e}")
                        goal_point = None
                        # error sound will added later
                        # turn on led red color (error) for 5 seconds
                        ledd.pattern_error()
                        led_vars["led_handled"] = True
                        led_vars["error_led_start_time"] = time.time() + 5
                        logger.log_debug("led on 'error'")
                        break

                    match reply:
                        case motord.REPLY_SUCCESS:
                            now_point,vector = current_point(last_point=now_point,vector=vector,last_command=keys[way[command_ptr]])
                            command_ptr += 1

                        case motord.REPLY_BLOCKED: # handel blocked reply
                            dct_near_points = { # dict for connect each vector with it point in near points
                                "down" : (now_point[0]+1,now_point[1]), 
                                "right" : (now_point[0],now_point[1]+1), 
                                "up" : (now_point[0]-1,now_point[1]), 
                                "left" : (now_point[0],now_point[1]-1)
                            } 

                            if not move: # check if blocked without cm
                                blocked_point = dct_near_points[vector] # get near blocked point
                                lst_map[blocked_point[0]][blocked_point[1]]= 1 # block near point
                                    
                                break # break to recreat a new way with new changes
                                
                            else: # check if blocked within cm (in this case, we will go back as far as the reply's distance allows)
                                reply,move = motord.move_backward(move,reply=True) # go back

                                if reply == motord.REPLY_FAILED: # if backward return faild
                                    goal_point = None
                                    logger.log_err(f"motord fatal error: FAILED")
                                    # error sound will added later

                                    ledd.pattern_error()
                                    led_vars["led_handled"] = True
                                    led_vars["error_led_start_time"] = time.time() + 5
                                    logger.log_debug("led on 'error'")

                                    break
                                
                                blocked_near_point = dct_near_points[vector] # get near blocked point
                                dct_far_points = { # dict for connect each vector with it point in far points
                                    "down" : (blocked_near_point[0]+1,blocked_near_point[1]), 
                                    "right" : (blocked_near_point[0],blocked_near_point[1]+1), 
                                    "up" : (blocked_near_point[0]-1,blocked_near_point[1]), 
                                    "left" : (blocked_near_point[0],blocked_near_point[1]-1)
                                }

                                blocked_far_point = dct_far_points[vector] # get far blocked point
                                lst_map[blocked_near_point[0]][blocked_near_point[1]] = 1 # block near point
                                lst_map[blocked_far_point[0]][blocked_far_point[1]]= 1 # block far point
                                break # break to recreat a new way with new changes
                        
                        case motord.REPLY_FAILED:
                            goal_point = None
                            logger.log_err(f"motord fatal error: FAILED")
                            # error sound will added later

                            ledd.pattern_error()
                            led_vars["led_handled"] = True
                            led_vars["error_led_start_time"] = time.time() + 5
                            logger.log_debug("led on 'error'")

                            break
            else:
                if goal_point and goal_vector: # check first
                    dct_numb_vector = { #numbering vectors for use it in algorithm
                        "up" : 2,
                        "right" : 3,
                        "down" : 0,
                        "left" : 1
                    }

                    # turn_right -> -1
                    # turn_left -> 1
                    steps = dct_numb_vector[vector] - dct_numb_vector[goal_vector]
                    
                    if steps == 3:
                        steps = -1
                    elif steps == -3:
                        steps = 1
                    
                    for _ in range(abs(steps)):
                        reply,move = (motord.turn_right if steps < 0 else motord.turn_left)(ANGLE,reply=True)
                        if reply == motord.REPLY_FAILED:
                            logger.log_err(f"motord fatal error: FAILED")
                            # error sound will added later

                            ledd.pattern_error()
                            led_vars["led_handled"] = True
                            led_vars["error_led_start_time"] = time.time() + 5
                            logger.log_debug("led on 'error'")

                            break
                        
                        if steps < 0:
                            now_point,vector = current_point(last_point=now_point,vector=vector,last_command="TURN_RIGHT")
                        else:
                            now_point,vector = current_point(last_point=now_point,vector=vector,last_command="TURN_LEFT")

                goal_point = None # after arriving at the goal_point , change gaol_points to None
                goal_vector = None

                if not led_vars["error_led_start_time"] and led_vars["led_handled"]:
                    ledd.pattern_off()
                    led_vars["led_handled"] = False
                    logger.log_debug("led off")

        time.sleep(0.01)
    except Exception as e:
        logger.log_err(e)


# exiting / cleaning here
try:
    save_point(current_point=now_point,vector=vector)
    if led_vars["led_handled"]:
        ledd.pattern_off()
except Exception as e:
    logger.log_err(f"exit: {e}")

sys.exit(0)         
