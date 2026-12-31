#pragma once
#include <array>
#include <sstream>

// This header is shared by the cabinet and the desktop catalog tests. The
// first number is the controller type. Remaining IDs follow the physical
// cabinet order below. Input order is independent of the order in the rmp.
namespace controls {
using Mapping = array<int, 9>;
const char *const names[] = {"Wheel",      "Gas",         "Brake",        "Shifter up", "Shifter down",
                             "Red button", "Left orange", "Right orange", "Start"};
const char *const keys[] = {"input_libretro_device_p1", "input_player1_btn_r2",   "input_player1_btn_l2",
                            "input_player1_btn_up",     "input_player1_btn_down", "input_player1_btn_x",
                            "input_player1_btn_b",      "input_player1_btn_a",    "input_player1_btn_start"};
const map<string, string> directories = {{"fbneo", "FinalBurn Neo"},       {"dreamcast", "FlycastLite"},
                                         {"mame2003", "MAME 2003 (0.78)"}, {"n64", "Mupen64Plus-Next"},
                                         {"ps1", "PCSX-ReARMed"},          {"psp", "PPSSPP"}};
struct Guide {
    array<string, 9> actions{};
    string tip, year, platform;
    bool matched = false;
};
inline bool remap(const string &path, Mapping &ids) {
    ifstream f(path);
    string line;
    bool device = false;
    while (getline(f, line)) {
        if (line.size() > 1024) return false;
        istringstream s(line);
        string key, eq;
        if (!(s >> key) || key[0] == '#') continue;
        if (key.find("input_player1_") != 0 && key != "input_libretro_device_p1" &&
            key != "input_remap_port_p1")
            continue;
        int value;
        if (!(s >> eq) || eq != "=") return false;
        s >> ws;
        bool quote = s.peek() == '"';
        if (quote) s.get();
        if (!(s >> value) || (quote && s.get() != '"')) return false;
        if (key == "input_player1_analog_dpad_mode" || key == "input_remap_port_p1") {
            if (value != 0) return false;
        } else if (key.find("input_player1_stk_") == 0)
            return false;
        for (int i = 0; i < 9; i++)
            if (key == keys[i]) {
                ids[i] = value;
                if (!i) device = true;
            }
    }
    return device && !f.bad();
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
    return id < 0 || id >= int(size(labels)) ? "" : labels[id];
}
inline Guide lookup(const Game &g, const string &root, const nlohmann::json &doc) {
    Guide out;
    if (g.rom.empty()) return out;
    string system = folded(g.rom.substr(0, g.rom.find('/'))), file = g.rom.substr(g.rom.rfind('/') + 1);
    string stem = file.substr(0, file.rfind('.'));
    string dir = directories.at(system);
    out.platform =
        system == "dreamcast"
            ? (folded(file).find(".zip") == string::npos
                   ? "Dreamcast"
                   : (folded(stem) == "ftspeed" || folded(stem) == "maxspeed" ? "Atomiswave" : "NAOMI"))
            : dir;
    for (const auto &p : platforms)
        if (system == p.folder && system != "dreamcast") out.platform = p.system;
    Mapping ids = {1, 13, 12, 4, 5, 9, 0, 8, 3};
    bool valid = false;
    for (const string &name : {stem, g.title, dir}) {
        string path = root + "/ControlRemaps/" + dir + "/" + name + ".rmp";
        struct stat st;
        if (lstat(path.c_str(), &st)) continue;
        valid = S_ISREG(st.st_mode) && st.st_size <= 65536 && remap(path, ids);
        break;
    }
    // A game override may also rebind physical controls outside the remap.
    int sonicAxes = 0;
    for (const string &overrideName : {stem, g.title, dir}) {
        const auto path = root + "/GameOverrides/" + dir + "/" + overrideName + ".cfg";
        struct stat st;
        if (lstat(path.c_str(), &st)) continue;
        if (!S_ISREG(st.st_mode) || st.st_size > 65536) {
            valid = false;
            break;
        }
        ifstream cfg(path);
        string line;
        if (!cfg) valid = false;
        while (getline(cfg, line)) {
            auto first = line.find_first_not_of(" \t");
            if (first == string::npos || line.compare(first, 6, "input_")) continue;
            if (folded(file) == "sonicr.cdi" && line == "input_player1_l_axis = \"+2\"")
                sonicAxes |= 1;
            else if (folded(file) == "sonicr.cdi" && line == "input_player1_r_axis = \"+2\"")
                sonicAxes |= 2;
            else
                valid = false;
        }
    }
    if (folded(file) == "sonicr.cdi" && sonicAxes != 3) valid = false;
    try {
        const auto &entry = doc.at("games").at(system + "/" + folded(file));
        if (entry.contains("year")) out.year = to_string(entry.at("year").get<int>());
        const auto &profile = doc.at("profiles").at(entry.at("profile").get<string>());
        if (valid && profile.at("map") == ids) {
            auto actions = profile.at("actions").get<array<string, 8>>();
            out.tip = entry.value("tip", "");
            out.actions[0] = "Steer";
            copy(actions.begin(), actions.end(), out.actions.begin() + 1);
            out.matched = true;
            return out;
        }
    } catch (const exception &) { /* Unknown games and missing profiles remain playable. */
    }
    if (valid) {
        out.actions[0] = "Left stick X";
        for (int i = 1; i < 9; i++) out.actions[i] = pad(ids[i]);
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
