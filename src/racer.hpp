#pragma once
// 1280 x 1024 artwork. Rasterize once per selection, then let SDL composite
// the transition. No asset bundle, network lookups or resident UI worker.
constexpr unsigned ink = 0x080e1c, white = 0xfff7e6, gold = 0xffc251, cyan = 0x54eed9;
constexpr unsigned red = 0xff553d, blue = 0x13223a, muted = 0xa8bbd0, rule = 0x2a3952;
constexpr unsigned green = 0x50e989, orange = 0xff8c30, yellow = 0xffd329, shifterRed = 0xf32638;
static unsigned mix(unsigned a, unsigned b, int q) {
    q = clamp(q, 0, 256);
    unsigned c = 0;
    for (int i : {0, 8, 16}) c |= ((((a >> i) & 255) * (256 - q) + ((b >> i) & 255) * q) >> 8) << i;
    return c;
}
static void gradient(int x, int y, int w, int h, unsigned a, unsigned b) {
    for (int i = 0; i < h; i++) box(x, y + i, w, 1, mix(a, b, i * 256 / h));
}
static void slant(int x, int y, int w, int h, int lean, unsigned color) {
    for (int i = 0; i < h; i++) box(x + lean * (h - i) / h, y + i, w, 1, color);
}
static void line(int ax, int ay, int bx, int by, int weight, unsigned color) {
    int count = max(abs(bx - ax), abs(by - ay));
    if (count == 0) return;
    for (int i = 0; i <= count; i++)
        box(ax + (bx - ax) * i / count - weight / 2, ay + (by - ay) * i / count - weight / 2, weight, weight,
            color);
}
static void ring(int x, int y, int radius, int thick, unsigned color) {
    for (int dy = -radius; dy <= radius; dy++) {
        int dx = int(sqrt(radius * radius - dy * dy));
        int inside = radius - thick;
        if (abs(dy) >= inside)
            box(x - dx, y + dy, 2 * dx + 1, 1, color);
        else {
            int gap = int(sqrt(inside * inside - dy * dy));
            box(x - dx, y + dy, dx - gap, 1, color);
            box(x + gap + 1, y + dy, dx - gap, 1, color);
        }
    }
}
static map<int, void *> fonts;
enum Align { Left, Center, Right };
static void type(const string &s, int x, int y, int pt, int limit, unsigned color, Align align = Center,
                 bool italic = false) {
    if (s.empty() || limit < 1) return;
    auto &font = fonts[pt];
    if (!font) font = TTF_OpenFont("menu.ttf", pt);
    if (!font) return;
    SDL_Color fg{Uint8(color >> 16), Uint8(color >> 8), Uint8(color), 255};
    auto src = TTF_RenderUTF8_Blended(font, s.c_str(), fg);
    if (!src) return;
    int skew = italic ? src->h / 5 : 0;
    int width = min(limit, src->w + skew), h = max(1, src->h * width / (src->w + skew));
    int left = x - (align == Center ? width / 2 : align == Right ? width : 0);
    SDL_Rect dst{left, y - h / 2, width, h};
    if (!italic)
        SDL_BlitScaled(src, nullptr, page, &dst);
    else {
        int shear = h / 5;
        for (int i = 0; i < h; i++) {
            SDL_Rect scan{0, i * src->h / h, src->w, 1};
            SDL_Rect row{left + shear * (h - i) / h, y - h / 2 + i, width - shear, 1};
            SDL_BlitScaled(src, &scan, page, &row);
        }
    }
    SDL_FreeSurface(src);
}
static string number(int n) {
    return (n < 10 ? "0" : "") + to_string(n);
}
static string caps(string s) {
    for (char &c : s)
        if (c >= 'a' && c <= 'z') c += 'A' - 'a';
    return s;
}
static void stripes(int x, int y, int h) {
    for (int i = 0; i < 3; i++)
        slant(x + i * h / 2, y, h * 2 / 5, h, h * 2 / 5, i == 0 ? red : i == 1 ? orange : gold);
}
static void header(const string &section, const string &right) {
    box(0, 0, 1280, 1024, ink);
    stripes(24, 21, 30);
    type("SUPREME", 92, 36, 32, 157, white, Left, true);
    type("RUNOUT", 256, 36, 32, 154, gold, Left, true);
    box(435, 22, 2, 27, rule);
    type(section, 458, 36, 21, 393, cyan, Left);
    type(right, 1252, 36, 22, 390, white, Right);
    box(24, 69, 1232, 2, rule);
}
static void palm(int x, int y, int h, unsigned c, int direction) {
    for (int j = 0; j < h; j++) box(x + direction * j * j / (6 * h), y - j, h / 14 - j / 30 + 1, 1, c);
    x += direction * h / 6;
    y -= h;
    for (int i = 0; i < 9; i++) {
        double a = (i - 4) * 0.41 + (i == 4 ? 0.19 : 0);
        for (int j = 0; j <= h / 2; j++) {
            int dx = int(j * sin(a) * 1.2), dy = int(j * (j * 1.22 / h - cos(a)));
            int leaf = (h / 2 - j) / 7 + 1;
            box(x + dx, y + dy, 2, leaf, c);
            if (j % 6 < 3) box(x + dx, y + dy + leaf, 2, leaf * 3 / 4, c);
        }
    }
}
// Segmented setting sun, layered ridges, palm silhouettes and a coastal road.
static void coast(int x, int y, int w, int h, unsigned tint, int phase = 0) {
    SDL_Rect clip{x, y, w, h};
    SDL_SetClipRect(page, &clip);
    int horizon = y + h * 63 / 100, cx = x + w / 2, cy = horizon - h / 7, r = h * 29 / 100;
    unsigned haze = mix(0x433056, tint, 54);
    gradient(x, y, w, cy - y, 0x111833, haze);
    gradient(x, cy, w, horizon - cy, haze, 0xdc5959);
    for (int i = 1; i < 90; i++)
        box(x + i * 1511 % w, y + i * i * 109 % (h / 3), i % 4 == 0 ? 3 : 1, 2, 0x9789af);
    for (int j = -r; j <= r; j++) {
        int dx = int(sqrt(r * r - j * j));
        if (j > -r / 6 && (j + r) % max(6, h / 35) < (j + r / 6) / 20 + 2) continue;
        box(cx - dx, cy + j, 2 * dx, 1, mix(0xffde76, 0xff465b, (j + r) * 128 / r));
    }
    for (int layer = 0; layer < 3; layer++) {
        unsigned col = layer == 0 ? 0x58345b : layer == 1 ? 0x33264a : 0x181936;
        for (int i = 0; i < w; i++) {
            double a = double(i) / w;
            double waves = sin(16 * a + layer * 3) + 0.6 * cos(39 * a + layer) + 0.3 * sin(80 * a + layer);
            int ridge = h * (.06 + .32 * abs(a - .5) + .041 * waves - .037 * layer);
            box(x + i, horizon - ridge, 1, ridge + 2, col);
        }
    }
    int road = horizon + h / 16;
    gradient(x, horizon, w, road - horizon, 0x874669, 0x432855);
    for (int j = 1; j < road - horizon; j += 4) {
        int span = h / 5 - j + (j * 57) % 69;
        box(cx - span / 2, horizon + j, span, 2, 0xf68766);
    }
    for (int d : {-1, 1}) {
        int edge = cx + d * (w / 2 - w / 12);
        palm(edge, road, h * 38 / 100, ink, -d);
        palm(edge - d * w / 11, road, h / 4, ink, d);
    }
    int depth = y + h - road;
    gradient(x, road, w, depth, 0x251b35, 0x0b1022);
    for (int i = -8; i <= 8; i++) line(cx + i * 18, road, cx + i * w / 5, y + h, 2, 0x583655);
    for (int i = 0; i < 14; i++) {
        int t = (i * 32 + phase) % 448;
        box(x, road + t * t * depth / (448 * 448), w, 1 + t / 180, 0x673552);
    }
    for (int j = 0; j < depth; j++) {
        int half = 10 + j * 7 / 4;
        box(cx - half, road + j, half * 2, 1, 0x121529);
        for (int d : {-1, 1}) {
            box(cx + d * half, road + j, 2 + j / 25, 1, (j * 12 / depth + phase / 14) % 2 ? red : white);
            if ((j * 7 / depth + phase / 17) % 2) box(cx + d * half / 3, road + j, 1 + j / 38, 1, 0xcba7a3);
        }
    }
    SDL_SetClipRect(page, nullptr);
}
static void badge(int x, int y, int r, unsigned color, bool down = false) {
    disc(x, y + 3, r + 2, 0x060b16);
    disc(x, y, r + 1, mix(color, ink, 80));
    disc(x, y - 2, r, mix(color, white, 90));
    disc(x, y, r - 2, color);
    disc(x, y + 1, r - 5, mix(color, ink, 110));
    disc(x, y + (down ? 3 : 0), r - 6, down ? mix(color, white, 128) : color);
}
static void notes(int x, int y) {
    for (int dx : {-9, 2}) {
        disc(x + dx, y + 5, 3, ink);
        box(x + dx + 1, y - 6, 2, 11, ink);
        box(x + dx + 1, y - 7, 5, 3, ink);
    }
}
static void wheel(int x, int y, int r, unsigned c) {
    ring(x, y, r, 3, c);
    disc(x, y, 4, c);
    line(x - r, y - 3, x + r, y - 3, 3, c);
    line(x, y, x, y + r, 3, c);
}
static void chevron(int x, int y, int direction, int w, unsigned c) {
    line(x - direction * w / 2, y - w, x + direction * w / 2, y, 3, c);
    line(x - direction * w / 2, y + w, x + direction * w / 2, y, 3, c);
}
static unsigned sampleColor(SDL_Surface *img) {
    if (!img) return 0x644488;
    auto mini = SDL_CreateRGBSurface(0, 8, 8, 32, 0xff0000, 0xff00, 0xff, 0xff000000);
    if (!mini) return 0x644488;
    unsigned c = 0x644488;
    if (SDL_BlitScaled(img, nullptr, mini, nullptr) == 0) {
        int best = -1;
        for (int i = 0; i < 64; i++) {
            auto v = static_cast<unsigned *>(mini->pixels)[i];
            int r = v >> 16 & 255, g = v >> 8 & 255, b = v & 255;
            int sat = max({r, g, b}) - min({r, g, b});
            if (sat > best) {
                c = v & 0xffffff;
                best = sat;
            }
        }
    }
    SDL_FreeSurface(mini);
    return c;
}
// Small cabinet and console symbols, drawn directly on the menu surface.
static void icon(const string &kind, int x, int y, unsigned bg) {
    auto rect = [&](int dx, int dy, int w, int h, unsigned c) { box(x + dx, y + dy, w, h, c); };
    auto dot = [&](int dx, int dy, int r, unsigned c) { disc(x + dx, y + dy, r, c); };
    if (kind == "fbneo") {
        rect(-24, 10, 48, 12, white);
        rect(-20, 22, 40, 4, 0x8298ad);
        rect(-12, -9, 6, 19, white);
        dot(-9, -13, 11, 0xff5b55);
        dot(-12, -16, 3, white);
        rect(4, 4, 8, 6, gold);
        rect(15, 4, 8, 6, cyan);
    } else if (kind == "dreamcast") {
        for (int i = 0; i < 140; i++) {
            double a = i * 0.081, r = 25 - i * 0.16;
            dot(int(r * cos(a)), int(r * sin(a)), 3, 0xff7138);
        }
    } else if (kind == "mame2003") {
        rect(-20, -26, 40, 51, 0x61b9ff);
        rect(-15, -22, 30, 5, white);
        rect(-15, -13, 30, 20, ink);
        rect(-10, -9, 20, 12, 0x32618e);
        rect(-23, 6, 46, 8, white);
        rect(-6, 16, 12, 9, ink);
        rect(-14, 1, 3, 6, ink);
        dot(-13, 0, 3, 0xff5353);
        rect(8, 3, 7, 4, gold);
    } else if (kind == "n64") {
        rect(-23, -22, 13, 44, 0x42d981);
        rect(10, -22, 13, 44, 0x4a9bff);
        for (int i = 0; i < 44; i++) rect(-23 + 33 * i / 43, i - 22, 13, 1, 0xffcd44);
        rect(-23, -25, 13, 4, 0x82f7bd);
        rect(10, -25, 13, 4, 0xff5950);
    } else if (kind == "ps1") {
        for (int d : {-1, 1}) {
            dot(15 * d, -3, 13, white);
            dot(20 * d, 10, 9, white);
        }
        rect(-19, -11, 38, 20, white);
        rect(-23, -5, 15, 5, ink);
        rect(-18, -10, 5, 15, ink);
        dot(10, -3, 3, 0xaa5b9e);
        dot(22, -3, 3, 0xf34743);
        dot(16, -9, 3, 0x009075);
        dot(16, 3, 3, 0x276bd6);
    } else if (kind == "psp") {
        dot(-17, 0, 14, white);
        dot(17, 0, 14, white);
        rect(-18, -15, 36, 31, white);
        rect(-17, -12, 34, 24, ink);
        rect(-14, -9, 28, 18, 0x5293be);
        rect(-28, -2, 10, 4, ink);
        rect(-25, -5, 4, 10, ink);
        dot(22, 3, 2, ink);
        dot(26, -2, 2, ink);
    } else {
        for (int i = 0; i < 8; i++) dot(int(20 * cos(i * 0.7854)), int(20 * sin(i * 0.7854)), 6, 0xb3bfd1);
        dot(0, 0, 21, 0xb3bfd1);
        dot(0, 0, 10, bg);
    }
}
static constexpr SDL_Rect attractToggle{937, 958, 327, 66};
static void rail() {
    for (int i = 0; i < int(groups.size()); i++) {
        const auto &row = groups[i];
        bool active = i == current;
        int y = 84 + i * 124;
        unsigned bg = active ? 0x223350 : 0x101a2b;
        box(22, y, 190, 118, bg);
        if (active) {
            box(22, y, 5, 118, gold);
            for (int j = 0; j < 5; j++) slant(173 + j * 7, y, 4, 11, 5, 0xb38347);
        }
        icon(row.folder, 117, y + 36, bg);
        type(row.label, 117, y + 78, 20, 176, active ? gold : white);
        string sub = row.folder == "system" ? "Tools & exit"
                                            : to_string(row.count) + (row.count == 1 ? " game" : " games");
        type(sub, 117, y + 102, 17, 175, active ? white : muted);
    }
}
static void footer(bool enabled, bool system) {
    box(22, 957, 1236, 2, rule);
    disc(47, 986, 8, gold);
    box(45, 991, 4, 13, gold);
    type("Shifter", 71, 990, 23, 100, white, Left);
    type("Core", 168, 990, 23, 98, muted, Left);
    box(278, 978, 2, 25, rule);
    wheel(318, 990, 15, gold);
    type("Wheel", 346, 990, 23, 113, white, Left);
    type(system ? "Select" : "Game", 443, 990, 23, 136, muted, Left);
    box(577, 978, 2, 25, rule);
    badge(623, 990, 16, green);
    type("Start", 654, 990, 23, 100, white, Left);
    type(system ? "Open" : "How to play", 736, 990, 23, 180, muted, Left);
    box(935, 978, 2, 25, rule);
    badge(980, 990, 17, yellow);
    notes(980, 990);
    type("ATTRACT", 1011, 990, 22, 137, white, Left);
    type(enabled ? "ON" : "OFF", 1244, 990, 24, 72, enabled ? cyan : muted, Right);
}
static void splash(int phase = 0) {
    coast(0, 0, 1280, 1024, 0x93389e, phase);
    for (int i = 0; i < 6; i++) slant(205 + i * 28, 387, 19, 94, 43, i < 2 ? red : i < 4 ? orange : gold);
    slant(368, 387, 682, 94, 43, ink);
    type("SUPREME", 723, 433, 102, 652, white, Center, true);
    slant(181, 486, 860, 122, 51, ink);
    type("RUNOUT", 634, 544, 148, 812, gold, Center, true);
    for (int i = 0; i < 4; i++) box(294 + i * 169, 617, 164, 6, i < 2 ? red : gold);
}
static void systemView(const Group &group) {
    coast(230, 84, 1026, 417, 0x3379b9);
    bool empty = games.size() == 2;
    type(empty ? "BUILD YOUR LIBRARY" : "SYSTEM", 742, 540, 38, 942, white, Center, true);
    string line = empty ? "Copy your games into the matching folders on the GAMES drive."
                        : "Turn the wheel to choose an option.";
    type(line, 742, 590, 25, 981, muted);
    for (int i = 0; i < 2; i++) {
        int x = 491 + i * 503;
        bool active = i == group.offset;
        unsigned bg = active ? 0x233857 : blue;
        box(x - 243, 642, 486, 169, bg);
        if (active) box(x - 243, 804, 486, 7, gold);
        icon(i ? "mame2003" : "system", x, 697, bg);
        type(games[group.first + i].title, x, 762, 30, 454, active ? gold : white);
    }
    type(group.offset ? "Close Supreme Runout and play the factory games." : "Open RetroArch settings.", 742,
         854, 24, 963, white);
    // Keep this screen independent of card size. Querying FAT free space
    // can block the first draw while the kernel scans the allocation table.
    badge(271, 920, 16, shifterRed);
    type("Controls check", 300, 919, 21, 260, white, Left);
    type(statusText.empty() || statusText.find("No games found") == 0 ? "v1.12 experimental" : statusText,
         1238, 919, 21, 660, cyan, Right);
}
// JPEGs are usually 24-bit. Convert the smaller source once before scaling.
// This keeps SDL on its packed-pixel path on the 32-bit cabinet.
// A phone photo can cost more than the cabinet has free once decoded.
// Check PNG and JPEG dimensions before handing the same stream to SDL.
static bool coverFits(SDL_RWops *stream) {
    auto fits = [](Uint32 w, Uint32 h) {
        return w && h && w <= 8192 && h <= 8192 && w * h <= 8 * 1024 * 1024;
    };
    const auto length = stream->size(stream);
    if (length < 24 || length > 16 * 1024 * 1024) return false;
    Uint8 header[16];
    if (stream->read(stream, header, 1, sizeof header) != sizeof header) return false;
    if (!memcmp(header, "\x89PNG\r\n\x1a\n\0\0\0\rIHDR", sizeof header)) {
        Uint32 w = SDL_ReadBE32(stream);
        return fits(w, SDL_ReadBE32(stream));
    }
    if (header[0] != 0xff || header[1] != 0xd8 || stream->seek(stream, 2, RW_SEEK_SET) != 2) return false;
    // Skip length-prefixed segments such as EXIF and color profiles.
    for (int i = 0; i < 512 && SDL_ReadU8(stream) == 0xff; ++i) {
        int marker = SDL_ReadU8(stream);
        if (marker == 0xff) {
            if (stream->seek(stream, -1, RW_SEEK_CUR) < 0) return false;
            continue;
        }
        if (!marker || marker == 0xda || marker == 0xd9) return false;
        int size = SDL_ReadBE16(stream);
        if (size < 2) return false;
        if (marker >= 0xc0 && marker <= 0xcf && marker != 0xc4 && marker != 0xc8 && marker != 0xcc) {
            if (size < 8) return false;
            SDL_ReadU8(stream);
            Uint16 h = SDL_ReadBE16(stream);
            return fits(SDL_ReadBE16(stream), h);
        }
        auto pos = stream->seek(stream, size - 2, RW_SEEK_CUR);
        if (pos < 0 || pos >= length) return false;
    }
    return false;
}
static SDL_Surface *coverImage(const string &path) {
    SDL_RWops *stream = path.empty() ? nullptr : SDL_RWFromFile(path.c_str(), "rb");
    if (!stream) return nullptr;
    if (coverFits(stream) && stream->seek(stream, 0, RW_SEEK_SET) == 0) return IMG_Load_RW(stream, 1);
    stream->close(stream);
    return nullptr;
}
static void cover(SDL_Surface *img, int x, int y, int w, int h) {
    unsigned tint = sampleColor(img);
    const int cx = x + w / 2, cy = y + h / 2;
    if (!img) {
        coast(x, y, w, h, tint);
        return;
    }
    const double k = min(double(w) / img->w, double(h) / img->h);
    const int iw = max(1, int(img->w * k)), ih = max(1, int(img->h * k));
    SDL_Rect dst{cx - iw / 2, cy - ih / 2, iw, ih};
    // Draw the backdrop only in the uncovered margins. This also avoids
    // alpha blending a full-screen tint underneath opaque artwork.
    const unsigned edge = mix(ink, tint, 32);
    if (dst.x > x) {
        gradient(x, y, dst.x - x, h, ink, edge);
        gradient(dst.x + iw, y, w - (dst.x - x) - iw, h, ink, edge);
        for (int j = 0; j < 5; j++)
            for (int d : {-1, 1}) {
                int at = d < 0 ? x + j * 14 : x + w - 87 + j * 14;
                slant(at, cy + h / 2 - 65, 8, 47, 20, mix(edge, tint, 60 - j * 8));
            }
    }
    if (dst.y > y) {
        gradient(x, y, w, dst.y - y, ink, edge);
        gradient(x, dst.y + ih, w, h - (dst.y - y) - ih, edge, ink);
    }
    // Composite transparent user artwork on an opaque surface.
    if (img->format->Amask) {
        box(dst.x, dst.y, iw, ih, ink);
        SDL_BlitScaled(img, nullptr, page, &dst);
    } else if (img->w * img->h > 1024 * 1024) {
        SDL_BlitScaled(img, nullptr, page, &dst);
    } else {
        SDL_Surface *packed = SDL_ConvertSurfaceFormat(img, SDL_PIXELFORMAT_ARGB8888, 0);
        if (packed) {
            SDL_SetSurfaceBlendMode(packed, SDL_BLENDMODE_NONE);
            SDL_BlitScaled(packed, nullptr, page, &dst);
            SDL_FreeSurface(packed);
        } else
            SDL_BlitScaled(img, nullptr, page, &dst);
    }
    SDL_FreeSurface(img);
}
static void draw(bool enabled) {
    const auto &group = groups[current];
    const auto &g = games[group.index()];
    int total = games.size() - 2;
    header(g.rom.empty() ? "SYSTEM" : "GAME SELECT", to_string(total) + (total == 1 ? " GAME" : " GAMES"));
    rail();
    footer(enabled, g.rom.empty());
    if (g.rom.empty()) {
        systemView(group);
        return;
    }
    auto img = coverImage(g.art);
    constexpr int cx = 743;
    bool art = img != nullptr;
    cover(img, 230, 84, 1026, 750);
    if (!art) {
        slant(311, 412, 832, 94, 45, ink);
        type(g.title, cx, 458, 51, 789, white, Center, true);
    }
    box(230, 837, 1026, 3, rule);
    box(230 + 1026 * group.offset / group.count, 837, max(5, 1026 / group.count), 3, gold);
    type(g.title, cx, 876, 38, 1000, white, Center, true);
    if (!statusText.empty())
        type(statusText, cx, 926, 22, 969, cyan);
    else if (group.count > 1) {
        chevron(241, 925, -1, 9, cyan);
        chevron(1244, 925, 1, 9, cyan);
        type(number(group.offset + 1) + " / " + number(group.count), cx, 925, 23, 148, gold);
        if (group.count > 2) type(games[group.index(-1)].title, 262, 925, 21, 392, muted, Left);
        type(games[group.index(1)].title, 1224, 925, 21, 392, muted, Right);
    } else
        type(group.system, cx, 925, 21, 780, muted);
}
static void controlIcon(int i, int x, int y) {
    if (i == 0) wheel(x, y, 16, cyan);
    if (i == 1 || i == 2) {
        slant(x - 11, y - 14, 18, 29, 5, i == 1 ? cyan : red);
        for (int j = 0; j < 4; j++) box(x - 6 - j, y - 9 + j * 6, 11, 2, ink);
    }
    if (i == 3 || i == 4) {
        int d = i == 3 ? -1 : 1;
        box(x - 2, y - 11, 5, 22, gold);
        line(x - 11, y, x, y + d * 12, 4, gold);
        line(x + 11, y, x, y + d * 12, 4, gold);
    }
    if (i == 9) {
        badge(x, y, 15, yellow);
        notes(x, y);
    } else if (i >= 5)
        badge(x, y, 15, i == 5 ? shifterRed : i == 8 ? green : orange);
    if (i == 6 || i == 7)
        for (int dx : {-3, 3}) chevron(x + dx, y, i == 6 ? -1 : 1, 4, ink);
}
// The text, symbols and every animation frame share these column centers.
namespace chord {
constexpr int first = 302, second = 462, plus = (first + second) / 2;
constexpr int exitRow = 649, remapRow = 733, labelGap = 42;
constexpr int radius = 26, half = radius + 6;
constexpr char remapHint[] = "In game, hold Music and press Start.";
} // namespace chord

