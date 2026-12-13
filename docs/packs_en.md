# Sound, music and voice packs (development)

This document explains how the game loads sounds, music and voices, and how the built-in ones are generated. The guide for players is in `data/docs/packs_en.html`.

## Sounds

### The catalogue

`data/sonidos/catalogo.json` (`catalogo.fsd` in the compiled game) has an `_info` and a `sonidos` list. Each entry:

- `clave`: name of the sound and of its file (`disparo_fusil` is `data/sonidos/serie/disparo_fusil.ogg`).
- `categoria`: the mix bus: `efectos`, `vehiculos`, `ambiente`, `navegacion` or `interfaz`. Each bus has its own volume in Options.
- `grupo`: the group it appears under in "Learn the sounds" (Weapons, Explosions, Impacts, Body and movement, Vehicles, Ambience, Match, Orientation (fixed cues) and Menus).
- `bucle`: whether it loops (engines, ambiences, heartbeat).
- `descripcion`: what it means, in one sentence. It is spoken in "Learn the sounds" and is translated.
- `sintetico`: true for the orientation signals the game generates. They have no file and packs do not change them.
- `receta` and `params`: what `herramientas/generar_sonidos.py` uses to create the built-in file (see below).
- `variantes`: how many takes it has (files `clave__2.ogg`, `clave__3.ogg`...).
- `respaldo` (1.3.0): another key used if this one's file is missing (for example `disparo_mg42` has `disparo_ametralladora_pesada` as its fallback). The chain of fallbacks is followed for up to five keys, without repeating.
- `opcional` (1.3.0): if true and there is no file, nothing plays. No substitute is synthesized (used for optional voices and shouts).

Version 1.3.0: 282 entries; 20 synthetic and 262 replaceable with packs. The new ones are the historical weapons and vehicles of each army (shots, reloads, engines, the Garand "ping", the Stuka siren), the flamethrower, the mortar, the shotgun, directional mines and traps, napalm, helicopters, jets, tunnels, the shouts of each army and footsteps on snow, mud and rubble. Mods can add more with their own `sonidos/catalogo.json`.

Version 1.2.0: 174 entries; 20 synthetic and 154 replaceable with packs. The 1.1.0 ones added realism: `casquillo`, `cerrojo`, `rebote`, `disparo_lejano`, `explosion_lejana`, `metralla`, `motor_arranque`, `avion_pasada`, `sirena_antiaerea` and `respiracion`. The 1.2.0 ones are for stealth and weather: `cuchillo_tajo`, `cuchillo_golpe`, `disparo_silenciado`, `disparo_carabina`, `carga_colocar`, `carga_tic` (the beep of the charge, which plays on the orientation bus), `explosion_carga`, `alarma_enemiga`, `papeles`, `amb_lluvia`, `amb_noche` (crickets) and `trueno`.

### How the game uses them

`juego/interfaz/audio_mundo.py` decides what plays:

- Speed of sound: other people's shots, explosions and destructions more than 60 metres away are queued and play `distancia / 343` seconds later (up to 200 in the queue). The `bala_pasa` event is not delayed, so the nearby crack arrives before the distant boom.
- Distance: a light weapon shot more than 350 metres away uses `disparo_lejano`; a cannon shot or bomb more than 1,200 metres away and an explosion more than 900 metres away use `explosion_lejana`.
- Within 40 metres of a bullet shot, `casquillo` plays and, with a bolt-action or precision rifle, `cerrojo`. Impacts on stone, metal or concrete sometimes add `rebote`. Explosions within 70 metres add `metralla`.
- `motor_arranque` when someone takes the wheel of a stopped vehicle; `avion_pasada` when a plane flying faster than 35 m/s passes within 140 metres and starts to move away; `sirena_antiaerea` in a loop if there are enemy aircraft within 550 metres of your base and you are within 400 metres of it; `respiracion` in a loop after about 7 seconds of running.

### Loading order

`juego/audio/sonidos.py` (`Banco`) loads, for each key:

1. If it is `sintetico`, it generates it with its fixed seed. It never changes.
2. It goes through the key's chain (the key and its fallbacks). For each one, in order: the files of the chosen pack (`audio.pack_sonidos`; `.ogg`, `.wav`, `.flac` or `.mp3`, and their `__N` takes) and, if there are none, those in the `sonidos` folder of the active mods (the last mod in the list wins). That way a new sound from a mod beats the pack's fallback, and a pack of real recordings uses its own fallback before mixing in a synthetic sound.
3. If neither the pack nor the mods have anything from the chain, it goes through the same chain in `data/sonidos/serie`. If it uses a fallback, it records it in `prestados`.
4. If there is still nothing: if the entry is `opcional`, nothing plays; otherwise, it synthesizes a simple substitute and notes it in the log, so the game is never silent.

