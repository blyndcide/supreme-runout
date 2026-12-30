#!/bin/sh
# Put the listed files in one folder. Names must match; no subfolders or guessing.
# copy 'source filename' 'destination folder' ['filename used by the remap']
set -eu

files() {
    # BIOS
    copy 'naomi.zip' 'bios'
    copy 'awbios.zip' 'bios'
    copy 'dc_boot.bin' 'bios'
    copy 'dc_flash.bin' 'bios'
    copy 'scph5500.bin' 'bios'
    copy 'scph5501.bin' 'bios'
    copy 'scph5502.bin' 'bios'

    # Dreamcast, NAOMI and Atomiswave
    copy 'ftspeed.zip' 'dreamcast/Faster Than Speed (Atomiswave)'
    copy 'maxspeed.zip' 'dreamcast/Maximum Speed (Atomiswave)'
    copy 'jambo.zip' 'dreamcast/Jambo! Safari (NAOMI)'
    copy 'crzytaxi.zip' 'dreamcast/Crazy Taxi (NAOMI)'
    copy '4wheelthunder.chd' 'dreamcast/4 Wheel Thunder'
    copy 'crazytaxi.chd' 'dreamcast/Crazy Taxi'
    copy 'daytona.chd' 'dreamcast/Daytona USA'
    copy 'eos.chd' 'dreamcast/Exhibition of Speed'
    copy 'f1wrld.chd' 'dreamcast/F1 World Grand Prix II'
    copy 'f355.chd' 'dreamcast/Ferrari F355 Challenge - Passione Rossa'
    copy 'Hydro Thunder (USA).chd' 'dreamcast/Hydro Thunder'
    copy 'pod.chd' 'dreamcast/POD Speedzone'
    copy 'Re-Volt (Dreamcast).chd' 'dreamcast/Re-Volt (Dreamcast)' 'revolt.chd'
    copy 'segagt.chd' 'dreamcast/Sega GT'
    copy 'sonicr.cdi' 'dreamcast/Sonic R'
    copy 'sprally.chd' 'dreamcast/South Park Rally'
    copy 'starep1.chd' 'dreamcast/Star Wars Episode I - Racer'
    copy 'td6.chd' 'dreamcast/Test Drive 6 (Dreamcast)'
    copy 'tdlemans.chd' 'dreamcast/Test Drive Le Mans'
    copy 'tdrally.chd' 'dreamcast/Test Drive V-Rally'
    copy 'tokyo.chd' 'dreamcast/Tokyo Xtreme Racer'
    copy 'tokyo2.chd' 'dreamcast/Tokyo Xtreme Racer 2'
    copy 'toyracer.chd' 'dreamcast/Toy Racer'
    copy 'vp.chd' 'dreamcast/Vanishing Point'
    copy 'Wacky Races (Dreamcast).chd' 'dreamcast/Wacky Races (Dreamcast)' 'wackyraces.chd'

    # Nintendo 64
    copy 'AeroGauge.z64' 'n64/AeroGauge'
    copy 'Automobili Lamborghini.z64' 'n64/Automobili Lamborghini'
    copy 'Beetle Adventure Racing.z64' 'n64/Beetle Adventure Racing'
    copy 'Destruction Derby 64.z64' 'n64/Destruction Derby 64'
    copy 'Excitebike 64.z64' 'n64/Excitebike 64'
    copy 'Extreme-G.z64' 'n64/Extreme-G'
    copy 'Extreme-G XG2.z64' 'n64/Extreme-G XG2'
    copy 'F-1 Pole Position 64.z64' 'n64/F-1 Pole Position 64'
    copy 'F-1 World Grand Prix.z64' 'n64/F-1 World Grand Prix'
    copy 'GT 64 - Championship Edition.z64' 'n64/GT 64 - Championship Edition'
    copy 'Hot Wheels Turbo Racing.z64' 'n64/Hot Wheels Turbo Racing (N64)'
    copy 'Hydro Thunder.z64' 'n64/Hydro Thunder (N64)'
    copy 'Iggys Reckin Balls.z64' 'n64/Iggys Reckin Balls'
    copy 'Indy Racing 2000.z64' 'n64/Indy Racing 2000'
    copy 'Jeremy McGrath Supercross 2000.z64' 'n64/Jeremy McGrath Supercross 2000'
    copy 'LEGO Racers.z64' 'n64/LEGO Racers (N64)'
    copy 'MRC - Multi Racing Championship.z64' 'n64/MRC - Multi Racing Championship'
    copy 'Mickeys Speedway USA.z64' 'n64/Mickeys Speedway USA'
    copy 'Micro Machines 64 Turbo.z64' 'n64/Micro Machines 64 Turbo'
    copy 'Monaco Grand Prix.z64' 'n64/Monaco Grand Prix'
    copy 'Monster Truck Madness 64.z64' 'n64/Monster Truck Madness 64'
    copy 'NASCAR 2000.z64' 'n64/NASCAR 2000'
    copy 'NASCAR 99.z64' 'n64/NASCAR 99'
    copy 'Off Road Challenge.z64' 'n64/Off Road Challenge'
    copy 'Penny Racers.z64' 'n64/Penny Racers'
    copy 'Polaris SnoCross.z64' 'n64/Polaris SnoCross'
    copy 'Rally Challenge 2000.z64' 'n64/Rally Challenge 2000'
    copy 'Re-Volt.z64' 'n64/Re-Volt (N64)'
    copy 'Road Rash 64.z64' 'n64/Road Rash 64'
    copy 'Roadsters Trophy.z64' 'n64/Roadsters Trophy'
    copy 'Rush 2 - Extreme Racing USA.z64' 'n64/Rush 2 - Extreme Racing USA'
    copy 'S.C.A.R.S.z64' 'n64/S.C.A.R.S'
    copy 'San Francisco Rush - Extreme Racing.z64' 'n64/San Francisco Rush - Extreme Racing'
    copy 'San Francisco Rush 2049.z64' 'n64/San Francisco Rush 2049'
    copy 'South Park Rally.z64' 'n64/South Park Rally (N64)'
    copy 'Star Wars Episode I - Racer.z64' 'n64/Star Wars Episode I - Racer (N64)'
    copy 'Stunt Racer 64.z64' 'n64/Stunt Racer 64'
    copy 'Supercross 2000.z64' 'n64/Supercross 2000'
    copy 'Top Gear Hyper Bike.z64' 'n64/Top Gear Hyper-Bike'
    copy 'Top Gear Overdrive.z64' 'n64/Top Gear Overdrive'
    copy 'Top Gear Rally.z64' 'n64/Top Gear Rally'
    copy 'Top Gear Rally 2.z64' 'n64/Top Gear Rally 2'
    copy 'V-Rally Edition 99.z64' 'n64/V-Rally Edition 99'
    copy 'Wave Race 64.z64' 'n64/Wave Race 64'
    copy 'Wipeout 64.z64' 'n64/Wipeout 64'
    copy 'World Driver Championship.z64' 'n64/World Driver Championship'
    copy 'calspeed.z64' 'n64/California Speed'
    copy 'crusnext.z64' 'n64/Cruisn Exotica'
    copy 'crusnwrld.z64' 'n64/Cruisn World'
    copy 'diddyracing.z64' 'n64/Diddy Kong Racing'
    copy 'fzerox.z64' 'n64/F-Zero X'
    copy 'mk64.z64' 'n64/Mario Kart 64'
    copy 'rr64.z64' 'n64/Ridge Racer 64'

    # PlayStation
    copy 'Bomberman Fantasy Race (USA).chd' 'ps1/Bomberman Fantasy Race'
    copy 'Burning Road (USA).chd' 'ps1/Burning Road'
    copy 'CTR - Crash Team Racing (USA).chd' 'ps1/CTR - Crash Team Racing'
    copy 'Chocobo Racing (USA).chd' 'ps1/Chocobo Racing'
    copy 'Colin McRae Rally (USA).chd' 'ps1/Colin McRae Rally'
    copy 'Colin McRae Rally 2.0 (USA) (En,Fr,Es).chd' 'ps1/Colin McRae Rally 2.0'
    copy 'Destruction Derby (USA).chd' 'ps1/Destruction Derby'
    copy 'Destruction Derby Raw (USA).chd' 'ps1/Destruction Derby Raw'
    copy 'Disney-Pixar Toy Story Racer (USA).chd' 'ps1/Disney-Pixar Toy Story Racer'
    copy 'Driver.PBP' 'ps1/Driver'
    copy 'F1 2000 (USA).chd' 'ps1/F1 2000'
    copy 'Felony 11-79 (USA).chd' 'ps1/Felony 11-79'
    copy 'Firebugs (Europe) (En,Fr,De,Es,It,Nl,Pt,Sv,No,Da,Fi).chd' 'ps1/Firebugs'
    copy 'Formula 1 (USA).chd' 'ps1/Formula 1'
    copy 'Formula 1 Championship Edition (USA) (En,Fr,De,Es,It).chd' 'ps1/Formula 1 Championship Edition'
    copy 'Formula One 2000 (USA).chd' 'ps1/Formula One 2000'
    copy 'Formula One 2001 (Europe) (En,Fi).chd' 'ps1/Formula One 2001'
    copy 'Formula One 99 (USA) (En,Fr,Es).chd' 'ps1/Formula One 99'
    copy 'Gran Turismo (USA) (v1.1).chd' 'ps1/Gran Turismo'
    copy 'Gran Turismo 2 (USA) (Arcade Mode) (v1.1).chd' 'ps1/Gran Turismo 2 (Arcade Mode)'
    copy 'Gran Turismo 2 (USA) (Simulation Mode) (v1.2).chd' 'ps1/Gran Turismo 2 (Simulation Mode)'
    copy 'Hot Wheels.chd' 'ps1/Hot Wheels Turbo Racing'
    copy 'Jarrett & Labonte Stock Car Racing (USA).chd' 'ps1/Jarrett and Labonte Stock Car Racing'
    copy 'LEGO Racers (USA) (En,Fr,De,Es,It,Nl,Sv,No,Da,Fi).chd' 'ps1/LEGO Racers'
    copy 'Michelin Rally Masters - Race of Champions (USA) (En,Fr,Es).chd' 'ps1/Michelin Rally Masters - Race of Champions'
    copy 'NASCAR 98 (Europe).chd' 'ps1/NASCAR 98'
    copy 'NASCAR Rumble (USA).chd' 'ps1/NASCAR Rumble'
    copy 'Need for Speed - High Stakes (USA).chd' 'ps1/Need for Speed - High Stakes'
    copy 'Need for Speed - Porsche Unleashed (USA).chd' 'ps1/Need for Speed - Porsche Unleashed'
    copy 'Need for Speed - V-Rally (USA).chd' 'ps1/Need for Speed - V-Rally'
    copy 'Need for Speed - V-Rally 2 (USA).chd' 'ps1/Need for Speed - V-Rally 2'
    copy 'Need for Speed II (USA).chd' 'ps1/Need for Speed II'
    copy 'NFS3.chd' 'ps1/Need for Speed III - Hot Pursuit'
    copy 'R4 - Ridge Racer Type 4 (USA).chd' 'ps1/R4 - Ridge Racer Type 4'
    copy 'RC Revenge (USA).chd' 'ps1/RC Revenge'
    copy 'Racing (USA) (En,Fr,Es).chd' 'ps1/Racing (A1 Games)'
    copy 'Rage Racer (USA).chd' 'ps1/Rage Racer'
    copy 'Re-Volt (PS1).chd' 'ps1/Re-Volt (PS1)' 'Re-Volt (USA).chd'
    copy 'Ridge Racer (USA).chd' 'ps1/Ridge Racer'
    copy 'Ridge Racer Revolution (USA).chd' 'ps1/Ridge Racer Revolution'
    copy 'Road & Track Presents - The Need for Speed (USA).chd' 'ps1/Road and Track Presents - The Need for Speed'
    copy 'Rollcage (USA).chd' 'ps1/Rollcage'
    copy 'Rollcage Stage II (Europe) (En,Fr,De,Es,It).chd' 'ps1/Rollcage Stage II'
    copy 'Runabout 2 (USA).chd' 'ps1/Runabout 2'
    copy 'Rush Hour (USA).chd' 'ps1/Rush Hour'
    copy 'Speed Freaks (Europe).chd' 'ps1/Speed Freaks'
    copy 'TNN Motorsports HardCore TR (USA).chd' 'ps1/TNN Motorsports HardCore TR'
    copy 'TOCA 2 Touring Car Challenge (USA) (En,Fr,Es).chd' 'ps1/TOCA 2 Touring Car Challenge'
    copy 'TOCA World Touring Cars (Europe) (En,Fr,De).chd' 'ps1/TOCA World Touring Cars (Europe)'
    copy 'Test Drive 6 (PS1).chd' 'ps1/Test Drive 6 (PS1)' 'Test Drive 6 (USA).chd'
    copy 'Wacky Races (PS1).chd' 'ps1/Wacky Races (PS1)' 'Wacky Races (Europe) (En,Fr,De,Es,It,Nl).chd'
    copy 'Walt Disney World Quest - Magical Racing Tour (USA).chd' 'ps1/Walt Disney World Quest - Magical Racing Tour'
    copy 'WipEout (USA).chd' 'ps1/WipEout'
    copy 'WipEout 3 (USA).chd' 'ps1/WipEout 3'
    copy 'Wipeout XL (USA).chd' 'ps1/Wipeout XL'
    copy 'Woody Woodpecker Racing (USA).chd' 'ps1/Woody Woodpecker Racing'

    # PSP
    copy 'burnout.iso' 'psp/Burnout Legends'

    # FinalBurn Neo
    copy 'bigrun.zip' 'fbneo/Big Run'
    copy 'f1en.zip' 'fbneo/F1 Exhaust Note'
    copy 'fullthrl.zip' 'fbneo/Full Throttle'
    copy 'hangon1.zip' 'fbneo/Hang-On'
    copy 'hangonjr.zip' 'fbneo/Hang-On Jr'
    copy 'hotchase.zip' 'fbneo/Hot Chase'
    copy 'konamigt.zip' 'fbneo/Konami GT'
    copy 'pdrift.zip' 'fbneo/Power Drift'
    copy 'slipstrmh.zip' 'fbneo/Slip Stream'
    copy 'shangon.zip' 'fbneo/Super Hang-On'
    copy 'suzuka8h.zip' 'fbneo/Suzuka 8 Hours'
    copy 'outrun.zip' 'fbneo/Out Run (Rev B)'
    copy 'orunners.zip' 'fbneo/OutRunners (World)'
    copy 'radr.zip' 'fbneo/Rad Rally (World)'

    # MAME 2003
    copy 'wgp.zip' 'mame2003/World Grand Prix'
    copy 'spyhunt2.zip' 'mame2003/Spy Hunter II'
    copy 'csprint.zip' 'mame2003/Championship Sprint'
    copy 'offroad.zip' 'mame2003/Super Off Road'
    copy 'superchs.zip' 'mame2003/Super Chase - Criminal Termination'
    copy 'wecleman.zip' 'mame2003/WEC Le Mans 24'
    copy 'chasehq.zip' 'mame2003/Chase H.Q'
    copy 'contcirc.zip' 'mame2003/Continental Circus'
    copy 'dblaxle.zip' 'mame2003/Double Axle'
    copy 'namco51.zip' 'mame2003/Pole Position'
    copy 'namco52.zip' 'mame2003/Pole Position'
    copy 'namco53.zip' 'mame2003/Pole Position'
    copy 'namco54.zip' 'mame2003/Pole Position'
    copy 'namco62.zip' 'mame2003/Pole Position'
    copy 'polepos.zip' 'mame2003/Pole Position'
    copy 'polepos1.zip' 'mame2003/Pole Position'
    copy 'polepos2.zip' 'mame2003/Pole Position'
    copy 'poleposa.zip' 'mame2003/Pole Position'
    copy 'poleps2a.zip' 'mame2003/Pole Position'
    copy 'poleps2b.zip' 'mame2003/Pole Position'
    copy 'namco51.zip' 'mame2003/Pole Position II'
    copy 'namco52.zip' 'mame2003/Pole Position II'
    copy 'namco53.zip' 'mame2003/Pole Position II'
    copy 'namco54.zip' 'mame2003/Pole Position II'
    copy 'namco62.zip' 'mame2003/Pole Position II'
    copy 'polepos.zip' 'mame2003/Pole Position II'
    copy 'polepos1.zip' 'mame2003/Pole Position II'
    copy 'polepos2.zip' 'mame2003/Pole Position II'
    copy 'poleposa.zip' 'mame2003/Pole Position II'
    copy 'poleps2a.zip' 'mame2003/Pole Position II'
    copy 'poleps2b.zip' 'mame2003/Pole Position II'
}

