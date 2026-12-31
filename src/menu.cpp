#include "catalog.hpp"
#include "demo.hpp"
#include <SDL2/SDL.h>
#include <cmath>
extern "C" {
int TTF_Init();
void TTF_Quit();
void *TTF_OpenFont(const char *, int);
void TTF_CloseFont(void *);
SDL_Surface *TTF_RenderUTF8_Blended(void *, const char *, SDL_Color);
SDL_Surface *IMG_Load(const char *);
}
static SDL_Surface *page;
void box(int x, int y, int w, int h, unsigned rgb) {
    SDL_Rect r{x, y, w, h};
    SDL_FillRect(page, &r, 0xff000000 | rgb);
}
SDL_Rect picture(SDL_Surface *src, int cx, int cy, int mw, int mh, bool shrink = false) {
    if (!src) return {};
    double scale = min(double(mw) / src->w, double(mh) / src->h);
    if (shrink) scale = min(scale, 1.0);
    int w = max(1, int(scale * src->w)), h = max(1, int(scale * src->h));
    SDL_Rect r{cx - w / 2, cy - h / 2, w, h};
    SDL_BlitScaled(src, nullptr, page, &r);
    SDL_FreeSurface(src);
    return r;
}
// Use the existing menu surface. Nothing stays resident during gameplay.
static void disc(int x, int y, int radius, unsigned color) {
    int w = radius;
    for (int dy = 0; dy <= radius; ++dy) {
        while (w * w + dy * dy > radius * radius) --w;
        box(x - w, y + dy, 2 * w + 1, 1, color);
        if (dy) box(x - w, y - dy, 2 * w + 1, 1, color);
    }
}
#include "controls.hpp"
#include "grid.hpp"
#include <sys/statvfs.h>
#include "racer.hpp"
// A moving wheel or pedal can send small changes even with nobody playing.
static bool activity(const SDL_Event &e) {
    static int baseline[6] = {};
    if (e.type == SDL_JOYAXISMOTION) {
        unsigned axis = e.jaxis.axis;
        if (axis != 0 && axis != 2 && axis != 5) return false;
        if (abs(int(e.jaxis.value) - baseline[axis]) < 2600) return false;
        baseline[axis] = e.jaxis.value;
        return true;
    }
    return e.type == SDL_JOYBUTTONDOWN || e.type == SDL_JOYBUTTONUP || e.type == SDL_JOYHATMOTION ||
           e.type == SDL_KEYDOWN || e.type == SDL_KEYUP || e.type == SDL_MOUSEBUTTONDOWN;
}
static grid::Command command(const SDL_Event &e) {
    using namespace grid;
    if (e.type == SDL_JOYBUTTONUP || e.type == SDL_JOYBUTTONDOWN) {
        bool down = e.type == SDL_JOYBUTTONDOWN;
        if (e.jbutton.button == 7) return down ? Confirm : Release;
        if (e.jbutton.button == 4) return down ? Cancel : BackRelease;
    }
    if (e.type == SDL_KEYUP || e.type == SDL_KEYDOWN) {
        bool down = e.type == SDL_KEYDOWN;
        if (e.key.repeat) return None;
        switch (e.key.keysym.sym) {
        case SDLK_RETURN:
            return down ? Confirm : Release;
        case SDLK_ESCAPE:
            return down ? Cancel : BackRelease;
        case SDLK_VOLUMEUP:
        case SDLK_VOLUMEDOWN:
        case SDLK_MUTE:
        case SDLK_AUDIOMUTE:
            return None;
        }
    }
    if (e.type == SDL_MOUSEBUTTONDOWN || e.type == SDL_MOUSEBUTTONUP) {
        bool down = e.type == SDL_MOUSEBUTTONDOWN;
        return e.button.x < 640 ? (down ? Cancel : BackRelease) : (down ? Confirm : Release);
    }
    return activity(e) ? TakeOver : None;
}
static grid::Result waitForDriver(SDL_Renderer *renderer, SDL_Texture *tex, SDL_Joystick *stick,
                                  bool automatic) {
    using namespace grid;
    SDL_PumpEvents();
    // Drop queued manual selection events, including presses during decoding.
    // A player who touches a demo while it is decoding should still take over.
    if (!automatic) {
        SDL_Event e;
        while (SDL_PollEvent(&e)) {
            if (e.type == SDL_QUIT) return Browse;
            activity(e);
        }
    }
    const Uint8 *keys = SDL_GetKeyboardState(nullptr);
    Gate gate{automatic, !(keys[SDL_SCANCODE_RETURN] || (stick && SDL_JoystickGetButton(stick, 7))),
              !(keys[SDL_SCANCODE_ESCAPE] || (stick && SDL_JoystickGetButton(stick, 4)))};
    Uint32 began = SDL_GetTicks();
    int last = -1;
    for (;;) {
        Uint32 elapsed = SDL_GetTicks() - began;
        int frame = int(elapsed / 100);
        if (frame != last) {
            if (!shortcuts(tex, frame) || SDL_RenderCopy(renderer, tex, nullptr, nullptr)) return Browse;
            SDL_RenderPresent(renderer);
            last = frame;
        }
        SDL_Event e;
        if (SDL_WaitEventTimeout(&e, 16)) {
            if (e.type == SDL_QUIT) return Browse;
            if (e.type == SDL_JOYDEVICEREMOVED && !automatic) return Browse;
            auto result = gate.tick(command(e), elapsed);
            if (result != Waiting) return result;
        } else {
            auto result = gate.tick(None, elapsed);
            if (result != Waiting) return result;
        }
    }
}
static void checkInputs(SDL_Renderer *r, SDL_Texture *tex, SDL_Joystick *stick) {
    Panel last;
    bool first = true, holding = false;
    Uint32 began = 0, lastUsed = SDL_GetTicks();
    for (;;) {
        SDL_Event e;
        while (SDL_PollEvent(&e)) {
            if (e.type == SDL_QUIT || e.type == SDL_JOYDEVICEREMOVED ||
                (e.type == SDL_KEYDOWN && e.key.keysym.sym == SDLK_ESCAPE))
                return;
            if (activity(e)) lastUsed = SDL_GetTicks();
        }
        auto live = Panel::read(stick);
        if (first || !(live == last)) {
            meters(live);
            if (SDL_UpdateTexture(tex, nullptr, page->pixels, page->pitch) < 0 ||
                SDL_RenderCopy(r, tex, nullptr, nullptr) < 0)
                return;
            SDL_RenderPresent(r);
            last = live;
            first = false;
        }
        if (live.buttons & (1 << 4)) {
            if (!holding) {
                holding = true;
                began = SDL_GetTicks();
            }
            if (SDL_GetTicks() - began >= 750) return;
        } else
            holding = false;
        if (SDL_GetTicks() - lastUsed >= 60000) return;
        SDL_Delay(25);
    }
}
int main(int argc, char **argv) {
    string mode = argc > 1 ? argv[1] : "";
    string root = argc > 2 ? argv[2] : "/mnt/roms";
    catalog(root);
    if (mode == "--list") return listing();
    string last;
    getline(ifstream("/run/openroad-last"), last);
    for (size_t i = 0; i < games.size(); i++)
        if ((games[i].rom.empty() ? games[i].core : games[i].rom) == last) selectGame(i);
    if (argc > 3 &&
        (mode == "--preview" || mode == "--test" || mode == "--guide-preview" || mode == "--attract-preview"))
        selectGame(atoi(argv[3]));
    bool preview = mode == "--inputs-preview" || mode == "--preview" || mode == "--loading-preview" ||
                   mode == "--guide-preview" || mode == "--attract-preview" || mode == "--boot-preview",
         test = mode == "--test";
    SDL_Window *window = nullptr;
    SDL_Renderer *renderer = nullptr;
    SDL_Texture *tex = nullptr;
    SDL_Joystick *stick = nullptr;
    if (!preview && !test) {
        if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_JOYSTICK) < 0) {
            cerr << SDL_GetError();
            return 2;
        }
        SDL_ShowCursor(SDL_DISABLE);
        window = SDL_CreateWindow("Supreme Runout", 0, 0, 1280, 1024, SDL_WINDOW_FULLSCREEN_DESKTOP);
        if (window) {
            SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, "linear");
            renderer = SDL_CreateRenderer(window, -1, SDL_RENDERER_ACCELERATED | SDL_RENDERER_PRESENTVSYNC);
            if (!renderer) renderer = SDL_CreateRenderer(window, -1, 0);
        }
        if (renderer)
            tex =
                SDL_CreateTexture(renderer, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, 1280, 1024);
        if (!tex) {
            cerr << SDL_GetError();
            return 2;
        }
        if (SDL_NumJoysticks() > 0) stick = SDL_JoystickOpen(0);
        SDL_JoystickEventState(SDL_ENABLE);
    }
    if (TTF_Init() != 0) return 2;
    page = SDL_CreateRGBSurface(0, 1280, 1024, 32, 0xff0000, 0xff00, 0xff, 0xff000000);
    auto font = TTF_OpenFont("menu.ttf", 21);
    if (!font || !page) {
        cerr << SDL_GetError();
        return 2;
    }
    fonts[21] = font;
    auto &selected = games[groups[current].index()];
    if (mode == "--inputs-preview") {
        meters({{5231, 16000, -32768}, SDL_HAT_LEFT, 2, true});
        return SDL_SaveBMP(page, "inputs.bmp") != 0;
    }
    if (mode == "--boot-preview") {
        splash();
        return SDL_SaveBMP(page, "boot.bmp") != 0;
    }
    if (mode == "--loading-preview" || mode == "--guide-preview" || mode == "--attract-preview") {
        const auto guide = controls::lookup(selected, root, controls::data("controls.json"));
        howto(selected, guide, mode == "--attract-preview");
        shortcuts(nullptr, mode == "--loading-preview" && argc > 3 ? atoi(argv[3]) / 100 : 0);
        return SDL_SaveBMP(page, "loading.bmp") != 0;
    }
    SDL_Texture *previous = nullptr;
    bool showing = false, transition = false;
    Uint32 transitionStart = 0;
    if (!preview && !test) {
        SDL_RendererInfo info{};
        if (!SDL_GetRendererInfo(renderer, &info) && (info.flags & SDL_RENDERER_ACCELERATED))
            previous =
                SDL_CreateTexture(renderer, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, 1280, 1024);
        if (last.empty() && mode != "--rotate") {
            splash();
            if (!SDL_UpdateTexture(tex, nullptr, page->pixels, page->pitch)) {
                Uint32 now = SDL_GetTicks();
                do {
                    int t = min(256, int(SDL_GetTicks() - now) * 256 / 650);
                    SDL_Rect dest{0, 0, 1280, 1024};
                    int d = (256 - t) * (256 - t) / 1200;
                    dest.x = -d;
                    dest.y = -d * 4 / 5;
                    dest.w += 2 * d;
                    dest.h += d * 8 / 5;
                    SDL_RenderCopy(renderer, tex, nullptr, &dest);
                    SDL_RenderPresent(renderer);
                    if (!(info.flags & SDL_RENDERER_PRESENTVSYNC)) SDL_Delay(16);
                } while (SDL_GetTicks() - now < 680);
                showing = true;
            }
        }
    }
    bool enabled = access(demo::marker, F_OK) == 0;
    auto pick = [&]() { return demo::choose(games, last, SDL_GetPerformanceCounter() ^ getpid()); };
    int automatic = enabled && mode == "--rotate" ? pick() : -1;
    // SDL sends current pedal and hat positions when opening the joystick.
    // Prime the baseline before watching for takeover on a direct rotation.
    if (automatic >= 0) {
        SDL_Event initial;
        while (SDL_PollEvent(&initial)) activity(initial);
    }
    // The cabinet exposes shifter up/down as hat 0 left/right.
    int hat = SDL_HAT_CENTERED;
    if (stick) {
        SDL_JoystickUpdate();
        hat = SDL_JoystickGetHat(stick, 0);
    }
    int shown = groups[current].index();
    bool gasReady = !stick || SDL_JoystickGetAxis(stick, 5) <= 0;
    for (;;) {
        bool dirty = true, go = false;
        int dir = 0;
        Uint32 next = 0, start = SDL_GetTicks(), idle = start;
        while (!go && automatic < 0) {
            if (dirty) {
                draw(enabled, root);
                dirty = false;
                if (preview) return SDL_SaveBMP(page, "preview.bmp") != 0;
                if (test) {
                    step(1);
                    step(-1);
                    break;
                }
                transition = previous && showing;
                if (transition) swap(tex, previous);
                if (SDL_UpdateTexture(tex, nullptr, page->pixels, page->pitch) < 0) return 2;
                shown = groups[current].index();
                transitionStart = idle = SDL_GetTicks();
                showing = true;
                if (!transition) {
                    if (SDL_RenderCopy(renderer, tex, nullptr, nullptr) < 0) return 2;
                    SDL_RenderPresent(renderer);
                }
            }
            if (transition) {
                int alpha = min(255, int(SDL_GetTicks() - transitionStart) * 255 / 125 + 55);
                SDL_RenderCopy(renderer, previous, nullptr, nullptr);
                SDL_SetTextureBlendMode(tex, SDL_BLENDMODE_BLEND);
                SDL_SetTextureAlphaMod(tex, alpha);
                SDL_RenderCopy(renderer, tex, nullptr, nullptr);
                SDL_RenderPresent(renderer);
                SDL_SetTextureAlphaMod(tex, 255);
                SDL_SetTextureBlendMode(tex, SDL_BLENDMODE_NONE);
                transition = alpha < 255;
            }
            SDL_Event e;
            Uint32 now = SDL_GetTicks();
            while (!go && SDL_PollEvent(&e)) {
                if (e.type == SDL_QUIT) return 10;
                if (activity(e)) idle = now;
                if ((e.type == SDL_JOYBUTTONDOWN && e.jbutton.button == 2 && now - start > 300) ||
                    (e.type == SDL_MOUSEBUTTONDOWN && now - start > 300 && e.button.x >= attractToggle.x &&
                     e.button.x < attractToggle.x + attractToggle.w && e.button.y >= attractToggle.y &&
                     e.button.y < attractToggle.y + attractToggle.h) ||
                    (e.type == SDL_KEYDOWN && !e.key.repeat && e.key.keysym.sym == SDLK_m)) {
                    if (demo::save(!enabled))
                        enabled = !enabled;
                    else
                        statusText = "Could not save attract mode setting";
                    dirty = true;
                    continue;
                }
                if (games[shown].rom.empty() &&
                    ((e.type == SDL_JOYBUTTONDOWN && e.jbutton.button == 1 && now - start > 300) ||
                     (e.type == SDL_KEYDOWN && !e.key.repeat && e.key.keysym.sym == SDLK_x))) {
                    checkInputs(renderer, tex, stick);
                    if (stick) hat = SDL_JoystickGetHat(stick, 0);
                    idle = start = SDL_GetTicks();
                    dirty = true;
                    dir = 0;
                    transition = false;
                    break;
                }
                if (e.type == SDL_JOYHATMOTION && e.jhat.hat == 0 && e.jhat.value != hat) {
                    hat = e.jhat.value;
                    if (hat == SDL_HAT_LEFT || hat == SDL_HAT_RIGHT) {
                        shiftCore(hat == SDL_HAT_LEFT ? -1 : 1);
                        dirty = true;
                        next = now + 400;
                    }
                }
                if (e.type == SDL_JOYAXISMOTION && e.jaxis.axis == 0) {
                    int v = e.jaxis.value;
                    int d = v > 14500 ? 1 : v < -14500 ? -1 : abs(v) < 8500 ? 0 : dir;
                    if (d != dir) {
                        dir = d;
                        if (dir) {
                            step(dir);
                            dirty = true;
                            next = now + 400;
                        }
                    }
                }
                if (e.type == SDL_JOYAXISMOTION && e.jaxis.axis == 5) {
                    if (e.jaxis.value <= 0) gasReady = true;
                    if (gasReady && e.jaxis.value > 250 && now - start > 450) {
                        go = true;
                        gasReady = false;
                    }
                }
                if (e.type == SDL_JOYBUTTONDOWN && now - start > 300) {
                    const int b = e.jbutton.button;
                    if (b == 0 || b == 1 || b == 5 || b == 7) go = true;
                }
                if (e.type == SDL_KEYDOWN) {
                    int key = e.key.keysym.sym;
                    if (key == SDLK_ESCAPE) return 10;
                    if (key == SDLK_RETURN && !e.key.repeat) go = true;
                    if (!e.key.repeat && (key == SDLK_UP || key == SDLK_DOWN)) {
                        shiftCore(key == SDLK_UP ? -1 : 1);
                        dirty = true;
                    }
                    if (key == SDLK_LEFT || key == SDLK_RIGHT) {
                        step(key == SDLK_LEFT ? -1 : 1);
                        dirty = true;
                    }
                }
                if (e.type == SDL_MOUSEBUTTONDOWN && now - start > 300) go = true;
            }
            if (go) break;
            if (dirty) continue;
            if (dir && Sint32(now - next) >= 0) {
                step(dir);
                dirty = true;
                next = now + 155;
            }
            if (!dirty && !dir && demo::due(enabled, now, idle)) {
                automatic = pick();
                idle = now;
            }
            SDL_Delay(transition ? 1 : 12);
        }
        int index = automatic >= 0 ? automatic : shown;
        auto &selectedGame = games[index];
        if (test) {
            cout << selectedGame.core << '|' << selectedGame.res << '|' << selectedGame.rom << endl;
            return 0;
        }
        if (selectedGame.rom.empty()) break;
        auto guide = controls::lookup(selectedGame, root, controls::data("controls.json"));
        howto(selectedGame, guide, automatic >= 0);
        if (SDL_UpdateTexture(tex, nullptr, page->pixels, page->pitch) < 0) return 2;
        auto result = waitForDriver(renderer, tex, stick, automatic >= 0);
        shown = index;
        if (result != grid::Demo) automatic = -1;
        if (result == grid::Browse) {
            selectGame(index);
            transition = false;
            if (stick) {
                hat = SDL_JoystickGetHat(stick, 0);
                gasReady = SDL_JoystickGetAxis(stick, 5) <= 0;
            }
            continue;
        }
        // Acknowledge the launch on all buffered frames before the emulator starts.
        box(0, 940, 1280, 84, ink);
        stripes(461, 964, 30);
        type("STARTING GAME", 690, 979, 27, 339, white, Center, true);
        SDL_UpdateTexture(tex, nullptr, page->pixels, page->pitch);
        for (int i = 0; i < 3; i++) {
            SDL_RenderCopy(renderer, tex, nullptr, nullptr);
            SDL_RenderPresent(renderer);
        }
        break;
    }
    auto &g = games[shown];
    ofstream("/run/openroad-last") << (g.rom.empty() ? g.core : g.rom) << '\n';
    for (auto &it : fonts) TTF_CloseFont(it.second);
    TTF_Quit();
    SDL_FreeSurface(page);
    if (stick) SDL_JoystickClose(stick);
    if (previous) SDL_DestroyTexture(previous);
    SDL_DestroyTexture(tex);
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();
    if (g.core == "stock") return 10;
    // The existing frontend owns the game and can reap the demo watcher separately.
    // Catalog names exclude pipes and line breaks. Never interpret paths as shell code.
    ofstream request("/run/openroad-launch");
    request << (automatic >= 0 ? "demo" : "play") << '|' << g.core << '|' << g.res << '|' << g.rom << '\n';
    request.close();
    return request ? 11 : 2;
}
