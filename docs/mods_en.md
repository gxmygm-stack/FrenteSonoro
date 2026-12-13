# How to make a Sound Front mod

A mod extends the game without touching anything built in: you copy its folder into `data/mods/` and, when you open the
game, it appears in the **Mods** menu (main menu), where you can turn it on, turn it off and read its description. Changes
take effect when you open the game again.

Everything you can edit is JSON or sound files: weapons, classes, vehicles, armies, artificial intelligence, maps,
missions, campaigns, the sound catalogue, music scores, voice lines and translations. The logic (how a helicopter
flies, how napalm burns) is in the game code, and all mods use it.

The ten example mods that come with the game are in `data/mods/`: open them and see how they are made.

## A mod's folder

    data/mods/mi_mod/
        mod.json                 the mod card (required)
        LEEME.txt                what is read in the Mods menu: what it includes and how it is made
        datos/                   armas.json, clases.json, vehiculos.json, naciones.json, ia.json and, since 1.4.0,
                                 comandante.json, clima.json, logistica.json, progresion.json, eventos.json,
                                 glosario.json, reglas.json and retos.json
        operaciones/             chained operations (1.4.0)
        mapas/                   map cards
        misiones/                standalone missions
        fuentes/campanas*.json   the campaign script (what you write)
        campanas/                the built campaigns (the tool creates them)
        sonidos/                 catalogo.json and the <clave>.ogg files
        packs/<id>/              complete sound packs (optional)
        musica/partituras/       JSON music scores
        musica/<circunstancia>/  the tracks (the tool creates them or you add them)
        voces/frases.json        new voice lines
        voces/<idioma>/<voz>/    the recordings (the tool creates them or you record them)
        voces/<idioma>/narrador/ the narration of its campaigns
        idiomas/<código>/textos.json   translations of the mod's texts

Only `mod.json` is required; add whatever else the mod needs.

## The mod card: mod.json

    {
     "id": "mi_mod",
     "nombre": "Mi mod",
     "autor": "Tu nombre",
     "version": "1.0",
     "descripcion": "Una frase que se oye en el menú Mods.",
     "licencia": "CC BY 4.0",
     "activo_por_defecto": true,
     "requiere_version": "1.4.0",
     "musica": "sumar"
    }

- `id`: no spaces or accents; it is also the folder name.
- `activo_por_defecto`: if it is `false`, the player has to turn it on in the Mods menu.
- `musica`: `sumar` (the mod's tracks are added to the built-in ones) or `sustituir` (only the mod's tracks play in the
  situations it brings tracks for).

## Game data (datos folder)

Each file has the same shape as the built-in one in `data/datos/` and is merged on top **by identifier**:

- A new identifier adds a weapon, a class, a vehicle or an army.
- An identifier that already exists changes only the fields you write (for example `{"m1_garand": {"daño": 55}}`).
- In `naciones.json`, the `armas` and `vehiculos` tables of an existing army are also merged: you can give the
  United States one more vehicle without repeating everything else.

### Weapons

The easiest way is to start from a similar weapon. The fields are explained in `_info` in `data/datos/armas.json`. What
matters for a new historical weapon:

- `base`: the generic family (fusil, carabina, subfusil, ametralladora, ametralladora_apoyo, precision, pistola,
  pistola_silenciada, escopeta, antitanque, granada, mortero, lanzallamas, lanzagranadas, mina, claymore, trampa...).
  With it, the game, the bots and the sound know what it is.
- `modo`: bala, proyectil, lanzar, colocar, carga, herramienta, observar, cuerpo, llama or mortero.
- `nacion`: the army it belongs to (for information).
- `sonido`, `sonido_recarga`, `sonido_explosion`, `sonido_vacio`: keys from the sound catalogue.
- Special fields: `perdigones` (shotgun), `emplazada` (a machine gun that is only accurate when crouching or prone),
  `silenciada`, `ruido` (how many metres away the shot is heard), `napalm` ({"radio", "duracion", "daño"}),
  `antipersona`, `direccional`, `activacion` and `sin_explosion` (mines and traps).