copy() {
    src=$folder/$1
    dest=$card/$2/${3:-$1}
    [ -f "$src" ] && [ ! -L "$src" ] || return 0
    [ ! -L "$dest" ] || return 0
    if [ -e "$dest" ]; then
        [ -f "$dest" ] && [ ! -s "$dest" ] || return 0
    fi
    if [ ! -s "$src" ]; then
        echo "Empty source file: $src" >&2
        exit 1
    fi
    [ ! -L "$card/${2%%/*}" ] && [ ! -L "$card/$2" ] || return 0
    if [ "$mode" = preview ]; then
        printf '%s -> %s/%s\n' "$1" "$2" "${3:-$1}"
        count=$((count + 1))
        return 0
    fi
    printf 'Copying %s\n' "$1"
    mkdir -p "$card/$2"
    partial=$(mktemp "$card/$2/.copy-XXXXXXXX")
    size=$(wc -c < "$src")
    cp "$src" "$partial"
    actual=$(wc -c < "$partial")
    if [ "$actual" -ne "$size" ] || [ "$size" -eq 0 ]; then
        echo "Incomplete copy: $dest" >&2
        exit 1
    fi
    if [ -f "$dest" ] && [ ! -L "$dest" ] && [ ! -s "$dest" ]; then
        mv -f "$partial" "$dest"
    else
        mv -n "$partial" "$dest"
    fi
    [ ! -e "$partial" ] || exit 1
    partial=''
    printf '%s:%s\n' "$size" "$2/${3:-$1}" >> "$manifest"
}