Mods can also bring complete packs in `data/mods/<id>/packs/<pack>/`: they appear in the pack list in Options next to those in `data/sonidos/packs`. The example mod "Period Sound" brings the `archivo_1940` pack (the real recordings filtered like a 1940s newsreel).

When you change the pack, the equalization or its strength in Options (and, with the stereo engine, the per-ear treble), the bank reloads in the background since 1.4.8 (`Banco.recargar`): worker threads read, decode and equalize, and the main thread installs the keys little by little, each with all its takes at once. The voice tells you when it starts, every 25% if it takes more than a second and when it finishes. Loops already playing keep their previous buffer until they start again. Each take of a shot must be a single shot: the game plays one take per shot, at the weapon's rate of fire.

### Pack format

`data/sonidos/packs/<carpeta>/pack.json` (or `pack.fsd`, protected; the game reads both) with `nombre`, `autor`, `version`, `descripcion` and `licencia`, plus the sound files named after their key. The pack id is the folder name. The example pack (`data/sonidos/packs/ejemplo`) is CC0 and serves as a model.

Since 1.3.0, the factory pack is "Grabaciones reales (CC0)" (real recordings), `data/sonidos/packs/real_cc0` (`audio.pack_sonidos` is `real_cc0` by default; `serie` is the generated sounds). Anyone who had the `serie` pack is switched only once when opening 1.3.0; the `audio.pack_revisado_13` flag prevents it from happening again, so anyone who chooses `serie` again keeps it. In 1.2.0 it had 360 real recordings (from Freesound, under CC0 or in the public domain) covering the 154 replaceable sounds, with 3 to 5 takes for frequent sounds, and Second World War weapons, vehicles and aircraft when there are CC0 recordings of them. The `CREDITOS.md` in its folder gives, for each file, the key, the original title, the author, the page, the licence and the changes made (trimming, mono, normalization). It works like any other pack and does not change the orientation signals.

The content editor creates packs (New menu, Sound pack) and has a window to see which keys a pack includes, listen to them, and add, replace, add variants or remove files.

Technical recommendations: mono for everything that plays in 3D (everything except `ambiente`), 44.1 kHz, seamless loops, no leading silence and with volume headroom.

### Generating the built-in sounds

`herramientas/generar_sonidos.py` uses the Generador de Sonidos Extendidos (Extended Sound Generator, a separate program, MIT licence) to write `data/sonidos/serie/<clave>.ogg` from the `receta` and `params` of each entry:

