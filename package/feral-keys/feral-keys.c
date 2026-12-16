// SPDX-License-Identifier: GPL-3.0-or-later
// Make the brightness keys work. Watches the keyboards for brightness up and
// down and changes the brightness. Keyboards that are plugged in later
// are picked up within a couple of seconds.
// It also wakes the screen after "brightness off": any key puts the level back.
// Holding space runs spacebar-heating until it is let go.
//
// usage: feral-keys            watch /dev/input
//        feral-keys FILE...    test: read raw input events from these files
#include <dirent.h>
#include <fcntl.h>
#include <linux/input.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <unistd.h>

#define MAX_DEVS 32
#define BITS(n) (((n) + 7) / 8)
// how long space is held before the heating starts, long enough that typing never does it
#define HOLD_MS 3000

static int read_int(const char *path)
{
    FILE *f = fopen(path, "r");
    int v = -1;
    if (f) {
        if (fscanf(f, "%d", &v) != 1)
            v = -1;
        fclose(f);
    }
    return v;
}

// the backlight directory, 0 if there is none
static int find_bl(char *bl, size_t n)
{
    const char *env = getenv("BL");

    if (env) {
        snprintf(bl, n, "%s", env);
        return bl[0] != 0;
    }
    DIR *d = opendir("/sys/class/backlight");
    struct dirent *e;
    bl[0] = 0;
    while (d && (e = readdir(d)))
        if (e->d_name[0] != '.') {
            snprintf(bl, n, "/sys/class/backlight/%s", e->d_name);
            break;
        }
    if (d)
        closedir(d);
    return bl[0] != 0;
}

static void put_int(const char *path, int v)
{
    FILE *f = fopen(path, "w");
    if (f) {
        fprintf(f, "%d\n", v);
        fclose(f);
    }
}

// one step up or down, done here so a key press is instant. Same rules as
// the brightness command: never 0, and nothing is written when nothing changes
static void step(int dir)
{
    char bl[300], path[330];
    const char *save = getenv("SAVE");

    if (!find_bl(bl, sizeof bl))
        return;
    snprintf(path, sizeof path, "%s/max_brightness", bl);
    int max = read_int(path);
    snprintf(path, sizeof path, "%s/brightness", bl);
    int now = read_int(path);
    if (max < 1 || now < 0)
        return;
    int new = now + dir;
    if (new < 1)
        new = 1;
    if (new > max)
        new = max;
    if (new == now)
        return;
    put_int(path, new);
    put_int(save ? save : "/etc/feral-brightness", new);
}

// (Who wakes the screen: see the comment in the brightness command.)
// "brightness off" leaves the level to put back in a small file. While that file exists,
// any key turns the screen back on at that level. (When the screensaver turned the light
// off there is no file: the screensaver wakes the screen itself.)
// Returns 1 if that is what this key did.
static int wake(void)
{
    char bl[300], path[330];
    const char *file = getenv("OFF");

    if (!file)
        file = "/run/feral/screen-off";
    int v = read_int(file);
    if (v < 0)
        return 0;
    unlink(file);
    if (!find_bl(bl, sizeof bl))
        return 1;
    snprintf(path, sizeof path, "%s/brightness", bl);
    if (read_int(path) != 0)
        return 0;	// somebody already turned it back up
    if (v < 1) {
        char m[330];
        snprintf(m, sizeof m, "%s/max_brightness", bl);
        v = read_int(m);
    }
    if (v >= 1)
        put_int(path, v);
    return 1;
}

static pid_t heater;            // 0 when not heating
static int space_fd = -1;       // the device space is held on, -1 if it is not
static struct timeval space_at; // when it went down

static void heat_stop(void)
{
    if (heater > 0) {
        kill(heater, SIGTERM);
        waitpid(heater, NULL, 0);
        heater = 0;
    }
}

static void heat_start(void)
{
    if (heater > 0 && waitpid(heater, NULL, WNOHANG) == 0)
        return; // already running
    heater = fork();
    if (heater == 0) {
        execlp("spacebar-heating", "spacebar-heating", (char *)NULL);
        _exit(127);
    }
}

