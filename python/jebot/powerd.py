#!/usr/bin/env python3

from . import RUNTIME_PATH as _RUNTIME_PATH

RUNTIME_PATH = _RUNTIME_PATH + "/powerd"

INA219_PATH = RUNTIME_PATH + "/ina219"
INA219_VBUS_PATH    = INA219_PATH + "/bus_voltage"
INA219_VSHUNT_PATH  = INA219_PATH + "/shunt_voltage"
INA219_CURRENT_PATH = INA219_PATH + "/current"
INA219_POWER_PATH   = INA219_PATH + "/power"
# warnings
INA219_LOW_BATTERY_PATH = INA219_PATH + "/low_battery"
INA219_POWER_LOST_PATH  = INA219_PATH + "/power_lost"

X1201_PATH = RUNTIME_PATH + "/x1201"
X1201_VOLTAGE_PATH  = X1201_PATH + "/votage"
X1201_CAPACITY_PATH = X1201_PATH + "/capacity"
X1201_CHARGING_PATH = X1201_PATH + "/charging"
# warnings
X1201_LOW_BATTERY_PATH = X1201_PATH + "/low_battery"

ERROR = -1

# INA219
def ina219_bus_voltage():
    with open(INA219_VBUS_PATH, 'r') as f:
        ret = f.read().strip()

    return ERROR if ret == "error" else float(ret)
    

def ina219_shunt_voltage():
    with open(INA219_VSHUNT_PATH, 'r') as f:
        ret = f.read().strip()

    return ERROR if ret == "error" else float(ret)

def ina219_current():
    with open(INA219_CURRENT_PATH, 'r') as f:
        ret = f.read().strip()

    return ERROR if ret == "error" else float(ret)

def ina219_power():
    with open(INA219_POWER_PATH, 'r') as f:
        ret = f.read().strip()

    return ERROR if ret == "error" else float(ret)

# battery warnings
def ina219_low_battery():
    with open(INA219_LOW_BATTERY_PATH, 'r') as f:
        return bool(int(f.read().strip()))

def ina219_power_lost():
    with open(INA219_POWER_LOST_PATH, 'r') as f:
        return bool(int(f.read().strip()))

# X1201
def x1201_votage():
    with open(X1201_VOLTAGE_PATH, 'r') as f:
        ret = f.read().strip()

    return ERROR if ret == "error" else float(ret)

def x1201_capacity():
    with open(X1201_CAPACITY_PATH, 'r') as f:
        ret = f.read().strip()

    return ERROR if ret == "error" else float(ret)

def x1201_charging():
    with open(X1201_CHARGING_PATH, 'r') as f:
        ret = f.read().strip()

    if ret == "error":
        return ERROR

    return bool(int(ret))

# battery warnings
def x1201_low_battery():
    with open(X1201_LOW_BATTERY_PATH, 'r') as f:
        return bool(int(f.read().strip()))
