#pragma once
#include <cerrno>
#include <string>
#include <cstdint>
#include <fcntl.h>
#include <random>
#include <unistd.h>

namespace demo {
constexpr uint32_t idleMs = 60 * 1000;
constexpr const char* marker = "/mnt/demo-enabled";

inline bool save(bool enabled, const char* path = marker) {
    // Presence is the entire setting. No periodic writes during demos.
    if (enabled) {
        int fd = open(path, O_WRONLY | O_CREAT | O_NOFOLLOW, 0644);
        if (fd < 0) return false;
        close(fd);
    } else if (unlink(path) && errno != ENOENT) return false;
    sync();
    return true;
}

inline bool due(bool enabled, uint32_t now, uint32_t last) {
    return enabled && now - last >= idleMs;
}

// Reservoir sampling skips system entries and the previous demo if possible.
template<class List>
int choose(const List& games, const std::string& last, unsigned seed) {
    std::minstd_rand rng(seed);
    int pick = -1, fallback = -1, count = 0;
    for (size_t i = 0; i < games.size(); ++i) {
        if (games[i].rom.empty()) continue;
        if (games[i].rom == last) { fallback = int(i); continue; }
        if (std::uniform_int_distribution<int>(1, ++count)(rng) == 1) pick = int(i);
    }
    return pick < 0 ? fallback : pick;
}
}