static void howto(const Game &game, const controls::Guide &guide, bool automatic) {
    header(automatic ? "ATTRACT MODE" : "HOW TO PLAY",
           caps(guide.platform) + (guide.year.empty() ? "" : "    /    " + guide.year));
    type(game.title, 30, 124, 51, 1217, white, Left, true);
    const bool tip = !guide.tip.empty();
    const int bottom = tip ? 843 : 913;
    box(566, 182, 687, bottom - 182, 0x101b30);
    box(566, 182, 687, 4, cyan);
    type(guide.matched ? "CABINET CONTROLS" : guide.standard ? "DEFAULT CONTROLS" : "CONTROL MAPPING",
         595, 220, 21, 435, cyan, Left);
    type(guide.matched ? "ACTION" : guide.standard ? "CONTROLLER" : "RETROPAD", 1220, 220, 20, 215, muted, Right);
    int count = 0;
    for (auto &a : guide.actions) count += !a.empty();
    if (count == 0) {
        wheel(909, 369, 52, cyan);
        type("Check your control layout", 909, 491, 34, 634, white);
        type(chord::remapHint, 909, 558, 25, 634, muted);
        type("Choose Controls, then Port 1 Controls.", 909, 603, 25, 634, muted);
    }
    int step = min(91, (bottom - 260) / max(1, count)), j = 0;
    for (size_t i = 0; i < guide.actions.size(); i++) {
        if (guide.actions[i].empty()) continue;
        int y = 252 + j++ * step;
        box(591, y, 638, 2, rule);
        controlIcon(i, 613, y + step / 2);
        type(controls::names[i], 653, y + step / 2, 26, 206, muted, Left);
        type(guide.actions[i], 1223, y + step / 2, 29, 354, white, Right);
    }
    if (tip) type(guide.tip, 910, 883, 23, 672, gold);
    auto img = coverImage(game.art);
    cover(img, 25, 182, 519, 358);
    box(25, 556, 519, 357, blue);
    type("IN GAME ONLY", 49, 590, 24, 215, gold, Left);
    box(249, 589, 266, 2, rule);
    type("Exit game", 49, chord::exitRow, 25, 200, white, Left);
    type("Remap", 49, chord::remapRow, 25, 200, white, Left);
    for (int row : {chord::exitRow, chord::remapRow}) type("+", chord::plus, row, 27, 27, muted);
    const int above = chord::exitRow - chord::labelGap;
    const int below = chord::remapRow + chord::labelGap;
    type("HOLD", chord::first, above, 16, 116, muted);
    type("TAP TWICE", chord::second, above, 16, 116, muted);
    type("PRESS START", chord::first, below, 16, 130, white);
    type("HOLD FIRST", chord::second, below, 16, 116, muted);
    box(48, 797, 468, 2, rule);
    type(chord::remapHint, 284, 822, 22, 478, white);
    type("Quick Menu  >  Controls  >  Port 1 Controls", 284, 854, 21, 478, cyan);
    type("Changes apply immediately and save on exit.", 284, 888, 19, 478, white);
    box(24, 937, 1232, 2, rule);
    if (automatic) {
        type("Press a control to take over", 42, 979, 28, 730, white, Left);
        type("STARTING SOON", 1232, 979, 23, 370, gold, Right, true);
    } else {
        badge(58, 980, 22, orange);
        for (int dx : {-5, 4}) chevron(58 + dx, 980, -1, 6, ink);
        type("Left orange to go back", 98, 980, 23, 548, muted, Left);
        slant(752, 952, 472, 56, 25, green);
        type("PRESS START TO CONTINUE", 999, 980, 26, 439, ink, Center, true);
    }
}
// Redraw only the moving faces. Keep Start to the left of Music.
static bool shortcuts(SDL_Texture *tex, int frame) {
    using namespace chord;
    frame %= 24;
    bool hold = frame >= 3 && frame < 19, back = (frame >= 6 && frame < 9) || (frame >= 12 && frame < 15);
    for (int row : {exitRow, remapRow})
        for (int x : {first, second}) box(x - half, row - half, 2 * half, 2 * half, blue);
    badge(first, exitRow, radius, yellow, hold);
    notes(first, exitRow);
    badge(second, exitRow, radius, orange, back);
    for (int i : {-5, 5}) chevron(second + i, exitRow, -1, 7, ink);
    badge(first, remapRow, radius, green, frame >= 8 && frame < 13);
    badge(second, remapRow, radius, yellow, hold);
    notes(second, remapRow);
    if (!tex) return true;
    SDL_Rect dirty{first - half, exitRow - half, second - first + 2 * half, remapRow - exitRow + 2 * half};
    return !SDL_UpdateTexture(
        tex, &dirty, static_cast<Uint8 *>(page->pixels) + dirty.y * page->pitch + 4 * dirty.x, page->pitch);
}

