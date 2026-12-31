# OutRun cabinet controls

The guide before each game shows the controls for that version. Push the shifter **up** or pull it **down**. The red button on top of the shifter is a separate input.

| Game | Shifter up | Shifter down | Red | Left orange | Right orange |
| --- | --- | --- | --- | --- | --- |
| Road Rash 64 | Kick | Tap to punch, hold to swing a weapon | Wheelie or confirm | Menu up | Menu down |
| Mario Kart 64 | Hop or drift | Use item | Camera zoom | Stick up | Stick down |
| Diddy Kong Racing | Drift or hop | Weapon or horn | Change view | Stick up | Stick down |
| Wipeout 64 | Left air brake | Right air brake | Discard weapon | Menu up | Menu down |
| Crash Team Racing | Hop or drift (R1) | Use item | Menu up | Hop or drift (L1) | Reverse or menu down |
| Toy Story Racer (PS1) | D-pad up | D-pad down | New Game or use power-up (Triangle) | — | Circle or brake |
| Crazy Taxi (Dreamcast) | Drive or back (B) | Reverse (A) | Change view | Menu down | Select or reverse (A) |
| Crazy Taxi (NAOMI) | Drive | Reverse | Change view | Insert coin | — |
| South Park Rally (Dreamcast) | Cycle pickups | Use pickup | Throw race item | Menu up | Menu down |
| South Park Rally (N64) | D-pad up | D-pad down | Use pickup | Reverse or back | Cycle pickups |
| OutRunners | Downshift | Upshift | Change music | Insert coin | Brake |

## Controls that work together

- **Crazy Taxi** — Tap red while driving to change views. On Dreamcast, each tap cycles through first-person, TV and chase views. On NAOMI, left orange inserts a coin and Start begins the game.
- **Cruis’n World** — Tap red to zoom in. From inside the car, pull the shifter down once to see the car again and twice for the farthest view. The shifter still moves through menus. Yellow Music changes the radio station.
- **Mario Kart 64** — Hold right orange and pull the shifter down to fire a shell backward.
- **Crash Team Racing** — Hold the shifter up while steering into a drift. Tap left orange as the boost meter fills. Each control operates a different shoulder button.
- **Toy Story Racer** — Press red for New Game, then tap gas for 1 Player. For other prompts, use gas for X, brake for Square and right orange for Circle.
- **Wipeout 64** — Both air brakes are on the shifter. The brake pedal fires a weapon.
- **OutRunners** — The pedal and right orange operate the same brake. In **Driver** the brake pedal slows the car and left orange operates a separate handbrake.
- **Gran Turismo 2** — In Arcade, left orange operates the emergency brake. Stop and hold yellow Music to reverse. In Simulation, red operates the emergency brake and left orange reverses.

When the guide lists **Music**, use it alone for the action shown. The [cabinet shortcuts](README.md#remap-controls) still use Music. Holding it before pressing the other button can also trigger the game's action.

## Dreamcast menus

In these games, use the **shifter** to move the highlight, **red (A)** to select and **left orange (B)** to go back. The same buttons perform these actions while driving.

| Game | Red | Left orange | Right orange | Music |
| --- | --- | --- | --- | --- |
| 4 Wheel Thunder | Nitro | Handbrake | Shift down | Shift up |
| Exhibition of Speed | Shift down | Change view | Shift up | — |
| F1 World Grand Prix II | Shift up | Look back | Shift down | Change view |
| Ferrari F355 Challenge | Shift up | Select assist | Shift down | Toggle assist |
| Hydro Thunder | Boost | Back | Change view | — |
| POD Speedzone | Boost | Use power-up | Handbrake | Change view |
| Re-Volt | Fire weapon | Change view | Flip car | — |
| Sega GT | Shift up | Handbrake | Shift down | — |
| Test Drive V-Rally | Shift up | Shift down | Handbrake | — |
| Tokyo Xtreme Racer 2 | Shift up | Challenge rival | Shift down | Change view |

In **Crazy Taxi**, tap **left orange** for down, **Music** for up and **right orange** to select or save. Shift up to go back. Right orange and shifter down both send A, so either one engages Reverse while driving.

## Games you add

If a game has no preset, the launch guide shows the controller buttons it receives. These are starting points for racing games. Actual actions depend on the game. The wheel sends horizontal analog steering and Start stays Start.

| System | Gas / brake | Shifter up / down | Red | Left / right orange | Music |
| --- | --- | --- | --- | --- | --- |
| Dreamcast discs | R / L triggers | D-pad up / down | A | B / X | Y |
| NAOMI and Atomiswave ZIPs | R / L triggers | Up / down | Button 2 | Coin / Button 1 | Button 3 |
| FinalBurn Neo | R2 / L2 | L / R | Y | Coin / B | A |
| MAME 2003 | Pedals 1 / 2 and buttons 1 / 2 | Joystick up / down | Button 4 | Coin / Button 3 | Button 5 |
| Nintendo 64 | A / B | R / Z | C-Up | Stick up / down | C-Down |
| PlayStation | Cross / Square | D-pad up / down | Circle | Triangle / R1 | L1 |
| PSP | Cross / Square | L / R | Circle | D-pad up / down | Triangle |

Try the orange buttons to move through menus on N64 and PSP. On Dreamcast and PlayStation, try the shifter. For arcade games insert a coin with left orange, then press Start. If a game needs different controls, [remap it in RetroArch](README.md#remap-controls). The changes save for that game when you exit.

## How we adapt the cabinet workbook

1. Match the game and platform in the Ridge Racer and OutRun PC list, then check the full games list. The workbook covers 84 of the 156 presets, including regional equivalents. Ten matching entries have no control notes. Use the game's default controller screen and core inputs to fill gaps.
2. Check the notes against the cabinet's working controls. On the [OutRun kit](https://www.buystuffarcades.com/pages/ridge-racer-outrun-mod-kit-configuration) B is left orange and A is right orange. Some rows use [other encoder labels](https://www.buystuffarcades.com/pages/racing-and-yoke-encoder-board-cheat-sheet). In both versions of Crazy Taxi, keep up for Drive and down for Reverse. The Dreamcast disc uses B for Drive and A for Reverse.
3. Check the default settings on a clean launch. Some entries assume a custom save or extra buttons. Keep volume and cabinet shortcuts available. If an action is uncertain, show the original controller button in the guide.
4. Compare what the emulated controller receives. In PCSX-ReARMed, RetroPad B and R2 can both send neGcon I. Y and L2 can both send II. Record intentional duplicates in [the control tests](tests/controls.py).
5. Update the [remap](GAMES/ControlRemaps) and [guide](SYSTEM/sdl/controls.json) together. See the [field order](BUILD.md#selector-and-controls). Run `make test` and, with the cabinet build environment, `make test-panel`. Check initial prompts, menus, reverse, actions under throttle and pause in the game. Input tests alone cannot establish how the game plays.
