// SPDX-License-Identifier: GPL-3.0-or-later
// Make the brightness keys work. Watches the keyboards for brightness up and
// down and changes the brightness. Keyboards that are plugged in later
// are picked up within a couple of seconds.
//
// usage: feral-keys            watch /dev/input
//        feral-keys FILE...    test: read raw input events from these files
#include <dirent.h>
#include <fcntl.h>
#include <linux/input.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#define MAX_DEVS 32
#define BITS(n) (((n) + 7) / 8)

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

// one step up or down, done here so a key press is instant. Same rules as
// the brightness command: never 0, and nothing is written when nothing changes
static void step(int dir)
{
    char bl[300], path[330];
    const char *env = getenv("BL"), *save = getenv("SAVE");

    if (env) {
        snprintf(bl, sizeof bl, "%s", env);
    } else {
        DIR *d = opendir("/sys/class/backlight");
        struct dirent *e;
        bl[0] = 0;
        while (d && (e = readdir(d)))
            if (e->d_name[0] != '.') {
                snprintf(bl, sizeof bl, "/sys/class/backlight/%s", e->d_name);
                break;
            }
        if (d)
            closedir(d);
    }
    if (!bl[0])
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
    FILE *f = fopen(path, "w");
    if (!f)
        return;
    fprintf(f, "%d\n", new);
    fclose(f);
    f = fopen(save ? save : "/etc/feral-brightness", "w");
    if (f) {
        fprintf(f, "%d\n", new);
        fclose(f);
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

static int wants(int fd)
{
    return has_key(fd, KEY_BRIGHTNESSUP) && has_key(fd, KEY_BRIGHTNESSDOWN);
}

// 1 = keep reading, 0 = this device is gone
static int handle(int fd)
{
    struct input_event ev;
    ssize_t n = read(fd, &ev, sizeof ev);
    if (n != (ssize_t)sizeof ev)
        return 0;
    // 1 is a press, 2 is the key repeating while held
    if (ev.type == EV_KEY && ev.value >= 1) {
        if (ev.code == KEY_BRIGHTNESSUP)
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