### Vehicles

The same: start from a generic one (`base`: jeep, blindado, tanque, caza, bombardero, lancha, destructor, antiaereo,
artilleria, ametralladora_fija, helicoptero...). Key fields: `vida`, `blindaje` (0, 1, 2), `velocidad_max`, `giro`,
`motor` (sound key), `asientos` (with their `armas`, `torreta`, `protegido`, `indirecto`), `punto_aparicion`
and, on aircraft, `sirena` (the sound when diving). A helicopter has `"categoria": "aire", "locomocion": "helicoptero"`.

### Armies (naciones.json)

    "finlandia": {
     "nombre": "Finlandia", "ejercito": "Ejército finlandés", "gentilicio": "finlandeses", "era": "segunda_guerra",
     "descripcion": "...", "grito": "clamor_finlandia",
     "armas": {"fusil": ["m39"], "subfusil": ["suomi_kp31"], "lanzallamas": []},
     "vehiculos": {"tanque": "t26_capturado", "caza": "fokker_d21", "helicoptero": null}
    }

- `copia`: the id of another army to start from; you only write what changes (its `armas` and `vehiculos` tables
  are merged with the original's).
- `armas`: generic family -> list of the army's weapons; the first is the default one and the others are chosen when
  spawning. An empty list means that army does not have that weapon.
- `vehiculos`: generic map vehicle -> the army's vehicle. `null`: it does not have that vehicle (it is not placed).
- `era`: `segunda_guerra`, `vietnam` or a new one you invent (for example `corea`); new eras appear in the
  quick match with their identifier.
- `tuneles`: number of hidden tunnel entrances that army spawns from.
- `grito`: optional sound key that plays when a group from that army shouts in combat.

### Intelligence (ia.json)

Add the doctrine of your armies in `doctrina` (look at the built-in ones in `data/datos/ia.json`: aggressiveness,
caution, flanking, grenades, morale, retreat threshold, banzai charge, ambush, machine gun use...). You can also change
the difficulty levels.

### Classes

`clases.json` defines the slots of each class with **generic** weapons: each army turns them into its own.
A new class from a mod appears in the menus after the built-in ones. With `"naciones": ["finlandia"]` only those armies
can choose it (for example, a skier with `"velocidad": 1.25`).


## Maps

A map card is short: the generator builds the terrain. Copy one of `data/mapas/h_*.json` and change:

- `id`, `nombre`, `descripcion`, `orden` (preferably 300 and up for mods), `guerra`, `historico` (true if
  you want it to appear in Historical battles).
- `bioma`: campo, desierto, costa, islas or puerto (the shape of the terrain and the water).
- `paisaje`: nieve, ruinas, selva, volcan, bocage, estepa, montana, tropical or empty (vegetation, ground and sound).
- `tamano` (500 to 4000 metres), `relieve`, `vegetacion`, `num_pueblos`, `semilla`.
- `nombres_banderas` with `orden_banderas: true`: the places in order, from the first side's base to the second's.
- `nombres_pueblos`, `nombre_volcan` (the main mountain).
- `equipos`: {"A": {"nombre", "nacion", "vehiculos": {...changes...}, "tuneles": n}, "B": {...}}.
- `helicopteros`: true to put helipads in the bases; `aviacion`, `armada`, `blindados`.
- `portaaviones`: false so that, in the costa and islas biomes, the first side does not start on an aircraft carrier
  but on land (for example, an island taken by paratroopers).

- `pasos`: changes the footstep sound for each ground type, for example `{"nieve": "paso_hielo"}` (grounds: hierba,
  tierra, arena, roca, piedra, agua, madera, metal, hormigon, nieve, barro, escombros).
- `ambiente`: the general sound ambience of the map;
 the sound `amb_<ambiente>` plays (for example `"ambiente": "geiseres"`
  with an `amb_geiseres` sound in the mod's catalogue).

Test it in the game with Historical battles or Quick match.

## Missions and campaigns

Standalone missions are made with the game's mission generator (Create) and copied from `data/misiones_usuario`
to the mod's `misiones` folder.

Campaigns are written as a script in `fuentes/campanas_<lo_que_sea>.json` following `docs/guia_guion_campanas.md`
(texts in Spanish and English, narrations, characters, mission templates) and are built with:

    .venv\Scripts\python.exe herramientas\crear_campanas.py --mod data\mods\mi_mod

It works even if the mod is turned off in the Mods menu. In the script, each mission can have `nombres_objetivos`:
a list with the name of each objective, in order (for example "El puente de Pegasus"), which replaces the name
the generator gives it.

## Sounds

1. Write the new keys in `sonidos/catalogo.json`, with the same format as `data/sonidos/catalogo.json`:

        {"sonidos": [{"clave": "disparo_suomi", "categoria": "efectos", "grupo": "Armas", "bucle": false,
          "descripcion": "Ráfaga del Suomi.", "receta": "disparo_subfusil", "params": {"duracion": 0.4, "lufs": -15, "tono": 0.2},
          "variantes": 3, "respaldo": "disparo_subfusil"}]}

   `respaldo` is the sound used if the file is missing. `opcional: true` means that, if it is missing, nothing plays.
2. Put the `<clave>.ogg` files (and `<clave>__2.ogg`...) in `sonidos/`: your own recordings or ones with a free licence,
   or generated with the Generador de Sonidos Extendidos (Extended Sound Generator):

        <python del generador> herramientas\generar_sonidos.py --generador <carpeta del generador> --catalogo data\mods\mi_mod\sonidos\catalogo.json --salida data\mods\mi_mod\sonidos

3. If you also have real recordings, put them in `packs/real_cc0/` with the same names (`<clave>.ogg`,
   `<clave>__2.ogg`...) and a `CREDITOS.md` with the author, page, licence and changes for each file. You do not need
   a `pack.json`: that folder is not a new pack, but the mod's part of the "Grabaciones reales (CC0)" (real recordings)
   pack, which is the default one. With that pack chosen, the recordings play; with the "Generated sounds" pack, the
   synthetic ones from `sonidos/` play. The same applies to any other pack: `packs/<id del pack>/` with the mod's keys.
   The ten example mods do it this way: all their recordings are from Freesound under the CC0 licence, and each one has
   its credits in `packs/real_cc0/CREDITOS.md`.

Order in which each sound is looked for: the exact key in the chosen pack, then in the version of that pack that the
mods bring (`packs/<id>/`), and then in the mods' sounds; if it is not there, its `respaldo` in the same order; and
finally the built-in sounds. That way a new sound from a mod plays even if the pack has its fallback, with the real pack
it plays recorded and not synthetic, and a pack of real recordings never mixes in a synthetic sound if it has a similar
one.



## Music

Music is written as a JSON score in `musica/partituras/*.json` (see `herramientas/generar_musica.py`, function
`pieza_json`, and the scores of the example mods) and is generated with:

    .venv\Scripts\python.exe herramientas\generar_musica.py --mod data\mods\mi_mod

The track goes to `musica/<circunstancia>/`. Situations: menu, carga, briefing, entrenamiento, combate_calma,
combate_tension, combate_intenso, aire, mar, victoria, derrota, creditos, generador, sigilo. For an era, add
`_<época>` (for example `combate_intenso_vietnam` or `combate_tension_segunda_guerra`): it plays only in battles
of that era. Second World War music (`_segunda_guerra`) is added to the built-in music; music for any other
era replaces it in that era's matches. You can also put
OGG, MP3, WAV or FLAC files you composed yourself there directly.

## Voices

- `voces/frases.json`: {"frases": {"clave": {"grupo": "radio", "es": "...", "en": "..."}}} (see `data/voces/frases.json`).
- Recordings in `voces/<idioma>/<voz>/<clave>.ogg`, or generated:

        D:\...\python con Phonon herramientas\generar_voces.py --motor <modelo> --idioma es,en --mod data\mods\mi_mod
        ... la misma orden con --narrador genera la narración de las campañas del mod

  (The second line means: the same command with --narrador generates the narration of the mod's campaigns.)

## Translations

The mod's texts (weapon names, descriptions, maps, missions) are written in Spanish, and their translation goes in
`idiomas/en/textos.json`: {"textos": {"Texto en español": "Text in English"}}. A mod can bring a whole new language:
`idiomas/fr/idioma.json` ({"nombre": "Français"}) and `idiomas/fr/textos.json`.

## What is new in 1.4.0 for mods

The ten example mods are adapted to 1.4.0 (version 1.1 of each mod), and each `LEEME.txt` explains at the end, file
by file, what it uses. The most complete one is `gran_guerra`. Everything is JSON and is merged with the built-in data:
you do not need to repeat anything.

### How the new data is merged

`comandante.json`, `clima.json`, `logistica.json`, `eventos.json`, `progresion.json`, `reglas.json`, `glosario.json`,
`retos.json` and `heridas.json` in the mod's `datos` folder are merged **deeply** with the built-in ones
(`juego/simulacion/datos.py`, `_leer` and `_mezclar`):

- A dictionary is merged key by key at any depth: `{"obras": {"tipos": {"trinchera_gg": {...}}}}` adds
  one structure and keeps the built-in ones and the rest of `obras`.
- A list of items with `id` (events, glossary terms, challenges, badges) is merged by `id`: a new one is
  added and one that already exists is changed.
- Any other value from the mod (a number, a text, a list without `id` such as `umbrales`) replaces the built-in one.

Mods are usually active at the same time, and almost all of this applies to every match. That is why anything that
belongs only to your era goes by era or by army, as explained below, and new identifiers carry the mod's prefix.

### Commander (comandante.json)

    {"por_era": {"primera_guerra": {
        "reconocimiento": {"nombre": "Avión de observación", "descripcion": "...", "retraso": 18,
                           "sonido": "motor_biplano_lineal_gg"},
        "suministros": {"nombre": "Columna de porteadores", "sonido": "paso_barro"}}},
     "por_nacion": {"gg_alemania": {"artilleria": {"arma": "gg_fk96_77"}},
                    "china_corea": {"napalm": null}}}

- `por_era` changes the abilities of the armies of that era (the `era` in `naciones.json`), and `por_nacion` those of
  one army. Do not use `por_era` with `segunda_guerra` or `vietnam`: you would change the built-in battles. Use
  `por_nacion`.
- Each change is written on top of the built-in ability: `nombre`, `descripcion`, `coste`, `recarga`, `retraso`,
  `duracion`, `proyectiles`, `dispersion`, `radio`, `daño`, `marcar_s`, `suministro`, `tickets`...
- `arma`: the weapon whose explosion is heard and does damage (a weapon from `armas.json`; if it has `napalm`, it leaves
  fire).
- `sonido`: the key that is heard (the artillery firing, the aircraft, the supply drop or the arrival of
  reinforcements); `sonido_silbido`: the sound of the incoming shell.
- `null` removes the ability. A new ability (for example `napalm`) has `"como"`: what it does (`artilleria`,
  `humo`, `reconocimiento`, `suministros` or `refuerzos`). The commander bot uses it too.
- The player hears the names of their army's abilities on the commander's radio and in the announcements.

### Weather (clima.json)

    {"estados": {"ventisca_chosin": {"nombre": "ventisca", "como": "nieve", "vista": 0.35, "oido": 0.6,
                                     "barro": 0.05, "frena": 0.4, "aviso": "La ventisca ciega..."}}}

- `como`: the built-in state (despejado, viento, niebla, lluvia, tormenta or nieve) it sounds like and that masks
  footsteps in the same way; `vista` and `oido` multiply what bots and player see and hear; `barro` is the mud per
  minute; `frena`, how much it slows land vehicles; `aviso`, what is said when it arrives.
- It is used in the map card (`"clima": {"dinamico": true, "inicial": "nieve", "estados": {"nieve": 3,
  "ventisca_chosin": 2}}`, with the weight of each state) and in the phases of operations (`"clima": "ventisca_chosin"`).
- Use your own identifier (`ventisca_chosin`, `aguacero`, `monzon`, `lluvia_de_ceniza`) so you do not overwrite another
  mod.

### Logistics and field works (logistica.json)

`{"obras": {"tipos": {"trinchera_gg": {"nombre", "coste", "segundos", "radio", "alto", "sonido"}}}}` adds a type of
field work (with `vehiculo` instead of `radio` and `alto`, the work is a fixed weapon). The map card says which ones its
engineers build: `"tipos_obra": ["trinchera_gg", "alambrada", "nido"]`.

### Maps: zones, secrets and anniversary

- `zonas`: `[{"nombre", "descripcion"}]` adds the description to zones the generator already names (the flags and
  the towns); `[{"nombre", "x", "y", "radio", "ambiente", "descripcion"}]` is a new place (x and y in metres from the
  corner). They are heard when you enter and with Shift+L.
- `secretos`: `[{"tipo": "lugar", "cerca": "<nombre de una bandera>", "nombre", "texto"}]`, or with `pos` if the place
  cannot be chosen automatically (a very steep peak).
- `aniversario`: `"1916-10-24"`. On that day the battle appears first in Historical battles.

### Chained operations (operaciones folder)

One file per operation, like those in `data/operaciones`: `id`, `orden` (preferably 330 and up, not repeating another
mod's), `nombre`, `guerra`, `descripcion`, `narracion`, `tickets`, `batallones`, `clima_dinamico`, `fases` (from 2 to 4,
each with `mapa`, `nombre`, `narracion`, `hora`, `clima` and `invertir: true` if side A of the operation is side B of that
map), `refuerzos`, `final_A`, `final_B` and `bandos`. Besides `tipo` and `nombre`, each reinforcement can have: `sonido`
(the key heard on arrival), `arma` (the explosion), `alfombra` (true: a line of bombs; false: impacts around
the target), `impactos`, `duracion_s`, `llegada_s` and `tickets`.

### Ranks, events, glossary, rules and challenges

- `progresion.json`: `{"rangos": {"<ejército>": [nine ranks, from lowest to highest]}}`, in the army's language.
- `eventos.json`: `{"eventos": [{"id", "nombre": {"es", "en"}, "fecha": "MM-DD", "mapa", "multiplicador"}]}`.
- `glosario.json`: `{"terminos": [{"id", "es": {"termino", "definicion", "ejemplo"}, "en": {"term", "definition", "example"}}]}`.
- `reglas.json`: `{"conjuntos": {"<id>": {"orden", "nombre": {"es", "en"}, "descripcion": {"es", "en"}, ...}}}`; anything
  not written comes from `estandar`.
- `retos.json`: `{"retos": [{"id", "tipo", "nombre": {...}, "descripcion": {...}, ...}]}`, like the built-in ones; a
  challenge can use the mod's sound keys.

### Translations

The Spanish texts of zones, secrets, abilities, weather states, field works and operations go through translation:
put their English version in `idiomas/en/textos.json`. The glossary, events, rules and challenges are already written in
both languages. The test `pruebas/test_mods_140.py` checks the ten example mods.

## Checking the mod

1. Copy the folder to `data/mods/`, open the game and go to **Mods**: it must show as active.
2. Look at the log `data/logs/sesion.log`: if a JSON file has an error, it says so.
3. Play its maps in Quick match or Historical battles, and its campaigns in Campaigns.
4. The content editor also opens the mods' JSON files.

## Licences

Put the licence of your mod, and of every sound, piece of music or voice that is not yours, in `mod.json` and in
`LEEME.txt`. Voices generated with the Phonon model have a CC BY-NC 4.0 (non-commercial) licence.
