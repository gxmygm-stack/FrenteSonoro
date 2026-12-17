# Frente Sonoro

[Español](README.md) · **English** · [简体中文](README_zh.md)

**A 3D combined-arms war audio game, designed to be played entirely without looking at the screen.**

Infantry, armour, aircraft, helicopters and ships share the same battlefield in the Second World War and the Vietnam War. Everything is played by ear: binaural sound, speech through your screen reader, braille display support and orientation aids for every mechanic.

- **Version:** 1.4.11
- **Platform:** Windows 10 and 11, 64-bit, portable (no installation)
- **Languages:** Spanish, English and Simplified Chinese (interface and main documentation; the recorded voices are still in Spanish and English)
- **Author:** Héctor J. Benítez Corredera
- **Licence:** non-commercial use crediting the project (code PolyForm Noncommercial 1.0.0; content CC BY-NC-SA 4.0)
- **Download:** [releases page](https://github.com/hxebolax/FrenteSonoro/releases/latest)

Frente Sonoro is an original game inspired by the scale of large combined-arms battles. It uses no maps, sounds, logos, characters or code from any commercial game.

## Contents

**For players**

- [What's new in 1.4.11](#whats-new-in-1411)
- [What's new in 1.4.10](#whats-new-in-1410)
- [What's new in 1.4.9](#whats-new-in-149)
- [Get started in five minutes](#get-started-in-five-minutes)
- [Requirements](#requirements)
- [What you will find](#what-you-will-find)
  - [Accessibility out of the box](#accessibility-out-of-the-box)
  - [Sound](#sound)
  - [Realistic physics](#realistic-physics)
  - [Orientation without sight](#orientation-without-sight)
  - [Combat, wounds and platoon](#combat-wounds-and-platoon)
  - [Armies, weapons and vehicles](#armies-weapons-and-vehicles)
  - [Ways to play](#ways-to-play)
  - [Command, logistics and the front](#command-logistics-and-the-front)
  - [Learning to play](#learning-to-play)
  - [Multiplayer and community](#multiplayer-and-community)
  - [Customisation](#customisation)
  - [Creating content and mods](#creating-content-and-mods)
- [Head tracking (OpenTrack)](#head-tracking-opentrack)
- [Main keys](#main-keys)
- [Updates](#updates)
- [Help and documentation for players](#help-and-documentation-for-players)

**For developers**

- [Getting set up](#getting-set-up)
- [Project layout](#project-layout)
- [Architecture at a glance](#architecture-at-a-glance)
- [Tests and verification](#tests-and-verification)
- [Content tools](#content-tools)
- [Protected data and the editor](#protected-data-and-the-editor)
- [Translating](#translating)
- [Building and publishing a release](#building-and-publishing-a-release)
- [Contributing](#contributing)
- [Technical documentation](#technical-documentation)

**Also:** [Credits](#credits) · [Supporting the project](#supporting-the-project) · [Licence](#licence) · [Contributors](#contributors)

---

# For players

## What's new in 1.4.11

Vietnam with the Americans, more Poland, submarines and prisoners of war. Almost all of it asked for on the forum and on GitHub ([full notes](https://github.com/hxebolax/FrenteSonoro/releases/tag/v1.4.11), [what's new for players](data/docs/novedades_en.html), [changelog](CHANGELOG_en.md)):

- **Vietnam with the Americans:** two new campaigns, the Marines and 1970-1972, eleven historical battles, four operations and the Marine Corps in Vietnam army.
- **More Poland:** five battles (Wysoka, Montbard, Lagarde, Narvik and the Pomeranian Wall), three campaign missions and the Polish army of 1940. There are now 89 historical battles and 30 operations.
- **Private soldier missions:** in some missions a named comrade leads, gives you orders by radio and waits for you.
- **Submarines:** from the U-boat to the Gato, with torpedoes at periscope depth; destroyers with sonar and depth charges.
- **Prisoners of war** and **an observer for the mortar**; fallen soldiers' kits can be heard; realistic repairs and enemies going for the leaders, as options.
- **Vehicles:** the BMW R75 sidecar motorcycle and the MG 42 and M45 anti-aircraft guns.
- **Aircraft:** intercepts take off, ground control and an almost rebuilt automatic landing: 72 of 80 test landings and no crashes.
- **Fixes:** the Browning no longer says "eh", tutorials 3, 10 and 12, the beacon to the vehicle and the edge warning.
- **Smaller updates:** from the next version on, only what has changed will be downloaded.

## What's new in 1.4.10

Your squad really obeys in vehicles and the update leaves the game complete and clean, whichever version you come from. Almost all of it asked for on the forum ([full notes](https://github.com/hxebolax/FrenteSonoro/releases/tag/v1.4.10), [what's new for players](data/docs/novedades_en.html), [changelog](CHANGELOG_en.md)):

- **"Get in my vehicle", fixed:** your soldiers get into your vehicle even if another one is closer, and with them on board nobody gets out or takes the wheel on their own (no more soldier getting in and out endlessly).
- **"You drive":** a new order so a soldier of your squad drives or flies your vehicle and takes you where you say, while you shoot.
- **Rifle butt strike** with your long gun (<kbd>Alt</kbd> + <kbd>F</kbd>): knocks down and stuns from the front, takes out from behind.
- **Runways that can be put out of action:** bomb the enemy runway and their planes can't take off until it is repaired.
- **Driving without sight:** the sensor warns of vehicles in your way, and <kbd>Alt</kbd> + <kbd>Q</kbd> tells you where you are going and which way is clear.
- **The update, complete and clean:** when the new version opens, the game checks all its files, downloads only what is missing, deletes what is left over from old versions and restarts. Your data is never touched.

## What's new in 1.4.9

The war in China complete, up to 1945, and many fixes, almost all of it asked for on the forum and on GitHub ([full notes](https://github.com/hxebolax/FrenteSonoro/releases/tag/v1.4.9), [what's new for players](data/docs/novedades_en.html), [changelog](CHANGELOG_en.md)):

- **Menus that no longer hang:** on some computers, Campaigns and Historical battles were slow on every key and, with an arrow held down, the menu moved by itself and the game hung. Now they respond instantly on every computer.
- **A complete automatic update:** it now also brings the new campaigns, operations, mods, music and voices, which it used to skip, and deletes the recordings a version retires (the "eh" that played instead of the machine-gun shot). If you come from 1.4.8 and something is missing, the main menu offers "Complete the update".
- **The war in China, complete:** "Eight Years" now reaches 1945 with two new chapters (Hengyang and the Xuefeng Mountains), and there are six new historical battles: Wanjialing, Kunlun Pass, Changde, Hengyang, Songshan and Western Hunan.
- **The commander's supply crate** stays on the ground for the rest of the round and can be marked with the beacon to go to it.
- **The destroyer tutorial:** the ship starts facing the open sea and you turn round without stopping, hearing how many degrees you have turned.
- **More faithful to history:** at Eben-Emael and on Crete, the German paratroopers no longer have the FG 42 or the Panzerfaust, which arrived in 1943.
- **Languages:** the Chinese, reviewed by gxmygm-stack, and the first-time welcome is now in your language.

## Get started in five minutes

1. Download `FrenteSonoro-x.y.z.zip` from the [releases page](https://github.com/hxebolax/FrenteSonoro/releases/latest).
2. Unzip it wherever you like. You get a `FrenteSonoro` folder.
3. Put on headphones and run `FrenteSonoro.exe`.
4. The first time, an eight-step wizard opens: player profile, voice, sound, controls and aids. On every option, **F1 explains what it is for**. You can open it again from Options.
5. Recommended: Learn and help, "3D sound lab"; then Play, "Training and tutorials".

There is no installation: your options, profiles and games are saved in the game's `data` folder. To take the game to another computer, copy the whole folder.

The interface is in Spanish by default; choose English in Options, General, Language.

## Requirements

- Windows 10 or 11, 64-bit. Python is not needed: the compiled game includes it. It also runs on old computers: if the processor lacks the modern instructions, the game uses a maths library prepared for it.
- Headphones. You can play with speakers, but you lose part of the spatial information.
- A screen reader (NVDA, JAWS, Narrator...) or, if there is none, the Windows voice (SAPI 5).
- Optional: an Xbox, PlayStation, Nintendo or compatible controller, a braille display and a microphone for voice chat.
- To host games over the Internet: a TCP port opened on the router of the computer acting as server.

## What you will find

### Accessibility out of the box

- Everything works with the keyboard or a controller. Every key and every button can be remapped. With a controller, the tutorials tell you your controller buttons instead of the keys.
- It starts in the Windows language: Spanish, English, Simplified Chinese or any translation added in data\idiomas. Anything missing in a language is said in English.
- The game speaks through your screen reader and its braille display. Messages have priorities: urgent ones interrupt, old warnings expire, Control silences speech and there is a history to review what was said.
- Brief, normal or detailed verbosity per channel (radio, objectives, combat and orientation), with an example when you change it.
- F1 help on every option of every menu. If you stay still in a menu, the game can repeat the option to you.
- Twelve player profiles that set many options at once: first time, experienced blind player, low vision, reduced hearing, one hand, tremor and more. There are add-ons such as left hand, adaptive controller or braille display.
- Options for low vision (large text, contrast, subtitles, sound indicator, high-contrast map, no flashes), reduced hearing (mono, balance, per-ear equalisation, dynamic range) and mobility (toggle instead of hold, auto-advance, debounce, acceptance delay, sticky modifiers, one-handed layouts).

### Sound

- Binaural 3D sound with OpenAL Soft: with headphones you can tell front from back and up from down. Stereo and mono fallbacks are included.
- Binaural sound works with any headphones: if Windows only allows 7.1 output (USB gaming headsets, SteelSeries Sonar...), the game computes the 3D sound itself and delivers it in stereo.
- Loudness measured like an action game (about -18 LUFS in combat), with master volume up to 400% and adjustable sound range.
- Adjustable direction cues: sounds behind you are duller and sounds above a little higher, so front is not confused with back nor up with down.
- Eight HRTF profiles (head types) to pick the one that best fits your ears: the default one, three computed by the project and four measured from the University of York's SADIE II database.
- A real CC0 recordings pack by default, with the author and source of every file credited. The built-in catalogue has 382 sounds (46 new in 1.4.8) and none is missing. Each weapon recording is a single shot: on automatic, the game chains them at the weapon's real rate of fire.
- Each weapon always sounds the same, so you can recognise it by ear, with an almost imperceptible change of pitch. If you prefer variety, turn on "Different takes on each shot".
- Sound physics: sound travels at 343 m/s (a passing bullet is heard before the distant shot), occlusion, propagation through doors, breaches and corners, reverb by landscape, and distant gunfire and explosions.
- A priority mix: critical sounds (grenades, passing bullets, damage) push the rest aside. A peak limiter and a voice cap keep it from turning into chaos.
- Suppression you can feel: under heavy fire the sound dulls and you hear your breathing and heartbeat. It can be adjusted or turned off.
- Realistic 3D sound (1.4.8), each part with its own checkbox in Options, Sound and music, "Realistic 3D sound": Doppler effect, high frequencies that fade with distance, the echo of each place, cockpit and armour, occlusion by material, ambient sounds anchored in the world, wildlife that falls silent with gunfire, layered explosions, exact rate of fire and three mix profiles. A passing bullet cracks right where it passes.
- Echoes from nearby walls, like echolocation: your footsteps, your shots and the cane come back from the walls. Listening mode (the 7 key, held down, still and crouched or prone) to hear nearby footsteps.
- Echo recorded in real places (convolution): a church, a bunker, a tunnel, a forest and a metal cabin, with impulse responses from OpenAIR (University of York) and Freesound.
- Head tracking with OpenTrack (output "UDP over network", 127.0.0.1, port 4242): with a webcam or a phone, you turn your head and the sound turns with it. The ["OpenTrack for Sound Front" package](https://xebolax.synology.me/FrenteSonoro/OpenTrack-para-FrenteSonoro.zip) has everything already set up, with instructions in Spanish, English and Chinese.
- Original orchestral music for each situation and era, mods included: 83 pieces generated with Google Flow Music from the project's own prompts, and more than 570 recorded voice lines in each language: radio, orders, battle cries, headquarters and campaign narration.

### Realistic physics

Since 1.4.8 the game has its own physics, identical in the offline game and on the server. Bullets fly at their real speed, drop, slow down in the air and drift with the wind; they go through hedges and wood, but not stone. Tanks have armour by faces, with ricochets depending on the angle and damage to tracks, wheels, engine and turret. Grenades bounce according to the ground, the blast wave knocks you down and pushes you, and bombs open craters that serve as cover. The wind moves parachutes, smoke, bullets, shells and planes, and vehicles have mass, feel the slope and the mud and skid without ever rolling over. The aim assist and the bots correct for drop and lead.

### Orientation without sight

- "Where am I" (L) with the nearest flag and front line, and a description of the area (Shift + L).
- Compass, turn to the next cardinal point, and 45 and 180 degree turns.
- A scanner for walls, water, drops, doors and stairs; a directional scanner you aim without turning; and a cane with a chime for each type of obstacle.
- General radar, enemies only, or vehicles, flags and objectives only.
- A route beacon that goes around obstacles, a map explorer with a grid, and a warning when you try to move forward but don't move.
- "You've been spotted" and "you're being aimed at" warnings, "get down!" when artillery is about to land nearby, and a sound when you lose your locked target.
- Flight aids (variometer, horizon, ground and stall warnings, altitude and heading assistant, automatic landing), a proximity sensor for driving and a sonar for sailing.
- Aim assist is adjustable and never reveals an enemy your team can't really see. If you like, Tab only picks the enemies within range of your weapon.

### Combat, wounds and platoon

- Seven classes: assault, recon, medic, engineer, anti-tank, support and commando. You choose your main weapon when you spawn. The engineer carries six weapons, including anti-tank and anti-personnel mines (in the Second World War, his army's own: the German S-mine 35, the American M2 or the Soviet POMZ-2).
- Wounds: bleeding, bandaging, critically wounded soldiers calling for a medic, dragging to cover and medics who get you back up.
- Every death is narrated: who killed you, with what, how far away and from where (Control + M repeats it).
- Platoon: orders to your squad, wedge formation and control of another platoon soldier when you fall.
- Stealth and snipers: night and weather change what can be seen and heard; guards, alarms, the silent knife and hunting snipers by ear.
- Configurable enemy AI: sight, hearing, memory, cover, suppression, morale, retreat and each army's own doctrine, with fair rules for those who play by ear. There are five difficulty levels, one of them custom.

### Armies, weapons and vehicles

- Twenty-one real armies:
  - Second World War: United States, Marine Corps, United Kingdom and Commonwealth, Soviet Union, Germany (and the 1939-1940 one), Japan (and the 1937-1938 one), Italy, Poland in its three armies (the 1939 army, the Armed Forces in the West and the 1st Army in the East) and China in two: the 1937-1945 army and X Force in Burma.
  - Vietnam War: United States, South Vietnam, Australia and New Zealand, North Vietnam, the Viet Cong and the 1954 French Union.
- 256 weapons and 197 vehicles, each with its own sound: from the M1 Garand, the Kar98k or the PPSh-41 to the M16 and the AK-47; from the Sherman, the Tiger and the T-34 to the Spitfire, the Stuka, the Huey, the Cobra and the Phantom.
- Jeeps, armoured transports, tanks, fighters, bombers, landing craft, destroyers, aircraft carriers, transport and attack helicopters, jets with napalm, river patrol boats and fixed emplacements.
- Viet Cong tunnels, traps and helicopters that land in any clearing make Vietnam a different war.

### Ways to play

- **Campaigns:** twenty-one narrated campaigns, with characters, medals and progress. Eighteen are from both sides of the Second World War and Vietnam, with 151 missions (five of them about Polish soldiers: from Westerplatte and No. 303 Squadron to Monte Cassino, Falaise and Berlin; and "Eight Years", about Chinese soldiers, from Shanghai to Burma; and two more about the United States in Vietnam: the Marines from 1965 to 1969 and the last years, from 1970 to 1972), and three are original stories.
- **Historical battles:** 89 battles in real places, from Omaha Beach, Westerplatte, the Sihang Warehouse in Shanghai, Hengyang, Stalingrad or Iwo Jima to Ia Drang, Khe Sanh or Dien Bien Phu. Choose a side and play.
- **Operations:** thirty operations that chain historical battles, with continuity from one to the next and reinforcements.
- **Conquest and team deathmatch**, on six standard maps and the 73 historical ones.
- **Custom quick match:** maps up to 4,000 metres, the army of each side, up to 64 soldiers per team, time of day, weather and vehicles.
- **Single missions** with chained objectives (capture, defend, sabotage, rescue, infiltrate, hunt snipers...) and the ones you create.
- **Co-op against bots** online: waves, missions, campaigns and operations.

### Command, logistics and the front

- A commander on the radio with five abilities: artillery, smoke, reconnaissance, supplies and reinforcements. A person or a bot can take the role.
- Squad rally points, supply trucks, forward outposts and engineer works at fixed points.
- Predictable destruction of walls and parapets, weather that changes with a weather report, flares and a mine detector.

### Learning to play

- Twelve guided tutorials, in order: movement and orientation; infantry combat; your weapons and grenades; classes, gear and squad; land vehicles; fixed weapons; aviation; bombing from the plane; helicopters; landings and ships; the destroyer; and your first conquest. Shift + K repeats the instruction and Shift + O gives a hint.
- A 3D sound lab and a library to listen to every sound in the game.
- A shooting range and listening challenges with medals: where the shot came from, which weapon it is, how far away, and which vehicle is approaching.
- A military glossary, an Arsenal with each army's weapons and vehicles, optional adaptive difficulty and aids that fade out as you learn.

### Multiplayer and community

- Authoritative server, dedicated (`FrenteSonoroServidor.exe`) or in-game, with bots that make room for people and reconnection to the same soldier.
- Positional voice chat (you hear people nearby, from where they are) and squad radio, using the Opus codec. Text chat read aloud with a different voice per channel.
- Server browser for the local network and an optional public listing.
- Per-server rules, map voting and administration. The "Everyone blind" rule puts sighted and blind players on equal terms.
- Leaderboards, clans, ranks per army, replays and spectator mode, a persistent war and events, with a tag for beginner servers.

### Customisation

Frente Sonoro is designed for very different audiences, so almost everything can be adjusted in Options:

- volumes per sound type, mix, HRTF, equalisation and the volume of each ear;
- how much the game talks and how it gives directions: clock, sides, degrees or cardinal points;
- distances in metres or steps;
- aiming, navigation, flight and driving aids;
- auto-pause, fall protection, auto-pickup and auto-fire;
- keys, controller (with directional vibration), key repeat and one-handed layouts;
- screen and subtitles for low vision;
- enemy difficulty and behaviour.

### Creating content and mods

- **Accessible generators** for maps (eight landscapes: snow, ruins, jungle, volcano, bocage, steppe, mountain and tropics) and missions. Maps are described aloud, explored with the map explorer and saved.
- **Content editor** (`FrenteSonoroEditor.exe`), accessible with a screen reader, for weapons, classes, vehicles, maps, missions, sounds, voices, languages and mods.
- **Mods:** enabled from the Mods menu. Ten examples are included:
  - Korean War;
  - The Great War;
  - Winter War;
  - Resistance and partisans;
  - Paratroopers;
  - Philippines;
  - Commandos;
  - The Last Trench (survival waves);
  - The Ash Archipelago (an invented war);
  - Period Sound (audio only).

  Each mod brings its own real sounds, voices, operations and period commander.
- **Packs** for sounds, music and voices: replace any sound or recording by copying files with the same name.

## Head tracking (OpenTrack)

With head tracking, when you really turn your head the game's sound turns with it: if a shot is in front of you and you turn your head to the right, it moves to your left. It is the best fix for front-back confusion on headphones. Only your hearing turns: the weapon, the aim and the soldier's heading do not move. It follows the turn to the sides (up to 180 degrees), pitch (up to 90) and tilt (up to 90). If OpenTrack stops, the game does not wait: your hearing returns to the centre by itself.

### What you need

- Sound Front 1.4.8 or later, headphones and HRTF surround sound (the default).
- The **OpenTrack for Sound Front** package, downloaded from our server: **[OpenTrack-para-FrenteSonoro.zip](https://xebolax.synology.me/FrenteSonoro/OpenTrack-para-FrenteSonoro.zip)** (about 69 MB). It contains OpenTrack 2026.1.0, free software ([github.com/opentrack/opentrack](https://github.com/opentrack/opentrack)), already set up for the game, with launchers, the Android app and instructions in Spanish, English and Chinese.
- Something that tracks your head, one of these:
  - an ordinary webcam (a laptop one or a USB one), with nothing to wear;
  - an Android phone strapped to your headphones, with the free FreePIE IMU app, included in the package;
  - an iPhone with an app that sends head rotation to OpenTrack (for example Smart Head Track for OpenTrack or Head Tracker).

### What the package has already set up

- The "neuralnet tracker" webcam tracker (recognises your face, no markers or lights) and the Accela filter against jitter.
- "UDP over network" output to 127.0.0.1, port 4242: exactly what the game listens to.
- Centring at start and the **Pause** key to re-centre at any time.
- Automatic start: with OpenTrack open, it starts tracking when `FrenteSonoro.exe` opens and stops when it closes.
- Profiles for phones on ports that do not clash with the game: Android on 5555 and iPhone on 5550.
- Portable mode: it keeps its settings in its own folder. Modules that are not needed (Wii, Kinect, Tobii, Eyeware, Hydra, Rift) have been removed.

### Getting it running

1. Download [the package](https://xebolax.synology.me/FrenteSonoro/OpenTrack-para-FrenteSonoro.zip) and unzip it into a folder of your own, for example Documents or the Desktop (not "Program Files").
2. In the game, go to Options, Sound and music, "Head tracking (OpenTrack)", tick the box and leave the port at 4242. It applies at once.
3. Open `1 Abrir OpenTrack con la webcam.bat` (open OpenTrack with the webcam). The first time, if Windows warns you, choose "More info" and "Run anyway", and allow network access on private networks.
4. Face forward and open the game: OpenTrack starts by itself. You can also press Space in its window, where the focus starts on the Start button.
5. Check the "Status" line in those options: it should say "receiving" with the angles of your head.

With an Android phone: install `FreePIE_IMU_Android9.apk`, enter the computer's IP and port 5555 in the app and open `1b Abrir OpenTrack con el movil Android.bat`. With an iPhone app: the computer's IP and port 5550, then open `1c Abrir OpenTrack con una app de iPhone.bat`.

### Game options

| Option | What it does | Default |
|---|---|---|
| Head tracking (OpenTrack) | Turns it on or off | Off |
| OpenTrack port | 4242, 4243, 4244, 5005 or 6000; must match OpenTrack | 4242 |
| Invert head rotation | If turning right moves the sounds right as well | Off |
| Status | Says whether data arrives and with which angles, or the error | — |

### If something does not work

- "Status: waiting for OpenTrack data": OpenTrack is not running; press Start or open the game with OpenTrack open.
- "Cannot listen on port 4242": another program uses that port; close it or change the port in the game and in OpenTrack.
- "Forward" is not where you face: face forward and press Pause.
- The sound shakes: more light on your face (the webcam does not work in the dark).
- Nothing arrives from the phone: same Wi-Fi, correct IP and port, and Windows Firewall letting `opentrack.exe` in on private networks.

More detail in the [manual](data/docs/manual_en.html#opentrack).

## Main keys

These are the defaults; all of them can be changed in Options, Keys. The full list is in [data/docs/teclas.html](data/docs/teclas.html), and during a game F1 tells you the keys for the current moment.

| To | Keys |
|---|---|
| Move | W, S, A and D; left Shift runs |
| Turn and aim | Arrows; Comma and Period turn 45 degrees; Minus turns around |
| Stance | X crouch, Z prone, J jump |
| Fire and reload | Space, R; 1 to 6 switch weapons; G grenade; Shift + F knife |
| Vehicles | E or Enter get in and out; X change seat; I vehicle status |
| Where am I | L; Shift + L describes the area |
| Compass and cardinal turn | C; Control + C |
| Scanner, directional scanner and cane | Q; Control + Q; Alt + Q |
| Listening mode (still and crouched or prone) | 7, held down |
| General, enemy and object radar | N; Control + N; Alt + N |
| Route beacon and map explorer | B; F3 |
| Health, flags, scoreboard and objective | H, O, M, K |
| Bandage yourself and last death | Control + F; Control + M |
| Radio, orders and switch soldier | Y; U; Shift + U |
| Commander, report and rally point | Control + R; Control + H; Control + P |
| Nearby voice chat and squad radio | Alt + V; Alt + R (hold, or press twice) |
| Text chat | F9 to all, F10 to team, Shift + F9 to squad |
| Network and community menu | Alt + M |
| Help | F1 keys for the moment; Shift + F1 all actions |
| Repeat instruction and hint | Shift + K; Shift + O |
| Speech | Control silences; F2 repeats; Page Up and Page Down browse the history |
| Pause | Escape |

With a controller, the left stick moves, the right stick turns and aims, the right trigger fires and the left trigger runs. Buttons change action depending on the context and can be remapped in Options, Controller.

## Updates

When it starts, the game checks for a new version. Before installing it, it checks three things: the author's digital signature (Ed25519), the package size and its SHA-256 hash. Then it:

- makes a backup;
- installs without touching your data;
- rolls back if the new version does not start.

While it downloads, any key tells you how it is going ("42 percent: 180 of 430 megabytes") and Escape cancels it; next time it carries on where it stopped.

It never installs an older or unsigned version. In Options, Updates, you choose where to look (the game server, GitHub or both) or turn checking off.

## Help and documentation for players

All of this can also be opened from inside the game, in Learn and help. The player guides are in Spanish; the interface itself is fully translated.

- [Manual](data/docs/manual.html)
- [Key list](data/docs/teclas.html)
- [What's new in each version](data/docs/novedades.html)
- [Sound, music and voice packs](data/docs/packs.html)
- [Map and mission generators](data/docs/generadores.html)
- [Mods](data/docs/mods.html)
- [Content editor](data/docs/editor.html)

Found a bug or have an idea? Open an issue at <https://github.com/hxebolax/FrenteSonoro/issues>. If something fails, the reason is written to `data\logs\sesion.log`: attach it to the issue.

---

# For developers

## Getting set up

You need **64-bit Python 3.15** (regular CPython, not the free-threaded build) installed with the `py` launcher.

```
git clone https://github.com/hxebolax/FrenteSonoro.git
cd FrenteSonoro
entorno.bat
jugar.bat
```

| File | What it does |
|---|---|
| `entorno.bat` | Creates `.venv` with `py -3.15` and installs `requirements-dev.txt` |
| `jugar.bat` | Runs the game from source (`main.py`) |
| `servidor.bat` | Dedicated server from source (`servidor_main.py`), with the same options as the executable |
| `editor.bat` | Content editor (`editor.py`) |
| `probar.bat` | Runs the tests (`pytest pruebas`) |
| `compilar.bat` | Tests, cx_Freeze build, data protection, self-test, ZIP and signed `version.json` |
| `publicar.bat` | Publishes the built release to the game server |

Dependencies (versions pinned in `requirements.txt`): pygame-ce, numpy, soundfile, accessible-output2, pywin32, cryptography and wxPython; for development, also pytest and cx_Freeze. OpenAL Soft ships as a DLL in `terceros/openal_soft`. With the `FRENTE_SIN_PAUSA` variable set, the `.bat` files don't pause at the end.

The code, comments and internal documentation are written in Spanish.

## Project layout

```
main.py                 game entry point
servidor_main.py        dedicated server
editor.py               content editor (wxPython)
juego/
  nucleo/               paths, options, logging, translation, data encryption
  mundo/                3D map, map generator, navigation, map catalogue
  simulacion/           authoritative simulation: soldiers, weapons, vehicles, modes,
                        wounds, front, commander, logistics, weather, operations
  ia/                   bots, tactics and each army's doctrine
  red/                  protocol, server, client, snapshots, voice chat
  comunidad/            leaderboards, clans, replays, persistent war, events
  audio/                OpenAL/HRTF engine, mixing, propagation, sound bank, music, voices
  interfaz/             screens, game, orientation, keyboard, controller, speech, tutorials
  servicios/            signed updater
editor/                 editor model, schemas and windows
data/                   game data (weapons, classes, vehicles, armies, AI, profiles),
                        maps, missions, campaigns, operations, mods, sounds, music,
                        voices, HRTFs, languages and player documentation
herramientas/           build, signing, publishing, translation, content generators,
                        test robots and the real-recordings pipeline (sonidos_cc0)
pruebas/                pytest tests
docs/                   technical documentation
terceros/               OpenAL Soft and its licence
```

## Architecture at a glance

- **Fixed-step authoritative simulation.** There is one simulation (`juego/simulacion/simulacion.py`) for both local games and the server. Locally, the client runs it in-process; online, the server runs it and sends each player a filtered snapshot: only what that player can know (`juego/red/instantanea.py`). That way nobody hears what they shouldn't.
- **The interface is a stack of screens** (`juego/interfaz/app.py`). Each screen receives keys, speaks through `voz.py` and plays sounds through the sound bank. A key that opens or closes a screen doesn't count again until it is released.
- **Audio.** `motor.py` drives OpenAL sources with HRTF. `mezcla.py` routes sound into priority buses with ducking, voice caps and a limiter. `propagacion.py` computes occlusion and paths through doors. `sonidos.py` resolves each key in this order: chosen pack, mods' pack, mods' sounds, fallback and default sound.
- **Data before code.** Weapons, vehicles, armies, AI, rules, progression, mixing and almost everything tunable lives in `data/datos/*.json`. Mods are deep-merged on top (`juego/simulacion/datos.py`).
- **Accessibility as a requirement.** Every option has F1 help (a test checks it). Every text goes through `tr()` and is translated. Every keyboard action is also available on the controller.

More detail in [docs/arquitectura.md](docs/arquitectura.md), and the reasoned decisions in [docs/decisiones.md](docs/decisiones.md).

## Tests and verification

All tools run without a window or sound. Run them from the project folder with `.venv\Scripts\python.exe`.

| Tool | What it checks |
|---|---|
| `pytest pruebas` | Almost 600 tests: core, world, simulation, AI, network, audio, interface, mods, sounds and learning |
| `herramientas\jugar_automatico.py --todo` | Plays every campaign, mission, map and battle at high speed (with `FRENTE_TODOS_LOS_MODS=1`, the mods too) and records exceptions and errors |
| `herramientas\recorrer_pantallas.py [--idioma en]` | A robot visits every screen and changes every option |
| `herramientas\resolver_tutoriales.py` | A robot completes the twelve tutorials with their real conditions |
| `herramientas\probar_generadores.py` | Generates 30 maps and 15 missions and checks they are playable |
| `herramientas\probar_red.py [--voz --exe ...]` | Dedicated server with four clients, reconnection, garbage messages and voice chat |
| `herramientas\vigilar_voz.py` | Plays tutorials, campaigns, missions, battles and mods testing the route beacon and warns if the screen reader repeats phrases non-stop |
| `herramientas\medir_volumen.py [--escena] [--comparar]` | Real loudness (LUFS, ITU-R BS.1770) of a game or a fixed scene, computed with OpenAL without playing |
| `herramientas\verificar_docs.py` | Links, anchors and keys in the documentation |
| `herramientas\i18n.py comprobar --idioma en` | Untranslated texts and broken placeholders |
| `herramientas\generar_sonidos.py --comprobar` | That no catalogue sound is missing |

The build runs the tests again and also starts the compiled game in self-test mode, to check startup time, the signature, the audio engine and that no sound is missing.

## Content tools

- `herramientas\datos_segunda_guerra.py` and `datos_vietnam.py`: armies, weapons, vehicles and sound keys.
- `herramientas\datos_polonia.py`: the three Polish armies and the Germany of 1939-1940. It only adds its own data; if `datos_segunda_guerra.py` is run again, run it afterwards.
- `herramientas\datos_china.py`: the two Chinese armies and the Japan of 1937-1938, with the same rules as `datos_polonia.py`.
- `herramientas\datos_usmc_vietnam.py`: the Marine Corps in Vietnam (with the M14 before April 1967), its vehicles and the XM177 with a 30-round magazine from 1970.
- `herramientas\datos_apellidos.py`: the soldiers' surnames for each army, including the mods' armies. After `datos_segunda_guerra.py`, run `datos_polonia.py`, `datos_china.py`, `datos_usmc_vietnam.py` and this one.
- `herramientas\datos_fisica.py`: the realistic physics data (muzzle velocity, ballistic coefficient and penetration of the weapons; mass and armour by faces of the vehicles). It can be run as many times as needed; run it again after any of the armies' `datos_*.py`. With `--comprobar` it only says whether anything is missing.
- `herramientas\crear_mapas_historicos.py`: the maps of the 89 historical battles.
- `herramientas\crear_campanas.py [id] [--mod folder]`: campaigns from the scripts in `herramientas\historia` (see [docs/guia_guion_campanas.md](docs/guia_guion_campanas.md)).
- `herramientas\crear_perfiles.py`: the player profiles.
- `herramientas\generar_voces.py --motor <model> --idioma es,en [--solo keys] [--narrador] [--mod folder]`: recorded voices and narration.
- `herramientas\generar_musica.py`, `generar_sonidos.py`, `coser_bucle.py`: music, synthetic sounds and loops.
- `herramientas\crear_hrtf.py` and `convertir_sofa.py`: the project's own HRTF profiles and SOFA database conversion.
- `herramientas\sonidos_realismo.py`: the keys of the realism sounds in the catalogue (bullets, ricochets, casings, debris, wildlife, rain...), each with a fallback sound. It only adds its own.
- `herramientas\sonidos_cc0\`: the real-recordings pipeline. It searches Freesound for CC0 only and checks the licence. Then it cuts and normalises following recipes, writes the credits and verifies. The last step, `una_toma_por_arma.py`, keeps only takes from a single recording for each weapon. See its `LEEME_PROYECTO.txt`.
- `herramientas\generar_teclas.py`: regenerates `data\docs\teclas.html` from the key registry.

## Protected data and the editor

In the source, data files are readable `.json`. When building, every `.json` in `data` is converted to `.fsd`: compressed, encrypted and signed, so nobody breaks them by accident and a damaged file is detected. If any `.json` is left, the build fails. The game reads both forms.

The content editor opens, validates and saves both. It includes templates, undo and redo, search, map and mission testing, and pack management.

## Translating

Texts are written in Spanish in the code, inside `tr()`, and translated with catalogues in `data/idiomas/<code>/textos.json`. Anything missing in a language falls back to English (and, if it is not in English either, to Spanish), so a partial translation breaks nothing.

- `herramientas\i18n.py extraer --idioma xx` adds new texts to the catalogue.
- `herramientas\i18n.py comprobar --idioma xx` checks what is missing.

Voices are generated per language. Full guide: [docs/traducir.md](docs/traducir.md).

## Building and publishing a release

1. Bump `VERSION` in `juego/__init__.py` and record the changes in `CHANGELOG.md`, `data/docs/novedades.html` and `herramientas/novedades.txt`.
2. Run `compilar.bat`. It produces `dist\FrenteSonoro` (portable), `dist\FrenteSonoro-x.y.z.zip` and `dist\version.json`, signed if the private key `herramientas\claves\firma_ed25519.key` exists.
3. Run `publicar.bat`. It checks the version, signature and SHA-256, and copies the ZIP and manifest to the game server, which is the default update source.
4. Create the GitHub release with the tag `vx.y.z` and attach **both files**, `FrenteSonoro-x.y.z.zip` and `version.json`. The updater downloads the ZIP from the same address as the manifest.

The private key lives only in `herramientas\claves` and is never committed. The public key is in `CLAVES_PUBLICAS_ED25519` in `juego/servicios/actualizador.py`. If the repository is renamed, just change `REPOSITORIO_GITHUB` in `juego/__init__.py`.

### Old processors: the two numpy builds

The official numpy (2.4 onwards) requires a processor with the x86-64-v2 instructions (SSE4.2, SSSE3, POPCNT and so on). On an older one, loading it makes Windows close the program with code 0xC000001D. There are no numpy wheels for Python 3.15 without that requirement, so the compiled game ships two:

- `lib\numpy`: the official one from PyPI, for current processors.
- `lib_antiguo\numpy`: the same version, compiled with no requirements using `-Dcpu-baseline=none` and no BLAS. It still uses modern instructions when the processor has them, because it chooses them at startup.

`juego/nucleo/procesador.py` asks Windows which instructions are available (`IsProcessorFeaturePresent`) before importing numpy and puts the right folder first. If the chosen one fails to load, it tries the other; if neither loads, the game says so aloud and closes normally. The environment variable `FRENTESONORO_NUMPY=antigua` (or `oficial`) forces one, for testing.

The wheel for old processors is in `terceros/numpy_antiguo`, ready to use: `compilar.bat` places it in the build with `herramientas/poner_numpy_antiguo.py` and also starts the compiled game with it. It only needs rebuilding if the numpy or Python version changes, with `herramientas\compilar_numpy_antiguo.bat`, which needs Visual Studio with the C++ tools. It is the same system Puerto Bravo uses.

## Contributing

Read [CONTRIBUTING_en.md](CONTRIBUTING_en.md). Contributions with code are truly appreciated; AI-generated requests that come without code are closed (CONTRIBUTING explains why). There are three basic rules:

- everything new must be usable without seeing the screen, with F1 help, and translated;
- the tests must pass;
- everything added must have a licence compatible with the project's non-commercial use.

## Technical documentation

These documents are written in Spanish.

- [Architecture](docs/arquitectura.md) · [Decision log](docs/decisiones.md) · [Requirements matrix](docs/requisitos.md) · [Continuity: status and next tasks](docs/continuidad.md)
- [Network and protocol](docs/red.md) · [Network and community](docs/red_y_comunidad.md)
- [Map and mission format](docs/mapas_y_misiones.md) · [Campaign scripts](docs/guia_guion_campanas.md)
- [Packs, music and voices](docs/packs.md) · [How to make a mod](docs/mods.md) · [Translating](docs/traducir.md)
- [Guide to testing with players](docs/guia_pruebas_con_jugadores.md)
- [CHANGELOG.md](CHANGELOG.md) · [LICENCIAS.md](LICENCIAS.md)

---

## Credits

- Design, programming and direction: Héctor J. Benítez Corredera.
- Real recordings: Freesound, under CC0 or public domain. The author and source of each file are in each pack's `CREDITOS.md`.
- Synthetic fallback sounds: physical modelling with the Extended Sound Generator, by the same author (MIT).
- Default music: generated with Google Flow Music (Lyria models) from the project's own prompts and prepared with `herramientas/importar_musica.py`. The earlier procedurally composed versions can be recreated with `herramientas/generar_musica.py`.
- Voices: Gradium's Phonon 40m multilingual model (CC BY-NC 4.0, non-commercial use).
- Simplified Chinese translation: gxmygm-stack (community). Help with the English translation: sandon (audiogames.net forum). Ideas and history of the Polish soldiers: MichalBrajer123. The idea of the Chinese army: piano777wzy.
- Measured HRTFs: SADIE II database, University of York (Apache 2.0).
- Echo recorded in real places (impulse responses): four from OpenAIR, Audiolab at the University of York (CC BY 4.0, www.openairlib.net), and one from Freesound (CC0). Authors and changes in `data/sonidos/ir/CREDITOS.md`.
- 3D audio: OpenAL Soft. Window and input: pygame-ce and SDL. Editor: wxPython.

The full list of components and licences is in [LICENCIAS.md](LICENCIAS.md).

Contact: Mastodon <https://comunidad.nvda.es/@HXeBoLaX> · Issues <https://github.com/hxebolax/FrenteSonoro/issues>

## Supporting the project

If you enjoy Frente Sonoro and want to support its development, you can buy me a coffee: <https://www.paypal.com/paypalme/hjbcdonaciones>.

## Licence

Copyright © 2026 Héctor J. Benítez Corredera and the Frente Sonoro contributors.

You may use, copy, modify and share Frente Sonoro and modified versions for non-commercial purposes only, always crediting the Frente Sonoro project and its authors. Selling it or using it for commercial purposes is not allowed.

- Code: PolyForm Noncommercial 1.0.0 ([LICENSE](LICENSE)).
- Original content (data, maps, campaigns, texts, documentation, music and generated sounds): Creative Commons Attribution-NonCommercial-ShareAlike 4.0 ([LICENCIA_CONTENIDOS.txt](LICENCIA_CONTENIDOS.txt)).
- Up to version 1.3.1, the code was released under the GPL-3.0.

It is provided without any warranty. Third-party components, sounds, music and voices have their own licences, listed in [LICENCIAS.md](LICENCIAS.md).

## Contributors

Frente Sonoro grows thanks to the people who play it, test it and contribute. Heartfelt thanks to everyone who has contributed on GitHub:

| Contributor | Contribution |
|---|---|
| [gxmygm-stack](https://github.com/gxmygm-stack) | The complete Simplified Chinese translation: the interface, the 22 campaigns, the 10 mods and the 7 manuals, and later fixes (pull requests 2, 3, 6, 7, 8 and 9). |
| [MichalBrajer123](https://github.com/MichalBrajer123) | The proposal for Polish soldiers and a Polish campaign, with their history (issue 4), and the Polish battles of 1.4.11; private soldier missions (issue 18) and audible fallen soldiers' kits (issue 19). Preparing the Polish voices. |
| [piano777wzy](https://github.com/piano777wzy) | The proposal for the Chinese army and realistic physics, which led to both in 1.4.8 (issue 5). |
| [jcandler1991](https://github.com/jcandler1991) | Asked for the game in English (issue 1), the start of the complete translation. |
| [ebram212131](https://github.com/ebram212131) | Reported the autopilot, tutorial, key name and full-download update bugs (issue 17), and asked for version-to-version patches. |

And in the forums: sandon, from audiogames.net, who completed the English catalogue; Def-Leppard, for ideas and reports; tyrion-lannister, for the submarines, prisoners, realistic repairs and so many reports; miguelo, jere25 and everyone else who tests each version; and everyone in the Spanish and English forums who tells us what fails and what they miss.

Want to contribute? Read [CONTRIBUTING_en.md](CONTRIBUTING_en.md).
