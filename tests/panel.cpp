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
int main(int argc, char **argv) {
    assert(argc == 3);
    assert(!SDL_Init(SDL_INIT_EVENTS | SDL_INIT_TIMER));
    assert(!TTF_Init());
    auto surface = []() { return SDL_CreateRGBSurface(0, 1280, 1024, 32, 0xff0000, 0xff00, 0xff, 0xff000000); };
    page = surface();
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
        draw(i % 2, argv[1]);
        ticks.push_back(int(1000000.0 * (clock() - start) / CLOCKS_PER_SEC));
        if (games[i].rom.empty()) continue;
        auto info = controls::lookup(games[i], argv[1], data);
        assert(info.matched);
        howto(games[i], info, false);
        shortcuts(nullptr, 0);
        assert(!SDL_UpdateTexture(tex, nullptr, page->pixels, page->pitch));
    }
    sort(ticks.begin(), ticks.end());
    cout << "PASS ARM render " << games.size() - 2 << " games with guides and both system entries. "
         << "QEMU draw CPU us median " << ticks[ticks.size() / 2] << " p95 " << ticks[ticks.size() * 95 / 100]
         << endl;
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
