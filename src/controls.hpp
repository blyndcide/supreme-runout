#pragma once
#include <array>
#include <cerrno>
#include <sstream>

// This header is shared by the cabinet and the desktop catalog tests. The
// first number is the controller type. Remaining IDs follow the physical
// cabinet order below. Input order is independent of the order in the rmp.
namespace controls {
// The optional last slot is the yellow Music button when pressed alone.
using Mapping = array<int, 10>;
const char *const names[] = {"Wheel",      "Gas",         "Brake",        "Shifter up", "Shifter down",
                             "Red button", "Left orange", "Right orange", "Start", "Music"};
const char *const keys[] = {"input_libretro_device_p1", "input_player1_btn_r2",   "input_player1_btn_l2",
                            "input_player1_btn_up",     "input_player1_btn_down", "input_player1_btn_x",
                            "input_player1_btn_b",      "input_player1_btn_a",    "input_player1_btn_start",
                            "input_player1_btn_y"};
const map<string, string> directories = {{"fbneo", "FinalBurn Neo"},       {"dreamcast", "FlycastLite"},
                                         {"mame2003", "MAME 2003 (0.78)"}, {"n64", "Mupen64Plus-Next"},
                                         {"ps1", "PCSX-ReARMed"},          {"psp", "PPSSPP"}};
struct Guide {
    array<string, size(names)> actions{};
    string tip, year, platform;
    bool matched = false;
    bool standard = false;
};
inline bool remap(const string &path, Mapping &ids) {
    ifstream f(path);
    if (!f) return false;
    string line;
    array<bool, size(keys)> seen{};
    while (getline(f, line)) {
        if (line.size() > 1024) return false;
        istringstream s(line);
        string key, eq;
        if (!(s >> key)) continue;
        if (key == "#include") return false;
        if (key[0] == '#') continue;
        if (key.find("input_player1_") != 0 && key != "input_libretro_device_p1" &&
            key != "input_remap_port_p1")
            continue;
        int value;
        if (!(s >> eq) || eq != "=") return false;
        s >> ws;
        bool quote = s.peek() == '"';
        if (quote) s.get();
        if (!(s >> value) || (quote && s.get() != '"')) return false;
        s >> ws;
        if (!s.eof() && s.peek() != '#') return false;
        if (key == "input_player1_analog_dpad_mode" || key == "input_remap_port_p1") {
            if (value != 0) return false;
        } else if (key.find("input_player1_stk_") == 0)
            return false;
        for (size_t i = 0; i < size(keys); i++)
            if (key == keys[i]) {
                if (seen[i] || (!i ? value < 1 : value < -1 || value > 23)) return false;
                seen[i] = true;
                ids[i] = value;
            }
    }
    return !f.bad();
}
inline string pad(int id) {
    static const char *labels[] = {"B",
                                   "Y",
                                   "Select",
                                   "Start",
                                   "Up",
                                   "Down",
                                   "Left",
                                   "Right",
                                   "A",
                                   "X",
                                   "L",
                                   "R",
                                   "L2",
                                   "R2",
                                   "L3",
                                   "R3",
                                   "Stick right",
                                   "Stick left",
                                   "Stick down",
                                   "Stick up",
                                   "R stick right",
                                   "R stick left",
                                   "R stick down",
                                   "R stick up"};
    return id < 0 || id >= int(size(labels)) ? "Unassigned" : labels[id];
}
inline Guide lookup(const Game &g, const string &root, const nlohmann::json &doc) {
    Guide out;
    if (g.rom.empty()) return out;
    string system = folded(g.rom.substr(0, g.rom.find('/'))), file = g.rom.substr(g.rom.rfind('/') + 1);
    string stem = file.substr(0, file.rfind('.'));
    const string &dir = directories.at(system);
    const string game = system + "/" + folded(file);
    for (const auto &p : platforms)
        if (system == p.folder) out.platform = p.system;
    const bool arcade = system == "dreamcast" && folded(file.substr(file.rfind('.') + 1)) == "zip";
    if (system == "dreamcast") out.platform = arcade ? "Flycast arcade" : "Dreamcast";
    // Flycast ZIPs need a coin input. Only the fallback differs. All
    // player saves stay in FlycastLite, just as in config_load_remap().
    const string defaults = arcade ? "FlycastArcade" : dir;

    // Match the packaged RetroArch config_load_remap(). It loads one file,
    // never a folder-name remap. Unset buttons map to themselves. Leave the
    // device unknown until a file specifies it so defaults cannot claim a
    // title-specific driving action.
    Mapping ids = {-1, 13, 12, 4, 5, 9, 0, 8, 3, 1};
    bool valid = true;
    const bool reserved = folded(stem) == folded(dir) || stem.find('~') != string::npos;
    const string gameRemap = reserved ? "games/" + stem : stem;
    for (const auto &name : {dir + "/" + gameRemap, defaults + "/" + defaults}) {
        string path = root + "/ControlRemaps/" + name + ".rmp";
        struct stat st;
        if (lstat(path.c_str(), &st)) {
            if (errno == ENOENT) continue;
            valid = false;
            break;
        }
        valid = S_ISREG(st.st_mode) && st.st_size <= 65536 && remap(path, ids);
        break;
    }
    // A game override may also rebind physical controls outside the remap.
    int sonicAxes = 0, menuAxes = 0;
    bool fullTurn = false;
    const bool sonic = game == "dreamcast/sonicr.cdi";
    const bool world = game == "n64/crusnwrld.z64";
    bool menuDown = false;
    const auto path = root + "/GameOverrides/" + dir + "/" + stem + ".cfg";
    struct stat st;
    if (lstat(path.c_str(), &st)) {
        if (errno != ENOENT) valid = false;
    } else if (!S_ISREG(st.st_mode) || st.st_size > 65536) {
        valid = false;
    } else {
        ifstream cfg(path);
        string line;
        if (!cfg) valid = false;
        while (getline(cfg, line)) {
            if (!line.empty() && line.back() == '\r') line.pop_back();
            auto first = line.find_first_not_of(" \t");
            if (first == string::npos) continue;
            if (!line.compare(first, 8, "#include")) valid = false;
            if (line.compare(first, 6, "input_")) continue;
            if (sonic && line == "input_player1_l_axis = \"+2\"")
                sonicAxes |= 1;
            else if (sonic && line == "input_player1_r_axis = \"+2\"")
                sonicAxes |= 2;
            else if (world && line == "input_player1_l_y_plus_btn = \"h0right\"")
                menuDown = true;
            else if (system == "ps1" && line == "input_player1_left_axis = \"-0\"")
                menuAxes |= 1;
            else if (system == "ps1" && line == "input_player1_right_axis = \"+0\"")
                menuAxes |= 2;
            else if (system == "ps1" && line == "input_axis_threshold = \"0.940000\"")
                fullTurn = true;
            else
                valid = false;
        }
        if (cfg.bad()) valid = false;
    }
    if (sonic && sonicAxes != 3) valid = false;
    if (world && !menuDown) valid = false;
    if ((menuAxes || fullTurn) && menuAxes != 3) valid = false;
    try {
        // Show controller names only for a known device and exact mapping.
        // A game saved with unchanged defaults still gets the same guide.
        if (valid && !menuAxes && !doc.at("games").contains(game) && doc.contains("defaults")) {
            const auto &layout = doc.at("defaults").at(defaults);
            if (layout.at("map") == ids) {
                auto labels = layout.at("actions").get<array<string, 9>>();
                out.tip = layout.at("tip").get<string>();
                out.actions[0] = "Left stick X";
                copy(labels.begin(), labels.end(), out.actions.begin() + 1);
                out.standard = true;
                return out;
            }
        }
        const auto &entry = doc.at("games").at(game);
        if (arcade) out.platform = folded(stem) == "ftspeed" || folded(stem) == "maxspeed" ? "Atomiswave" : "NAOMI";
        if (entry.contains("year")) out.year = to_string(entry.at("year").get<int>());
        const auto &profile = doc.at("profiles").at(entry.at("profile").get<string>());
        // Older profiles describe only the eight game inputs. If a game
        // uses Music, a player edit to Y must also invalidate the guide.
        auto expected = profile.at("map");
        const bool music = profile.contains("music");
        expected.push_back(music ? profile.at("music").at("id").get<int>() : ids.back());
        if (valid && expected == ids) {
            auto actions = profile.at("actions").get<array<string, 8>>();
            if (music) out.actions.back() = profile.at("music").at("action").get<string>();
            out.tip = fullTurn ? entry.value("turnTip", "Turn the wheel fully in menus.") : entry.value("tip", "");
            out.actions[0] = menuAxes ? "Steer / browse menus" : "Steer";
            copy(actions.begin(), actions.end(), out.actions.begin() + 1);
            out.matched = true;
            return out;
        }
    } catch (const exception &) { /* Unknown games and missing profiles remain playable. */
    }
    if (valid) {
        out.actions[0] = menuAxes ? "Left stick X + D-pad" : "Left stick X";
        for (size_t i = 1; i < ids.size(); i++) out.actions[i] = pad(ids[i]);
        // The MAME 2003 core override additionally routes both pedals to
        // negative right-stick axes for its analog pedal inputs.
        if (system == "mame2003") {
            out.actions[1] = "R stick up" + (ids[1] < 0 ? "" : " + " + out.actions[1]);
            out.actions[2] = "R stick left" + (ids[2] < 0 ? "" : " + " + out.actions[2]);
        }
        out.tip = "RetroPad buttons shown. Check the game for actions.";
    } else
        out.tip = "This game has no matching cabinet guide.";
    return out;
}
inline nlohmann::json data(const string &path) {
    ifstream file(path);
    return file ? nlohmann::json::parse(file, nullptr, false) : nlohmann::json{};
}
} // namespace controls