card=$(cd -- "$(dirname -- "$0")" && pwd -P)
if [ ! -f "$card/games.json" ] || [ -e "$card/../.git" ]; then
    echo 'Run this script beside games.json on the GAMES partition.'; exit 1
fi
printf 'Folder containing your games and BIOS files: '
IFS= read -r folder
[ -d "$folder" ] || { echo 'Folder not found.'; exit 1; }
folder=$(cd -- "$folder" && pwd -P)
case "$folder/" in "$card/"*) echo 'Choose a folder outside GAMES.'; exit 1 ;; esac
mode=preview
count=0
files
[ "$count" -gt 0 ] || { echo 'No new matching files.'; exit 0; }
printf 'Copy %s files to %s? [y/N] ' "$count" "$card"
IFS= read -r answer
case $answer in y|Y|yes|Yes) ;; *) exit 0 ;; esac
partial=''
manifest=$(mktemp "${TMPDIR:-/tmp}/runout-XXXXXXXX")
trap 'rm -f "$manifest"; if [ -n "$partial" ]; then rm -f "$partial"; fi' EXIT
mode=copy
files
echo 'Finishing writes to SD card. Do not remove...'
# On Linux use syncfs so filesystem write errors reach the caller.
flush_card() {
    if sync --help 2>&1 | grep -q -- '--file-system'; then
        sync -f "$card"
    else
        sync
    fi
}
if ! flush_card; then
    echo 'Failed to flush writes. Check your SD card.' >&2
    exit 1
fi
echo 'Verifying copied files...'
verified=0
while IFS=: read -r expected path; do
    dest=$card/$path
    if [ ! -f "$dest" ] || [ -L "$dest" ] || ! actual=$(wc -c < "$dest") || [ "$actual" -ne "$expected" ]; then
        echo "Verification failed: $dest" >&2
        exit 1
    fi
    verified=$((verified + 1))
done < "$manifest"
if [ "$verified" -ne "$count" ]; then
    echo 'Not all selected files were verified. Check your card and source folder.' >&2
    exit 1
fi
echo 'Done. You may now safely eject the SD card.'
