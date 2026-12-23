#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
// Only automatic launches have a supervisor. A separate non-grabbing evdev
// reader lets RetroArch receive the same first press that cancels rotation.
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

enum { ROTATE = 11, GAME_MS = 10 * 60 * 1000, GEAR_INIT_MS = 2000, DEVICES = 16 };
struct axis { int rest, threshold; };

static int64_t now_ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

static int activity(const struct input_event *e, struct axis *axes, int64_t elapsed) {
    if (e->type == EV_SYN) return e->code == SYN_DROPPED;
    if (e->type == EV_KEY) {
        // volkeys handles audio independently of player takeover.
        if (e->code == KEY_VOLUMEUP || e->code == KEY_VOLUMEDOWN || e->code == KEY_MUTE) return 0;
        return e->value != 0;
    }
    if (e->type != EV_ABS || e->code >= ABS_CNT) return 0;
    if (e->code == ABS_HAT0X) {
        // The cabinet reports the resting gear as the game opens. Learn
        // that position without suppressing buttons, steering or pedals.
        if (elapsed < GEAR_INIT_MS) axes[ABS_HAT0X].rest = e->value;
        return e->value != axes[ABS_HAT0X].rest;
    }
    if (e->code > ABS_HAT0X && e->code <= ABS_HAT3Y) return 1;
    const struct axis *a = &axes[e->code];
    int64_t delta = (int64_t)e->value - a->rest;
    return a->threshold && (delta >= a->threshold || delta <= -a->threshold);
}

// Sample the wheel and pedals at rest. Ignore small ADC fluctuations, but
// compare against the original position so even a slow turn registers.
static int inputs(struct pollfd *fds, struct axis *axes) {
    DIR *dir = opendir("/dev/input");
    if (!dir) return 0;
    int n = 0, controller = 0;
    struct dirent *entry;
    while (n < DEVICES && (entry = readdir(dir))) {
        if (strncmp(entry->d_name, "event", 5)) continue;
        int fd = openat(dirfd(dir), entry->d_name, O_RDONLY | O_CLOEXEC | O_NONBLOCK);
        if (fd < 0) continue;
        char name[128] = {0};
        ioctl(fd, EVIOCGNAME(sizeof(name)-1), name);
        if (!strcmp(name, "bte_controller")) {
            controller = 1;
            for (unsigned i = 0; i <= ABS_HAT0X; ++i) {
                struct input_absinfo info;
                if (ioctl(fd, EVIOCGABS(i), &info) || info.maximum <= info.minimum) continue;
                axes[i].rest = info.value;
                axes[i].threshold = 1 + (info.maximum - info.minimum) / 24;
            }
        } else if (!strstr(name, "bte-key") && !strcasestr(name, "keyboard")) {
            close(fd);
            continue;
        }
        fds[n++] = (struct pollfd){.fd=fd, .events=POLLIN};
    }
    closedir(dir);
    // Never time out a session if we cannot observe the cabinet controls.
    return controller ? n : 0;
}

// Keep an open reference to this launch. A finished game may still be a
// zombie until the frontend gets to wait for it. Never time out a later PID.
static int running(int statfd) {
    char buf[256];
    ssize_t len = pread(statfd, buf, sizeof(buf)-1, 0);
    if (len <= 0) return 0;
    buf[len] = 0;
    const char *end = strrchr(buf, ')');
    return end && end[1]==' ' && end[2] && end[2]!='Z' && end[2]!='X';
}

static int watch(int statfd, struct pollfd *fds, int n, struct axis *axes, int duration) {
    int64_t start = now_ms(), deadline = start + duration;
    int64_t check = 0;
    for (;;) {
        int64_t now = now_ms();
        if (now >= check) {
            if (!running(statfd)) return 0;
            check = now + 1000;
        }
        int64_t left = deadline - now;
        int ready = poll(fds, n, left > 1000 ? 1000 : left > 0 ? (int)left : 0);
        if (ready < 0 && errno == EINTR) continue;
        if (ready < 0) return 0;
        // Drain input queued at the deadline before requesting a rotation.
        if (!ready && left <= 0) return running(statfd) ? ROTATE : 0;
        for (int i = 0; i < n; ++i) {
            if (!fds[i].revents) continue;
            struct input_event events[32];
            ssize_t len = read(fds[i].fd, events, sizeof(events));
            if (len <= 0) return 0; // disconnected or unreadable
            int64_t elapsed = now_ms() - start;
            for (size_t j = 0; j < (size_t)len / sizeof(*events); ++j)
                if (activity(&events[j], axes, elapsed)) return 0;
        }
    }
}

int main(int argc, char **argv) {
    if (argc != 2 || !*argv[1] || argv[1][strspn(argv[1], "0123456789")]) return 2;
    char path[64];
    if (snprintf(path, sizeof(path), "/proc/%s/stat", argv[1]) >= (int)sizeof(path)) return 2;
    int statfd = open(path, O_RDONLY | O_CLOEXEC);
    if (statfd < 0) return 0;
    struct pollfd fds[DEVICES];
    struct axis axes[ABS_CNT] = {{0}};
    int n = inputs(fds, axes);
    if (!n) { fputs("Demo: cabinet input unavailable\n", stderr); return 0; }
    return watch(statfd, fds, n, axes, GAME_MS);
}
