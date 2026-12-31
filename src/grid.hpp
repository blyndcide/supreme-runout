#pragma once
#include <cstdint>

// A manual launch owns its own press/release cycle. Selecting a title with
// a pedal or holding Start across the transition must never skip its guide.
namespace grid {
// A turn belongs to the current group. Require the wheel to cross
// center before it can move the selection in another group.
struct Wheel {
    int direction = 0;
    bool latched = false;
    uint32_t next = 0;

    void stop() {
        latched = latched || direction != 0;
        direction = 0;
    }
    int move(int value, int count, uint32_t now) {
        if (value > -8500 && value < 8500) {
            direction = 0;
            latched = false;
            return 0;
        }
        int d = value > 14500 ? 1 : value < -14500 ? -1 : 0;
        if (!d || latched || direction == d) return 0;
        if (count <= 1) {
            latched = true;
            return 0;
        }
        direction = d;
        next = now + 400;
        return d;
    }
    int repeat(uint32_t now) {
        if (!direction || int32_t(now - next) < 0) return 0;
        next = now + 155;
        return direction;
    }
};

enum Command { None, Confirm, Cancel, TakeOver, Release, BackRelease };
enum Result { Waiting, Play, Browse, Demo };
struct Gate {
    bool automatic, armed, backArmed;
    bool confirming = false, cancelling = false;
    static constexpr uint32_t previewMs = 5000;
    Result tick(Command action, uint32_t elapsed) {
        if (automatic) {
            if (action == TakeOver || action == Confirm || action == Cancel) {
                automatic = false;
                return Play;
            }
            return elapsed >= previewMs ? Demo : Waiting;
        }
        if (action == Release) {
            armed = true;
            if (confirming) return Play;
        } else if (action == BackRelease) {
            backArmed = true;
            if (cancelling) return Browse;
        } else if (action == Confirm && armed && !cancelling)
            confirming = true;
        else if (action == Cancel && backArmed && !confirming)
            cancelling = true;
        return Waiting;
    }
};
} // namespace grid
