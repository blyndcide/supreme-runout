#pragma once
#include <cstdint>

// A manual launch owns its own press/release cycle. Selecting a title with
// a pedal or holding Start across the transition must never skip its guide.
namespace grid {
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
