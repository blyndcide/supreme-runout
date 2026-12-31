// Small, headless libretro frontend for offline smoke tests of the shipped ARM builds.
// Hardware renderers stop after load. No synthetic GPU calls or writes to a real card.
#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include <libretro.h>
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <time.h>

static char root[4096], keys[512][160], values[512][256];
static unsigned count, frame, drawn, samples, latency, format, worst_us, slow;
static bool hardware, captured;
static unsigned next_capture = 90;
static unsigned stalls, low, duplicates;
static uint32_t audio_hash, video_hash;
static bool clear_wait(unsigned cmd, void *data) {
    // No frontend queues or waiting audio threads in this probe.
    (void)cmd;
    (void)data;
    return true;
}
static void (*feedback)(bool, unsigned, bool);
static uintptr_t framebuffer(void) { return 0; }
static retro_proc_address_t proc(const char *name) {
    (void)name;
    return NULL;
}
static void logger(enum retro_log_level level, const char *fmt, ...) {
    (void)level;
    (void)fmt;
}
static bool env(unsigned cmd, void *p) {
    switch (cmd) {
    case (3 | 0x800000):
        *(retro_environment_t *)p = clear_wait;
        return true;
    case RETRO_ENVIRONMENT_GET_LOG_INTERFACE:
        ((struct retro_log_callback *)p)->log = logger;
        return true;
    case RETRO_ENVIRONMENT_GET_INPUT_BITMASKS:
        return true;
    case RETRO_ENVIRONMENT_GET_CAN_DUPE:
        *(bool *)p = true;
        return true;
    case RETRO_ENVIRONMENT_GET_AUDIO_VIDEO_ENABLE:
        *(int *)p = 3;
        return true;
    case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:
        *(unsigned *)p = 1;
        return true;
    case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:
        format = *(unsigned *)p;
        return true;
    case RETRO_ENVIRONMENT_SET_AUDIO_BUFFER_STATUS_CALLBACK:
        feedback = p ? ((struct retro_audio_buffer_status_callback *)p)->callback : NULL;
        return true;
    case RETRO_ENVIRONMENT_SET_MINIMUM_AUDIO_LATENCY:
        latency = *(unsigned *)p;
        return true;
    case RETRO_ENVIRONMENT_GET_PREFERRED_HW_RENDER:
        *(unsigned *)p = RETRO_HW_CONTEXT_OPENGLES3;
        return true;
    case RETRO_ENVIRONMENT_SET_HW_RENDER: {
        struct retro_hw_render_callback *hw = p;
        hw->get_current_framebuffer = framebuffer;
        hw->get_proc_address = proc;
        hardware = true;
        return true;
    }
    case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
        *(const char **)p = root;
        return true;
    case RETRO_ENVIRONMENT_GET_VARIABLE: {
        struct retro_variable *v = p;
        v->value = NULL;
        for (unsigned i = count; i; i--)
            if (!strcmp(v->key, keys[i - 1])) {
                v->value = values[i - 1];
                return true;
            }
        return false;
    }
    default:
        return false;
    }
}
static void video(const void *data, unsigned w, unsigned h, size_t pitch) {
    if (!data || data == RETRO_HW_FRAME_BUFFER_VALID) {
        duplicates++;
        return;
    }
    if (w && h && pitch) {
        for (unsigned y = 0; y < h; y += 7)
            video_hash = video_hash * 31 + ((const uint8_t *)data)[y * pitch + (frame % w) * 2];
    }
    drawn++;
    // Frameskip can always land on an exact sampling boundary. Wait for
    // the next actual picture rather than recording a duplicate or nothing.
    if (frame < next_capture || !w || !h || w > 2048 || h > 2048)
        return;
    next_capture = frame + 300;
    captured = true;
    char name[48];
    snprintf(name, sizeof name, "frame-%04u.ppm", frame + 1);
    FILE *f = fopen(name, "wb");
    if (!f)
        return;
    fprintf(f, "P6\n%u %u\n255\n", w, h);
    for (unsigned y = 0; y < h; y++) {
        const uint8_t *line = (const uint8_t *)data + y * pitch;
        for (unsigned x = 0; x < w; x++) {
            bool wide = format == RETRO_PIXEL_FORMAT_XRGB8888;
            bool rgb565 = format == RETRO_PIXEL_FORMAT_RGB565;
            uint32_t c = wide ? ((const uint32_t *)line)[x] : ((const uint16_t *)line)[x];
            fputc(wide ? c >> 16 : (c >> (rgb565 ? 8 : 7)) & 248, f);
            fputc(wide ? c >> 8 : (c >> (rgb565 ? 3 : 2)) & (rgb565 ? 252 : 248), f);
            fputc(wide ? c : c << 3, f);
        }
    }
    fclose(f);
}
static size_t audio(const int16_t *p, size_t n) {
    if (p)
        for (size_t j = 0; j < n; j += 32)
            audio_hash = audio_hash * 31 + (uint16_t)p[2 * j];
    samples += n;
    return n;
}
static void sample(int16_t l, int16_t r) {
    (void)l;
    (void)r;
    samples++;
}
static void poll(void) {}
static int16_t input(unsigned port, unsigned device, unsigned index, unsigned id) {
    if (port)
        return 0;
    bool gas = frame >= 420 && frame % 600 < 540;
    if (device == RETRO_DEVICE_ANALOG) {
        if (!index && !id && frame > 600)
            return frame % 240 < 120 ? -12000 : 12000;
        if (index == 2 && ((id == 13 && gas) || (id == 12 && frame >= 420 && !gas)))
            return 32767;
    }
    if (device != RETRO_DEVICE_JOYPAD)
        return 0;
    unsigned mask = ((frame < 1000 && frame % 200 < 6) << 2) | ((frame > 250 && frame % 120 < 5) << 3) |
                    (gas << 13) | ((frame >= 420 && !gas) << 12) |
                    ((frame > 420 && frame % 90 < 12) << 0);
    if (id == RETRO_DEVICE_ID_JOYPAD_MASK)
        return mask;
    return id < 16 && (mask & (1u << id));
}
static uint64_t now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000000ULL + t.tv_nsec / 1000;
}
int main(int argc, char **argv) {
    if (argc != 5 || !realpath("system", root))
        return 2;
    FILE *f = fopen("options", "r");
    if (!f)
        return 2;
    char line[512];
    while (count < 512 && fgets(line, sizeof line, f))
        if (sscanf(line, "%159s = \"%255[^\"]", keys[count], values[count]) == 2)
            count++;
    fclose(f);
    void *so = dlopen(argv[1], RTLD_NOW);
    if (!so) {
        fprintf(stderr, "%s\n", dlerror());
        return 3;
    }
#define API(sym)                                                                                        \
    __typeof__(&sym) sym = dlsym(so, #sym);                                                             \
    if (!sym)                                                                                           \
    return 3
    API(retro_init);
    API(retro_set_environment);
    API(retro_set_input_poll);
    API(retro_set_input_state);
    API(retro_set_audio_sample);
    API(retro_set_audio_sample_batch);
    API(retro_set_video_refresh);
    API(retro_get_system_info);
    API(retro_load_game);
    API(retro_run);
    API(retro_unload_game);
    API(retro_deinit);
    retro_set_environment(env);
    retro_set_input_poll(poll);
    retro_set_input_state(input);
    retro_set_audio_sample(sample);
    retro_set_audio_sample_batch(audio);
    retro_set_video_refresh(video);
    struct retro_system_info info = {0};
    retro_get_system_info(&info);
    retro_init();
    struct retro_game_info game = {argv[2], NULL, 0, NULL};
    if (!info.need_fullpath && strstr(argv[1], "mupen64plus_next")) {
        f = fopen(argv[2], "rb");
        if (!f || fseek(f, 0, SEEK_END) || ftell(f) <= 0)
            return 4;
        game.size = ftell(f);
        game.data = mmap(NULL, game.size, PROT_READ | PROT_WRITE, MAP_PRIVATE, fileno(f), 0);
        fclose(f);
        if (game.data == MAP_FAILED)
            return 4;
    }
    if (!retro_load_game(&game))
        return 5;
    unsigned limit = hardware ? 0 : atoi(argv[3]);
    // Reproducible *synthetic* storage stalls. Keep host timings out of
    // frontend feedback so differences in QEMU speed cannot change input.
    unsigned stall_ms = atoi(argv[4]), debt = 0;
    uint64_t first = now();
    for (frame = 0; frame < limit; frame++) {
        if (stall_ms && frame % 360 == 180) {
            usleep(stall_ms * 1000);
            debt += stall_ms;
            stalls++;
        }
        unsigned budget = latency ? latency : 96;
        unsigned fill = (debt >= budget ? 0 : 70 * (budget - debt) / budget);
        if (feedback)
            feedback(true, fill, fill < 15);
        if (fill < 33)
            low++;
        debt = debt > 3 ? debt - 3 : 0;
        captured = false;
        uint64_t before = now();
        retro_run();
        unsigned us = now() - before;
        if (!captured) {
            if (us > worst_us)
                worst_us = us;
            if (us > 16667)
                slow++;
        }
    }
    struct rusage ru;
    getrusage(RUSAGE_SELF, &ru);
    printf("RUNOUT %u %u %u %ld %u %u %u %d %u %u %u %08x %08x %llu\n", frame, drawn, samples,
           ru.ru_maxrss, latency, worst_us, slow, hardware, stalls, low, duplicates, audio_hash,
           video_hash, (unsigned long long)(now() - first));
    fflush(stdout);
    if (limit || strstr(argv[1], "ppsspp")) {
        retro_unload_game();
        retro_deinit();
    }
    // For hardware-only loads no graphics context was constructed. No
    // calls into a missing renderer on teardown.
    if (game.data)
        munmap((void *)game.data, game.size);
    return 0;
}