- The recipe can be a text (an identifier from the generator's catalogue or a free description) or an object `{"familia": ..., "params": {...}}` with a physical model and its parameters.
- `params` are the generation parameters (duration, distance, environment, intensity, pitch, size, LUFS...).
- The tool sets `bucle=True` on looping entries and mono on everything that is not ambience, unless `params` says otherwise. Extra takes use `variacion=1, 2...`; everything is deterministic.

Usage, with the generator's Python:

```
<python del generador> herramientas\generar_sonidos.py --generador <carpeta del generador> [--solo a,b] [--forzar]
```

The folder can also go in the `GENERADOR_SONIDOS` variable. With `--comprobar` it generates nothing: it checks that each key has its file and that it follows the rules (mono, seamless loops, durations and peaks).

To add a new sound: add its entry to the catalogue, generate its file, use it from the code with its key, and run `herramientas\i18n.py extraer` to collect its description.

## Music

`juego/audio/musica.py` plays the music with `pygame.mixer.music`, separate from the 3D engine, so it does not use up OpenAL sources.

- Situations: `menu`, `carga`, `briefing`, `entrenamiento`, `combate_calma`, `combate_tension`, `combate_intenso`, `aire`, `mar`, `victoria`, `derrota`, `creditos`, `generador` and `sigilo`. Each one is a folder in `data/musica`.
- Music by era (1.3.0): in a match from another era (`Musica.era`, set by `partida.iniciar_local` according to the armies; for example `vietnam`), if the `<circunstancia>_<época>` folder exists and has tracks, those play. The built-in set includes `aire_vietnam`, `briefing_vietnam`, `combate_calma_vietnam`, `combate_tension_vietnam`, `combate_intenso_vietnam`, `derrota_vietnam`, `sigilo_vietnam` and `victoria_vietnam`. Outside the match, the era is empty again.
- Mods: the tracks in `data/mods/<id>/musica/<circunstancia>` are added to the built-in ones; if the mod says `"musica": "sustituir"` and brings tracks for that situation, only the mods' tracks play.
- When the situation changes, a random file is chosen from its folder (`.ogg`, `.mp3`, `.wav` or `.flac`), with a 0.9 s fade-out and a 1.5 s fade-in. All of them loop except `victoria` and `derrota`.
- Changes between combat situations are grouped: at most one every 8 seconds.
- Each screen declares its situation in the `musica` attribute. In a match, `PantallaJuego._musica_dinamica` chooses according to the context (plane, ship) and nearby combat (enemies detected within 120 metres and time since the last combat).
- An empty folder means silence in that situation.

`herramientas/generar_musica.py` composes and synthesizes the built-in music without recordings or AI models: pieces with tempo, key, chord progression and layers of synthetic instruments, a shared main theme, seamless loops and loudness adjusted per track. It is deterministic (seed by track name). Options: `--solo`, `--forzar`, `--lista`, `--partituras` and `--mod`. Since 1.3.0 the pieces are also written as JSON scores (function `pieza_json`): the new built-in ones are in `herramientas/musica/partituras` and a mod's in `<mod>/musica/partituras`; with `--mod <carpeta>` they are generated in `<mod>/musica/<circunstancia>`. `adjuntos/musica/PROMPTS_MUSICA.html` (created with `herramientas/prompts_musica_html.py`) has the prompts for external generators with a "Copiar" (Copy) button on each one. `adjuntos/musica/PROMPTS_MUSICA.md` has instructions for creating music with an external generator.

## Voices

`juego/audio/voces.py` loads the recordings at startup.

- `data/voces/frases.json` (`frases.fsd` in the compiled game): `voces` (the seven voice sets, with team, gender, description and the engine voice for each language) and `frases` (key, text in each language and group). 45 lines in version 1.0.0: radio, orders, shouts and command.
- Recordings: `data/voces/<idioma>/<voz>/<clave>.ogg` (or `.wav` or `.flac`). If the game language has no folder, `es` is used.
- Voice sets: `aliado_1` to `aliado_3`, `eje_1` to `eje_3` and `mando`. Each soldier always has the same voice according to their number (`Voces.voz_de`).
- Each recording is registered twice in the engine: as is (`voz/<voz>/<clave>`, for 3D shouts from whoever shouts) and with a radio effect (`radio/<voz>/<clave>`: band-pass from 300 to 3,000 Hz, soft saturation and static), computed at load time.
- `Voces.decir` returns the duration of the recording, or 0 if it does not exist; in that case the caller says it with the screen reader. The match screen delays the screen reader voice while a command recording is playing.

`herramientas/generar_voces.py` generates the recordings with Gradium's Phonon 40m multilingual model through the `ptts` package (or with SAPI 5 if Phonon does not work on the computer or `--sapi` is requested). It writes mono OGG at 24 kHz, without silences and with the peak at about −3 dBFS, and leaves in `data/voces/<idioma>/generado.json` which engine and voice were used and a fingerprint of each file. It does not redo what has not changed and never overwrites a `.wav` placed by hand. Options: `--motor`, `--idioma`, `--solo`, `--forzar`, `--sapi`, `--comprobar`, `--salida`, `--hilos`, `--narrador`, `--campanas` and `--mod` (lines from `<mod>/voces/frases.json`, campaigns from `<mod>/campanas` and output in `<mod>/voces`). The model is not included with the game.

Licence: the Phonon voices are CC BY-NC 4.0 (non-commercial, crediting Gradium). See `data/voces/CREDITOS.md` and `LICENSES_en.md`.

## Campaign narrator

Campaign narrations go in `data/voces/<idioma>/narrador/` with the names `<campaña>_prologo`, `<campaña>_epilogo`, `<campaña>_<n>_inicio` and `<campaña>_<n>_fin`. They are generated with `generar_voces.py --narrador` (and `--mod` for a mod's campaigns). If they are missing, the game's voice reads the text. In 1.3.0 there are Spanish recordings of the three original campaigns and of "Copper Skies" (`vn_eeuu`); the other campaigns are read by the voice for now. A mod's narrations go in `<mod>/voces/<idioma>/narrador/`.

The line catalogue (`frases.json`) has 64 lines in 1.3.0: 20 radio, 22 shouts, 12 command and 10 orders. Mods add their own in `voces/frases.json`.