// Read-only view of the raw cabinet inputs. No calibration is written here.
struct Panel {
    int axes[3]{};
    int gear = 0, buttons = 0;
    bool connected = false;
    bool operator==(const Panel &b) const {
        return equal(begin(axes), end(axes), begin(b.axes)) && gear == b.gear && buttons == b.buttons &&
               connected == b.connected;
    }
    static Panel read(SDL_Joystick *stick) {
        Panel p;
        if (stick && SDL_JoystickGetAttached(stick)) {
            p.connected = true;
            p.axes[0] = SDL_JoystickGetAxis(stick, 0);
            p.axes[1] = SDL_JoystickGetAxis(stick, 5);
            p.axes[2] = SDL_JoystickGetAxis(stick, 2);
            p.gear = SDL_JoystickGetHat(stick, 0);
            for (int b : {1, 2, 4, 5, 7})
                if (SDL_JoystickGetButton(stick, b)) p.buttons |= 1 << b;
        }
        return p;
    }
};
static void meters(const Panel &p) {
    header("CONTROLS CHECK", p.connected ? "LIVE INPUT" : "NO CONTROLLER");
    type("Test your controls", 44, 148, 50, 1120, white, Left, true);
    type("Move the wheel, press the pedals and try each button.", 48, 219, 26, 1150, muted, Left);
    for (int i = 0; i < 3; i++) {
        int y = 329 + 105 * i;
        controlIcon(i, 68, y);
        type(controls::names[i], 114, y, 29, 198, white, Left);
        box(302, y - 10, 762, 20, rule);
        if (p.connected) {
            // Cabinet SDL reports a signed 16-bit wheel and 8-bit pedals.
            // Scale only the pointer so the number still shows the raw input.
            int end = 302 + (i == 0 ? (p.axes[i] + 32768) * 761 / 65535
                                    : clamp(p.axes[i], 0, 255) * 761 / 255);
            if (i == 0) box(682, y - 22, 2, 44, white);
            box(end - 6, y - 18, 12, 36, i == 2 ? red : cyan);
        }
        type(p.connected ? to_string(p.axes[i]) : "--", 1227, y, 27, 142, gold, Right);
    }
    int gear = p.gear == SDL_HAT_LEFT ? 1 : p.gear == SDL_HAT_RIGHT ? -1 : 0;
    type("Shifter", 113, 638, 29, 181, white, Left);
    for (int i = -1; i <= 1; i++) {
        int x = 683 - i * 260;
        bool active = p.connected && gear == i;
        slant(x - 121, 610, 227, 57, 15, active ? gold : blue);
        type(i == 1 ? "UP" : i == -1 ? "DOWN" : "CENTER", x, 639, 23, 180, active ? ink : muted);
    }
    int i = 0;
    for (int b : {1, 4, 2, 5, 7}) {
        bool hit = p.buttons & (1 << b);
        int x = 146 + 247 * i++;
        if (hit) ring(x, 797, 56, 4, white);
        badge(x, 797, 44, b == 1 ? shifterRed : b == 2 ? yellow : b == 7 ? green : orange, hit);
        if (b == 2) notes(x, 797);
        if (b == 4 || b == 5)
            for (int dx : {-7, 7}) chevron(x + dx, 797, b == 4 ? -1 : 1, 11, ink);
        type(b == 1   ? "Red button"
             : b == 2 ? "Music"
             : b == 7 ? "Start"
             : b == 4 ? "Left orange"
                      : "Right orange",
             x, 885, 23, 221, hit ? white : muted);
    }
    box(24, 940, 1232, 2, rule);
    type("Hold left orange to go back", 640, 980, 26, 1111, orange);
}
