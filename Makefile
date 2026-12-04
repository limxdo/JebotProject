# compiler
CFLAGS 	:= -Wall -Wextra -Wno-format-truncation -Wno-unused-parameter
LDFLAGS := -lpthread
CC 		:= gcc

# paths
SRC   := src
BIN   := bin
BUILD := build

# motord
MOTORD_SRC := $(SRC)/motord.c
MOTORD_OBJ := $(BUILD)/motord.o
MOTORD_BIN := $(BIN)/motord

# ultrasonicd
ULTRASONICD_SRC := $(SRC)/ultrasonicd.c
ULTRASONICD_OBJ := $(BUILD)/ultrasonicd.o
ULTRASONICD_BIN := $(BIN)/ultrasonicd

# powerd
POWERD_SRC := $(SRC)/powerd.c
POWERD_OBJ := $(BUILD)/powerd.o
POWERD_BIN := $(BIN)/powerd

# ledd
LEDD_SRC := $(SRC)/ledd.c
LEDD_OBJ := $(BUILD)/ledd.o
LEDD_BIN := $(BIN)/ledd

# reset-button
RESET_BUTTON_SRC := $(SRC)/reset-button.c
RESET_BUTTON_OBJ := $(BUILD)/reset-button.o
RESET_BUTTON_BIN := $(BIN)/reset-button

# helpers
RUNTIME_SRC := $(SRC)/runtime.c
RUNTIME_OBJ := $(BUILD)/runtime.o

TIMER_SRC := $(SRC)/timer.c
TIMER_OBJ := $(BUILD)/timer.o

PWM_SYSFS_SRC := $(SRC)/pwm_sysfs.c
PWM_SYSFS_OBJ := $(BUILD)/pwm_sysfs.o

GPIO_CHARDEV_SRC := $(SRC)/gpio_chardev.c
GPIO_CHARDEV_OBJ := $(BUILD)/gpio_chardev.o

# create $(BIN) and $(BUILD) first
$(shell mkdir -p $(BUILD) $(BIN))

all: $(MOTORD_BIN) $(POWERD_BIN) $(ULTRASONICD_BIN) $(LEDD_BIN) $(RESET_BUTTON_BIN)

$(MOTORD_BIN): $(MOTORD_OBJ) $(RUNTIME_OBJ) $(TIMER_OBJ) $(PWM_SYSFS_OBJ) $(GPIO_CHARDEV_OBJ)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS) -lm

$(MOTORD_OBJ): $(MOTORD_SRC)
	$(CC) $(CFLAGS) -c -o $@ $< 


$(POWERD_BIN): $(POWERD_OBJ) $(RUNTIME_OBJ) $(GPIO_CHARDEV_OBJ) $(TIMER_OBJ)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS) 

$(POWERD_OBJ): $(POWERD_SRC)
	$(CC) $(CFLAGS) -c -o $@ $<


$(ULTRASONICD_BIN): $(ULTRASONICD_OBJ) $(TIMER_OBJ) $(RUNTIME_OBJ) $(GPIO_CHARDEV_OBJ)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

$(ULTRASONICD_OBJ): $(ULTRASONICD_SRC)
	$(CC) $(CFLAGS) -c -o $@ $<


$(LEDD_BIN): $(LEDD_OBJ) $(RUNTIME_OBJ) $(GPIO_CHARDEV_OBJ)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

$(LEDD_OBJ): $(LEDD_SRC)
	$(CC) $(CFLAGS) -c -o $@ $<


$(RESET_BUTTON_BIN): $(RESET_BUTTON_OBJ) $(GPIO_CHARDEV_OBJ)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

$(RESET_BUTTON_OBJ): $(RESET_BUTTON_SRC)
	$(CC) $(CFLAGS) -c -o $@ $<


$(RUNTIME_OBJ): $(RUNTIME_SRC)
	$(CC) $(CFLAGS) -c -o $@ $<

$(TIMER_OBJ): $(TIMER_SRC)
	$(CC) $(CFLAGS) -c -o $@ $<

$(PWM_SYSFS_OBJ): $(PWM_SYSFS_SRC)
	$(CC) $(CFLAGS) -c -o $@ $<

$(GPIO_CHARDEV_OBJ): $(GPIO_CHARDEV_SRC)
	$(CC) $(CFLAGS) -c -o $@ $<


clean:
	rm -rf $(BUILD) $(BIN)

# install
install:
	@./installer.sh install

# uninstall
uninstall:
	@./installer.sh uninstall


.PHONY: all clean install uninstall