// value: 0 let go, 1 pressed, 2 repeating while held
static void space(int fd, const struct input_event *ev)
{
    if (ev->value == 1) {
        space_fd = fd;
        space_at = ev->time;
    } else if (ev->value == 0) {
        space_fd = -1;
        heat_stop();
    } else if (fd == space_fd) {
        long ms = (ev->time.tv_sec - space_at.tv_sec) * 1000 +
                  (ev->time.tv_usec - space_at.tv_usec) / 1000;
        if (ms >= HOLD_MS)
            heat_start();
    }
}

static int has_key(int fd, int code)
{
    unsigned char keys[BITS(KEY_MAX + 1)];
    memset(keys, 0, sizeof keys);
    if (ioctl(fd, EVIOCGBIT(EV_KEY, sizeof keys), keys) < 0)
        return 0;
    return keys[code / 8] & (1 << (code % 8));
}

// The A06 keyboard is several input devices: "Consumer Control" has the Fn brightness keys,
// "Keyboard" has the letters, and the gamepad and trackball are separate again. Watching only
// the first one is why waking on a letter key once failed. Do not narrow this back down.
// Watch the keys that change the brightness, and any real keyboard, so a key press can wake the
// screen. A keyboard can show up as more than one device: the Fn brightness keys may come from
// one and the letters from another, and the wake has to hear both. A mouse has no letters.
static int wants(int fd)
{
    return (has_key(fd, KEY_BRIGHTNESSUP) && has_key(fd, KEY_BRIGHTNESSDOWN)) || has_key(fd, KEY_A);
}

// 1 = keep reading, 0 = this device is gone
static int handle(int fd)
{
    struct input_event ev;
    ssize_t n = read(fd, &ev, sizeof ev);
    if (n != (ssize_t)sizeof ev) {
        // a keyboard unplugged with space down never says it was let go
        if (fd == space_fd) {
            space_fd = -1;
            heat_stop();
        }
        return 0;
    }
    if (ev.type == EV_KEY && ev.code == KEY_SPACE)
        space(fd, &ev);
    // 1 is a press, 2 is the key repeating while held
    if (ev.type == EV_KEY && ev.value >= 1) {
        if (wake())
            ;
        else if (ev.code == KEY_BRIGHTNESSUP)
            step(1);
        else if (ev.code == KEY_BRIGHTNESSDOWN)
            step(-1);
    }
    return 1;
}

static int test(int argc, char **argv)
{
    for (int i = 1; i < argc; i++) {
        int fd = open(argv[i], O_RDONLY);
        if (fd < 0) {
            perror(argv[i]);
            return 1;
        }
        while (handle(fd))
            ;
        close(fd);
    }
    return 0;
}

int main(int argc, char **argv)
{
    if (argc > 1)
        return test(argc, argv);

    int fds[MAX_DEVS];
    char names[MAX_DEVS][280];
    int count = 0;

    for (;;) {
        // look for keyboards we are not watching yet
        DIR *dir = opendir("/dev/input");
        struct dirent *e;
        while (dir && (e = readdir(dir)) && count < MAX_DEVS) {
            if (strncmp(e->d_name, "event", 5))
                continue;
            char path[280];
            snprintf(path, sizeof path, "/dev/input/%s", e->d_name);
            int known = 0;
            for (int i = 0; i < count; i++)
                known |= !strcmp(names[i], path);
            if (known)
                continue;
            int fd = open(path, O_RDONLY);
            if (fd < 0)
                continue;
            if (!wants(fd)) {
                close(fd);
                continue;
            }
            fds[count] = fd;
            strcpy(names[count], path);
            count++;
        }
        if (dir)
            closedir(dir);

        struct pollfd pfd[MAX_DEVS];
        for (int i = 0; i < count; i++) {
            pfd[i].fd = fds[i];
            pfd[i].events = POLLIN;
        }
        // nothing to watch yet is fine, wait and look again
        int ready = poll(pfd, count, 2000);
        for (int i = count - 1; ready > 0 && i >= 0; i--) {
            if (!(pfd[i].revents & (POLLIN | POLLERR | POLLHUP)))
                continue;
            if (!handle(fds[i])) {
                close(fds[i]);
                fds[i] = fds[count - 1];
                strcpy(names[i], names[count - 1]);
                count--;
            }
        }
    }
}
