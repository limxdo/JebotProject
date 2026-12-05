#include "../include/gpio_chardev.h"
#include "../include/logger.h"

#include <signal.h>
#include <errno.h>
#include <unistd.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

#define RESET_BUTTON_GPIO 26

bool running = true;
gpio_chip_t chip0;

void handler(int signum) {
    running = false;
}

void reset_button_callback(int gpio, int level, void *userdata) {
    log_info("button pressed\n");

    /* Stop the services first so they can write their state files and such */
    system("systemctl stop jebot.service >/dev/null 2>&1");
    system("systemctl stop jebot-sttd.service >/dev/null 2>&1");
    system("systemctl stop jebot-powerd.service >/dev/null 2>&1");
    system("systemctl stop jebot-ledd.service >/dev/null 2>&1");
    system("systemctl stop jebot-ultrasonicd.service >/dev/null 2>&1");
    system("systemctl stop jebot-motord.service >/dev/null 2>&1");

    /* Delete the state files that were written */
    system("[ -d /var/lib/jebot ] && rm -rf /var/lib/jebot/* >/dev/null 2>&1");

    /* Start the services again so they return to their default state */
    system("systemctl start jebot.service >/dev/null 2>&1");
    system("systemctl start jebot-sttd.service >/dev/null 2>&1");
    system("systemctl start jebot-powerd.service >/dev/null 2>&1");
    system("systemctl start jebot-ledd.service >/dev/null 2>&1");
    system("systemctl start jebot-ultrasonicd.service >/dev/null 2>&1");
    system("systemctl start jebot-motord.service >/dev/null 2>&1");

    log_print("\n");
}

int main(void) {

    signal(SIGINT, handler);
    signal(SIGTERM, handler);

    int exit_status = 0;

    int gpio_chip_open_ret = -1;

    if ((gpio_chip_open_ret = gpio_chip_open(&chip0, 0, "reset-button")) < 0) {
        log_fatal("gpio_chip_open: %s\n", strerror(errno));
        exit_status = 1;
        goto exit;
    }

    if (gpio_claim_event(&chip0, RESET_BUTTON_GPIO, GPIOEVENT_REQUEST_RISING_EDGE, GPIOHANDLE_REQUEST_BIAS_PULL_DOWN, reset_button_callback, NULL) < 0) {
        log_fatal("gpio_claim_event : %s\n", strerror(errno));
        exit_status = 1;
        goto exit;
    }

    while (running) {
        sleep(1);
    }

exit:

    if (gpio_chip_open_ret >= 0)
        gpio_chip_close(&chip0);

    return exit_status;
}
