#include <alsa/asoundlib.h>
#include <dirent.h>
#include <fcntl.h>
#include <limits.h>
#include <linux/input.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#ifndef VOL_DIR
#define VOL_DIR "/mnt"
#endif
#define LEVEL VOL_DIR "/volume-level"
static int load_level(void) {
    char buf[5];
    FILE *f=fopen(LEVEL,"r");
    if(!f) return 16;
    size_t n=fread(buf,1,sizeof buf,f);
    int error=ferror(f);
    fclose(f);
    if(error || n==sizeof buf) return 16;
    if(n && buf[n-1]=='\n') n--;
    if(n<1 || n>2) return 16;
    int value=0;
    for(size_t i=0;i<n;i++) {
        if(buf[i]<'0' || buf[i]>'9') return 16;
        value=value*10+buf[i]-'0';
    }
    return value<=31 ? value : 16;
}
static void save_level(int value) {
    char buf[16];
    int len=snprintf(buf,sizeof buf,"%d\n",value);
    int fd=open(LEVEL ".new",O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW,0644);
    if(fd<0){perror("volkeys: open");return;}
    int ok=write(fd,buf,len)==len && fsync(fd)==0;
    if(close(fd)<0 || !ok || rename(LEVEL ".new",LEVEL)<0){
        perror("volkeys: save");unlink(LEVEL ".new");return;
    }
    fd=open(VOL_DIR,O_RDONLY|O_DIRECTORY);
    if(fd>=0){if(fsync(fd)<0)perror("volkeys: sync");close(fd);}
}

static volatile sig_atomic_t g_stop = 0;
static void on_sig(int s) { (void)s; g_stop = 1; }

static int adjust_lineout(int delta, int set_val, int toggle_mute) {
    snd_mixer_t *handle = NULL;
    if (snd_mixer_open(&handle, 0) < 0) return 0;
    if (snd_mixer_attach(handle, "hw:0") < 0 ||
        snd_mixer_selem_register(handle, NULL, NULL) < 0 ||
        snd_mixer_load(handle) < 0) {
        snd_mixer_close(handle);
        return 0;
    }

    int updated = 0;
    for (snd_mixer_elem_t *elem = snd_mixer_first_elem(handle);
         elem; elem = snd_mixer_elem_next(elem)) {
        if (!snd_mixer_selem_is_active(elem)) continue;
        const char *name = snd_mixer_selem_get_name(elem);
        if (!name) continue;

        // Ensure Allwinner 'digital volume' (attenuation register: 0 = 0dB max, 63 = mute) stays at 0
        if (strcmp(name, "digital volume") == 0 && set_val >= 0) {
            snd_mixer_selem_set_playback_volume_all(elem, 0);
            continue;
        }

        // Only adjust 'LINEOUT volume' (0..31, 31 = max)
        if (strcmp(name, "LINEOUT volume") != 0) continue;

        long vmin = 0, vmax = 31, cur = 0;
        snd_mixer_selem_get_playback_volume_range(elem, &vmin, &vmax);
        snd_mixer_selem_get_playback_volume(elem, SND_MIXER_SCHN_FRONT_LEFT, &cur);

        long target = cur;
        if (set_val >= 0) {
            target = set_val;
        } else if (delta != 0) {
            target = cur + delta;
        }
        if (target < vmin) target = vmin;
        if (target > vmax) target = vmax;

        if (set_val >= 0 || delta != 0) {
            if (snd_mixer_selem_set_playback_volume_all(elem, target)<0) continue;
            if (delta && target!=cur) save_level(target);
            if (delta > 0 && snd_mixer_selem_has_playback_switch(elem)) {
                snd_mixer_selem_set_playback_switch_all(elem, 1);
            }
        }
        if (toggle_mute && snd_mixer_selem_has_playback_switch(elem)) {
            int sw = 1;
            snd_mixer_selem_get_playback_switch(elem, SND_MIXER_SCHN_FRONT_LEFT, &sw);
            snd_mixer_selem_set_playback_switch_all(elem, !sw);
        }
        updated = 1;
    }

    snd_mixer_close(handle);
    return updated;
}

// A second reader of the wheel wakes on every steering and pedal event.
// Keep combined devices and older drivers that cannot report key support.
static int volume_input(int fd) {
    enum { BITS = CHAR_BIT * sizeof(unsigned long) };
    unsigned long keys[KEY_MAX / BITS + 1] = {0};
    int n = ioctl(fd, EVIOCGBIT(EV_KEY, sizeof keys), keys);
    if (n <= KEY_VOLUMEUP / CHAR_BIT) return 1;
    const int codes[] = {KEY_VOLUMEDOWN, KEY_VOLUMEUP, KEY_MUTE};
    for (unsigned i = 0; i < sizeof codes / sizeof *codes; ++i)
        if (keys[codes[i] / BITS] & (1UL << (codes[i] % BITS))) return 1;
    return 0;
}

int main(void) {
    signal(SIGTERM, on_sig);
    signal(SIGINT, on_sig);

    adjust_lineout(0, load_level(), 0);

    struct pollfd pfds[16];
    int nfds = 0;

    DIR *d = opendir("/dev/input");
    if (d) {
        struct dirent *de;
        while ((de = readdir(d)) != NULL && nfds < 16) {
            if (strncmp(de->d_name, "event", 5) != 0) continue;
            int fd = openat(dirfd(d), de->d_name, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
            if (fd >= 0) {
                if (!volume_input(fd)) {
                    close(fd);
                    continue;
                }
                pfds[nfds].fd = fd;
                pfds[nfds].events = POLLIN;
                nfds++;
            }
        }
        closedir(d);
    }

    while (!g_stop && nfds > 0) {
        int r = poll(pfds, (nfds_t)nfds, 1000);
        if (r <= 0) continue;
        for (int i = 0; i < nfds; i++) {
            if (pfds[i].revents & (POLLERR | POLLHUP | POLLNVAL)) {
                // A disconnected input otherwise keeps poll() ready forever.
                close(pfds[i].fd);
                --nfds;
                pfds[i] = pfds[nfds];
                --i;
                continue;
            }
            if (!(pfds[i].revents & POLLIN)) continue;
            struct input_event ev;
            while (read(pfds[i].fd, &ev, sizeof(ev)) == (ssize_t)sizeof(ev)) {
                if (ev.type != EV_KEY || ev.value == 0) continue;
                if (ev.code == KEY_VOLUMEUP) {
                    adjust_lineout(+2, -1, 0);
                } else if (ev.code == KEY_VOLUMEDOWN) {
                    adjust_lineout(-2, -1, 0);
                } else if (ev.code == KEY_MUTE) {
                    adjust_lineout(0, -1, 1);
                }
            }
        }
    }

    for (int i = 0; i < nfds; i++) close(pfds[i].fd);
    return 0;
}
