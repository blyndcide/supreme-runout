// Linked only into the offline ARM test. Use the same SDL event loop and
// menu surfaces as production, with no access to /run or physical input.
#define main selector_main
#include "menu.cpp"
#undef main
#include <cassert>
#include <ctime>

struct Press {
    int delay, type, code;
};
static Uint32 push(Uint32, void *arg) {
    auto e = static_cast<Press *>(arg);
    SDL_Event event{};
    event.type = e->type;
    if (e->type == SDL_KEYDOWN || e->type == SDL_KEYUP)
        event.key.keysym.sym = e->code;
    else
        event.jbutton.button = e->code;
    delete e;
    assert(SDL_PushEvent(&event) == 1);
    return 0;
}
static void queue(initializer_list<Press> events) {
    for (auto e : events) assert(SDL_AddTimer(e.delay, push, new Press(e)) != 0);
}
// Measure the rendered title independently of the rail and navigation row.
static void checkTitle() {
    int left = 1256, right = 229;
    for (int y = 845; y < 905; ++y) {
        const auto row = static_cast<Uint32 *>(page->pixels) + y * (page->pitch / 4);
        for (int x = 230; x < 1256; ++x) {
            if ((row[x] & 0xffffff) == ink) continue;
            left = min(left, x);
            right = max(right, x);
        }
    }
    // The italic font leaves slightly different margins on either side.
    assert(left <= right && abs(left + right - 2 * 743) <= 16);
}
// Check both columns over the entire shortcut animation, including
// frames when the two button faces have different press states.
static void checkShortcuts(SDL_Renderer *renderer, SDL_Texture *tex, SDL_Surface *output) {
    auto pixel = [](SDL_Surface *surface, int x, int y) {
        return static_cast<Uint32 *>(surface->pixels)[y * (surface->pitch / 4) + x] & 0xffffff;
    };
    for (int frame = 0; frame < 24; ++frame) {
        assert(shortcuts(tex, frame));
        assert(!SDL_RenderCopy(renderer, tex, nullptr, nullptr));
        SDL_RenderPresent(renderer);
        for (int y : {chord::exitRow, chord::remapRow}) {
            assert(pixel(page, chord::plus, y) != blue);
            for (int x : {chord::first, chord::second}) {
                for (int dx : {-1, 1}) {
                    assert(pixel(page, x + dx * (chord::radius + 2), y + 3) != blue);
                    assert(pixel(page, x + dx * (chord::radius + 3), y + 3) == blue);
                }
                for (int dx = -chord::half; dx < chord::half; ++dx)
                    for (int dy = -chord::half; dy < chord::half; ++dy)
                        assert(pixel(page, x + dx, y + dy) == pixel(output, x + dx, y + dy));
            }
        }
        for (int dy = -chord::radius; dy < chord::radius; ++dy)
            for (int dx = -chord::radius; dx < chord::radius; ++dx)
                assert(pixel(page, chord::first + dx, chord::exitRow + dy) ==
                       pixel(page, chord::second + dx, chord::remapRow + dy));
    }
    cout << "PASS aligned shortcut icons, matching Music buttons and texture updates on every frame" << endl;
}
static void checkMeters() {
    // Sample the pointer above the bar, away from the wheel's center line.
    auto pointer = [](int row, unsigned color) {
        const auto pixels = static_cast<Uint32 *>(page->pixels) + (329 + 105 * row - 14) * (page->pitch / 4);
        for (int x = 296; x < 1070; ++x)
            if ((pixels[x] & 0xffffff) == color) return x + 6;
        return -1;
    };
    meters({{-32768, 0, 255}, 0, 0, true});
    assert(pointer(0, cyan) == 302 && pointer(1, cyan) == 302 && pointer(2, red) == 1063);
    meters({{0, 127, 128}, 0, 0, true});
    assert(pointer(0, cyan) == 682 && pointer(1, cyan) == 681 && pointer(2, red) == 683);
    meters({{32767, 255, 0}, 0, 0, true});
    assert(pointer(0, cyan) == 1063 && pointer(1, cyan) == 1063 && pointer(2, red) == 302);
    meters({});
    assert(pointer(0, cyan) == -1 && pointer(1, cyan) == -1 && pointer(2, red) == -1);
    cout << "PASS wheel and pedal pointer ranges, midpoint and disconnected controller" << endl;
}
static void checkArt() {
    auto accepts = [](const Uint8 *p, int n) {
        SDL_RWops *stream = SDL_RWFromConstMem(p, n);
        assert(stream);
        bool ok = coverFits(stream);
        stream->close(stream);
        return ok;
    };
    Uint8 png[] = {137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82,
                   0,0,4,0,0,0,3,0};
    assert(accepts(png, sizeof png));
    png[17] = 1;
    assert(!accepts(png, sizeof png));
    // Small EXIF segment followed by fill, progressive frame, height and width.
    Uint8 jpeg[32] = {255,216,255,225,0,6,1,2,3,4,255,255,194,0,17,8,3,0,4,0};
    assert(accepts(jpeg, sizeof jpeg));
    jpeg[16] = 16;
    jpeg[18] = 24;
    assert(!accepts(jpeg, sizeof jpeg));
    jpeg[5] = 1;
    assert(!accepts(jpeg, sizeof jpeg) && !accepts(jpeg, 8));
}
int main(int argc, char **argv) {
    assert(argc == 3);
    assert(!SDL_Init(SDL_INIT_EVENTS | SDL_INIT_TIMER));
    assert(!TTF_Init());
    checkArt();
    auto surface = []() { return SDL_CreateRGBSurface(0, 1280, 1024, 32, 0xff0000, 0xff00, 0xff, 0xff000000); };
    page = surface();
    checkMeters();
    auto output = surface();
    auto r = SDL_CreateSoftwareRenderer(output);
    assert(r);
    auto tex = SDL_CreateTexture(r, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, 1280, 1024);
    assert(tex);
    catalog(argv[1]);
    auto data = controls::data("controls.json");
    assert(games.size() == size_t(atoi(argv[2])) + 2);
    vector<int> ticks;
    for (size_t i = 0; i < games.size(); ++i) {
        selectGame(i);
        auto start = clock();
        draw(i % 2);
        ticks.push_back(int(1000000.0 * (clock() - start) / CLOCKS_PER_SEC));
        if (games[i].rom.empty()) continue;
        checkTitle();
        SDL_Surface *cover = coverImage(games[i].art);
        assert(cover && cover->w && cover->h);
        SDL_FreeSurface(cover);
        auto info = controls::lookup(games[i], argv[1], data);
        assert(info.matched);
        howto(games[i], info, false);
        shortcuts(nullptr, 0);
        assert(!SDL_UpdateTexture(tex, nullptr, page->pixels, page->pitch));
        if (i == 0) checkShortcuts(r, tex, output);
    }
    sort(ticks.begin(), ticks.end());
    cout << "PASS ARM render " << games.size() - 2 << " centered titles, guides and both system entries. "
         << "QEMU draw CPU us median " << ticks[ticks.size() / 2] << " p95 " << ticks[ticks.size() * 95 / 100]
         << endl;
    for (const auto &p : platforms) {
        string file = p.folder == "dreamcast" ? "added.zip" : "added." + p.formats.front();
        Game added{"Custom", p.core, "native", p.folder + "/Custom/" + file, ""};
        auto info = controls::lookup(added, argv[1], data);
        assert(!info.matched && info.standard && info.year.empty() && info.actions[0] == "Left stick X");
        if (p.folder == "dreamcast") {
            assert(info.platform == "Flycast arcade" && info.actions[6] == "Insert coin");
            added.rom = "dreamcast/Custom/added.chd";
            auto disc = controls::lookup(added, argv[1], data);
            assert(disc.standard && disc.platform == "Dreamcast" && disc.actions[3] == "D-pad up");
            assert(disc.actions[4] == "D-pad down" && disc.actions[5] == "A" && disc.actions[6] == "B");
            howto(added, disc, false);
        }
        howto(added, info, false);
        assert(!SDL_UpdateTexture(tex, nullptr, page->pixels, page->pitch));
        howto(added, controls::Guide{}, true);
        assert(!SDL_UpdateTexture(tex, nullptr, page->pixels, page->pitch));
    }
    cout << "PASS ARM custom games with controller labels, missing artwork and unknown bindings" << endl;
    using namespace grid;
    queue({{145, SDL_JOYBUTTONUP, 7},
           {300, SDL_JOYBUTTONDOWN, 5},
           {415, SDL_JOYBUTTONUP, 5},
           {2600, SDL_JOYBUTTONDOWN, 7},
           {2700, SDL_JOYBUTTONUP, 7}});
    Uint32 start = SDL_GetTicks();
    assert(waitForDriver(r, tex, nullptr, false) == Play);
    assert(SDL_GetTicks() - start >= 2500);
    cout << "PASS ARM manual launch waits past two seconds for fresh green Start" << endl;
    queue({{200, SDL_JOYBUTTONDOWN, 4}, {300, SDL_JOYBUTTONUP, 4}});
    assert(waitForDriver(r, tex, nullptr, false) == Browse);
    queue({{200, SDL_JOYBUTTONDOWN, 5}});
    assert(waitForDriver(r, tex, nullptr, true) == Play);
    queue({{200, SDL_KEYDOWN, SDLK_VOLUMEUP},
           {300, SDL_KEYUP, SDLK_VOLUMEUP},
           {500, SDL_KEYDOWN, SDLK_AUDIOMUTE}});
    assert(waitForDriver(r, tex, nullptr, true) == Demo);
    cout << "PASS ARM Back, takeover and auto-advance through volume and mute" << endl;
    for (auto &font : fonts) TTF_CloseFont(font.second);
    TTF_Quit();
    SDL_DestroyTexture(tex);
    SDL_DestroyRenderer(r);
    SDL_FreeSurface(page);
    SDL_FreeSurface(output);
    SDL_Quit();
}
