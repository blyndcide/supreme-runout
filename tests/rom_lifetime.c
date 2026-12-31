/* Test double for ARM frontend content and remap tests. */
#include "libretro.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static retro_environment_t env;
static retro_video_refresh_t video;
static const unsigned char *retained;
static size_t retained_size;
static bool keep;
static int calls;
static int seen;
void retro_set_environment(retro_environment_t cb) {
    static const struct retro_system_content_info_override hold[] = {{"z64|v64|n64", false, true},
                                                                     {NULL, false, false}};
    env = cb;
    if (getenv("PROBE_RETAIN"))
        assert(cb(RETRO_ENVIRONMENT_SET_CONTENT_INFO_OVERRIDE, (void *)hold));
}
void retro_set_video_refresh(retro_video_refresh_t cb) { video = cb; }
void retro_set_audio_sample(retro_audio_sample_t cb) { (void)cb; }
void retro_set_audio_sample_batch(retro_audio_sample_batch_t cb) { (void)cb; }
void retro_set_input_poll(retro_input_poll_t cb) { (void)cb; }
void retro_set_input_state(retro_input_state_t cb) { (void)cb; }
void retro_set_controller_port_device(unsigned p, unsigned dev) {
    (void)p;
    (void)dev;
}
void retro_get_system_info(struct retro_system_info *i) {
    if (getenv("PROBE_FLYCAST")) {
        *i = (struct retro_system_info){"FlycastLite", "1", "chd|zip", true, true};
        return;
    }
    *i = (struct retro_system_info){"Lifetime Test", "1", "z64|v64|n64", false, false};
}
void retro_get_system_av_info(struct retro_system_av_info *av) {
    *av = (struct retro_system_av_info){{64, 64, 64, 64, 1.0}, {60.0, 44100}};
}
unsigned retro_api_version(void) { return RETRO_API_VERSION; }
void retro_init(void) {}
void retro_deinit(void) {}
bool retro_load_game(const struct retro_game_info *g) {
    const struct retro_game_info_ext *ext = NULL;
    if (getenv("PROBE_FLYCAST")) {
        assert(g && g->path);
        seen++;
        return true;
    }
    assert(g && g->data && g->size == 65536 && !memcmp(g->data, "SR TEST", 7));
    assert(env(RETRO_ENVIRONMENT_GET_GAME_INFO_EXT, &ext) && ext);
    assert(ext->data == g->data && ext->size == g->size);
    keep = ext->persistent_data;
    if (keep) {
        retained = g->data;
        retained_size = g->size;
    }
    seen++;
    printf("TEST-LIFETIME %d\n", (int)keep);
    fflush(stdout);
    return !getenv("PROBE_REJECT");
}
bool retro_load_game_special(unsigned id, const struct retro_game_info *i, size_t n) {
    (void)id;
    (void)i;
    (void)n;
    return false;
}
void retro_unload_game(void) {
    if (keep)
        assert(retained_size == 65536 && retained[65535] == 91 && !memcmp(retained, "SR TEST", 7));
    if (seen && calls)
        puts("TEST-UNLOADED");
    fflush(stdout);
}
void retro_run(void) {
    static unsigned short image[64 * 64];
    if (keep)
        assert(retained[65535] == 91);
    video(image, 64, 64, 128);
    calls++;
}
void retro_reset(void) {}
size_t retro_serialize_size(void) { return 0; }
bool retro_serialize(void *p, size_t n) {
    (void)p;
    (void)n;
    return false;
}
bool retro_unserialize(const void *p, size_t n) {
    (void)p;
    (void)n;
    return false;
}
void retro_cheat_reset(void) {}
void retro_cheat_set(unsigned i, bool b, const char *code) {
    (void)i;
    (void)b;
    (void)code;
}
unsigned retro_get_region(void) { return RETRO_REGION_NTSC; }
void *retro_get_memory_data(unsigned id) {
    (void)id;
    return NULL;
}
size_t retro_get_memory_size(unsigned id) {
    (void)id;
    return 0;
}
