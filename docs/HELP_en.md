# Simplified Chinese language pack (`zh`): help and release notes

Simplified Chinese localization for **Sound Front (Frente Sonoro, Chinese title 《声临前线》) 1.4.7**. Almost all of it is data: the pack provides a readable `textos.json` catalogue and translated campaign and data JSON files; the game reads them just as it reads the protected `.fsd` files. There are also twelve small `.py` modules that fix names the original code showed without passing them through `tr()`; the 1.4.7 cx_Freeze launcher imports these `.py` files before the `.pyc` files shipped with the game.

## Coverage

| Area | Chinese status |
| --- | --- |
| Base interface catalogue (`data/idiomas/zh/textos.json`) | 4,976 entries, all in Chinese |
| Interface catalogues of the ten built-in mods | 2,219 entries, covering every key of each mod's English catalogue |
| Base campaigns (`data/campanas/*.json`) | 13/13, 740 nodes |
| Mod campaigns | 9/9, 387 nodes (22 campaigns and 1,127 nodes in total) |
| HTML manuals (`data/docs/*_zh.html`) | 7/7, 2,093 content blocks; the Spanish originals stay as the fallback |
| Base map, mission and operation metadata | 49 maps, 9 missions, 15 operations: names, descriptions, sides, flags, towns, zones, secrets |
| Mod map, mission and operation metadata | 45 maps, 27 missions, 12 operations: the same fields, all covered by the mod catalogues |
| Voice line texts (`data/voces/frases.json` and each mod's) | 82 base + 114 mod lines, all in Chinese |
| Built-in mods | 10/10: interface, campaigns, events, glossary, rules and challenges, complete `LEEME_zh.txt` |
| Developer guides | `docs/mods_zh.md`, `docs/packs_zh.md`, `docs/traducir_zh.md` |
| Player and developer documents | `README_zh.md`, `LEEME_zh.txt`, `CHANGELOG_zh.md`, folder readmes, `docs/HELP_zh.md` |

In total: **7,195 interface and data catalogue entries** (4,976 base + 2,219 mods), **196 voice line texts**, **22 campaigns / 1,127 nodes**, **7 manuals**, **94 maps**, **36 standalone missions** and **27 operations**.

The ten mods and their entry counts:

| Folder | English name | Interface entries | Campaign |
| --- | --- | ---: | --- |
| `sonido_de_epoca` | Period Sound | 33 | — |
| `ultima_trinchera` | The Last Trench: wave survival | 105 | `cinco_noches` (5 missions) |
| `guerra_de_corea` | Korean War (1950-1953) | 220 | `corea_calma_matutina` (7 missions) |
| `guerra_de_invierno` | Winter War (Finland, 1939-1940) | 223 | `invierno_finlandia` (7 missions) |
| `filipinas` | The Islands of the Promise (Philippines, 1941-1945) | 236 | `islas_de_la_promesa` (7 missions) |
| `archipielago_de_ceniza` | The Archipelago of Ash | 239 | `ac_la_ultima_campana` (7 missions) |
| `comandos` | Special Operations (1940-1945) | 243 | `comandos_operaciones` (7 missions) |
| `gran_guerra` | The Great War (1914-1918) | 348 | `gran_guerra_cartas` (6 missions) |
| `paracaidistas` | Wings and Silk: airborne operations (1941-1945) | 288 | `alas_y_seda` (7 missions) |
| `resistencia` | Resistance and Partisans (1941-1945) | 284 | `resistencia_voces` (7 missions) |

Each mod also has translated event names, glossary, standalone mission names, briefings and objectives, all map flag, town, secret, volcano and zone names, commander abilities, weather, operations, voice line texts, and a Chinese `LEEME_zh.txt`. `gran_guerra` also has a network rule set, and `sonido_de_epoca` also has listening challenges and the Chinese readme of the `archivo_1940` sound pack.

## What is not translated

- **Recorded voices** are still Spanish and English audio. The matching line texts are provided in Chinese under `"zh"`, so the screen reader and any subtitle screen show Chinese; the audio itself was not re-recorded.
- **Legal and credit files** (`LICENSE`, `LICENCIAS.md`, `LICENSES_en.md`, `data/**/CREDITOS.md`) keep their original text; they are licences and acknowledgements, not interface.
- **Internal engineering notes** (`docs/arquitectura.md`, `decisiones.md`, `continuidad.md`, `investigacion_mejoras.md`, `red*.md`, `requisitos.md`, `mapas_y_misiones.md`, `CHANGELOG.md`, `CONTRIBUTING.md`) stay in Spanish. The documents for players and for localization work are translated.
- **Historical proper names** (people, units, places, weapon models) keep their original names or use the common Chinese rendering; a short Chinese explanation is added the first time they appear, when readers may need it. Military ranks are now all translated; originals such as `Private`, `Schütze` or `Serzhant` are no longer kept.

## Installation

1. Unpack the archive over the game's root folder, next to `FrenteSonoro.exe`. Keep `lib\juego\*.py`: the 1.4.7 cx_Freeze launcher imports a `.py` file before the `.pyc` of the same name, and these twelve files carry the display fixes for maps, towns, volcanoes and objective zones, the mods menu, campaign characters, military ranks and weapon variants.
2. Run `quitar_fsd_para_chino.ps1` from the pack's root folder. It moves every `.fsd` that has a Chinese `.json` counterpart into `data\_fsd_backup_zh\`, and deletes nothing.
3. Start the game and choose **Options → General → Language → 简体中文 (Simplified Chinese)**. On a Chinese Windows, it is detected automatically while the language option stays on `auto`.
4. To restore the original files, run `quitar_fsd_para_chino.ps1 -Restaurar`.

You do not need to convert `.fsd` files: when there is no protected file, `cifrado.ruta()` falls back to the readable `.json`; the language folder is recognized because it contains `textos.json`.

## Translation principles

- **The Spanish original is the reference**; the English catalogue is only used for cross-checking, not as the source.
- **Screen readers first:** short sentences, Chinese full-width punctuation, no obscure abbreviations; numbers and units are written as they are said aloud.
- **Placeholders are kept word for word:** `{name}`, `{x@y}`, `%s`, `%(name)s`, command line switches (`--cooperativo`, `--listar`, `--guerra`), URLs, file names (`data/logs/actualizacion.log`, `alsoft.ini`) and data keys are never translated.
- **Key names follow Chinese Windows conventions:** `Shift`, `Ctrl`, `Alt`, Enter (回车), `Esc`, `Tab`, `Page Up`/`Page Down`, `Home`/`End`, Backspace (退格).
- **Consistent terminology:** `clase` 兵种 (class), `perfil` 配置方案 (profile), `complemento` 附加组件 (add-on), `mando` 手柄 (controller), `escuadra` 小队 (squad), `pelotón` 排 (platoon), `compañía` 连 (company), `batallón` 营 (battalion), `regimiento` 团 (regiment), `división` 师 (division), `bandera` 旗帜 (flag), `ticket` 票 (ticket), `carro` 坦克 (tank), `blindado` 装甲车 (armoured vehicle), `caza` 战斗机 (fighter), `bombardero` 轰炸机 (bomber), `avión de ataque` 攻击机 (attack aircraft), `destructor` 驱逐舰 (destroyer), `acorazado` 战列舰 (battleship), `portaaviones` 航空母舰 (aircraft carrier), `lancha de desembarco` 登陆艇 (landing craft), `mortero` 迫击炮 (mortar), `obús` 榴弹炮 (howitzer), `nido de ametralladora` 机枪巢 (machine gun nest), `mina direccional` 定向地雷 (directional mine).
- **46 pairs of base source texts differ only in capitalization** (`El Mercado`/`El mercado`, `A`/`a`, `Control`/`control`). They are different keys, are translated separately according to context, and must not be merged.
- Mod texts follow the tone of the base campaigns; real people and units keep their historical names, with a Chinese explanation when readers need it.
- When a typo, a copy-and-paste mismatch, or a wrong or missing side or unit name is found in the source, the Chinese text follows the correct counterpart and the issue is logged below; source errors are not copied.

## Source problems found and fixed

1. Several base entries had an English sentence stuck after the Spanish, for example *"Choose your language: press Enter here."*, *"To change the language, go down to the second option and press Enter."* and *"Choose the game language with the arrow keys and press Enter."*. The Chinese covers only the Spanish part.
2. Three base entries were cut off (`… con pulsar la palanca`, `… pulsando la palanca`); the Chinese completes them as "press the stick" (按下摇杆).
3. `cada hora y media` (every hour and a half) and `cada media hora` (every half hour) are kept distinct.
4. Campaign narration: `Nuts` (McAuliffe's famous reply) keeps the historical original word with a one-sentence Chinese explanation; the Assam Regiment, written only as "Assam" in the source, is rendered as "阿萨姆团" (Assam Regiment); `Dong Ap Bia` keeps the local name, with "伏兽山" (Mountain of the Crouching Beast) added.
5. The source `teclas.html` has inconsistent versions: the `title` says 1.4.7 and the `h1` says 1.4.5. The Chinese `teclas_zh.html` uses 1.4.7, following the `title`.
6. The source `manual.html` is out of date in two places: the document title says 1.3.0, and the installation steps tell players to download `FrenteSonoro-1.3.0.zip`, while the body already describes the 1.4.0 directional aids. The Chinese `manual_zh.html` changes both to 1.4.7; "de la 1.4.0" is kept as a historical note.
7. In `data/mods/filipinas/campanas/islas_de_la_promesa.json`, mission 5 names the rescue objective `el piloto derribado` (the downed pilot), but the person rescued in that mission is the prisoner of war Harlan, not a pilot. The Chinese uses "prisoner of war" (战俘) and registers the key `el prisionero`; the source objective name should be corrected.
8. The briefing and narration of mission 5 of the same mod already speak of a prisoner of war, which confirms the objective name is a copy-and-paste error from mission 2.
9. The narration in `data/mods/resistencia` mixed in the English or Chinese label "Filas Grises" (Grey Ranks, 灰色军团); the Chinese consistently uses "灰色军团".
10. The town and volcano names stored in `data/mapas/*.json` and in mod maps were shown by the original generator without `tr()`. The patch translates them at generation time; otherwise the Chinese interface would show Spanish place names (`Douvres`, `La Madre Ceniza`).
11. The base mission objective zone `Base de Aliados` only existed in the data and never reached the extracted catalogue; it is now translated as "盟军基地" (Allied base). The extractor has been extended to objective zones and to map fields embedded in missions.
12. A medic note in `data/datos/clases.json` never reached the catalogue; it is now translated.
13. Mod maps had 144 flag, town, zone and team names missing from the catalogues (such as `Armia Krajowa`, `Bryggen`, `Passchendaele`); they are now all in the matching `idiomas/zh/textos.json`.
14. `data/mods/resistencia/datos/naciones.json` had the internal identifier `res_partisanos` filled in by mistake as a side's nickname; the source is changed to `partisanos`, and the Chinese is "游击队员" (partisans).
15. The term `USAFFE` in `data/mods/filipinas/datos/glosario.json` only had the abbreviation; the Chinese term is completed as "USAFFE (United States Army Forces in the Far East)", and the definition and example are kept.
16. The rank table (`rangos` in `progresion.json`), the ranks in bot names, weapon era variant names, sound pack names and descriptions, and mod licence notes used to be shown directly in Spanish or English; they are now all translated and shown through `tr()`.
17. The names, descriptions and authors in the mods menu, and campaign character names, objective zones and retreat points, used to be shown as raw strings; they now all go through `tr()` or `campanas.texto()`.
18. The descriptive metadata in the music catalogue (instrumentation, mode, tempo notes) was in Spanish; it has been added to the matching mod catalogues, ready for searching and for future use in the interface.

## Checks performed

- `python herramientas/i18n.py comprobar --idioma zh` → `4976 textos, 0 sin traducir, 0 con huecos mal.` (4976 texts, 0 untranslated, 0 with bad placeholders.)
- Base catalogue: 4,976/4,976 keys present, no empty values, no duplicate ids; the set of `{…}`, `%s` and `%(…)s` markers in each entry matches the Spanish source exactly.
- Base campaigns: 13/13 files and 740/740 nodes have a non-empty `"zh"`.
- Mod catalogues: 2,219 entries; every English key is covered; the extra keys are proper names that only exist as Spanish strings (map flags, towns and zones, `el prisionero`, extra character names and so on).
- Mod campaigns: 9/9 files and 387/387 nodes have a non-empty `"zh"`; every file still parses as JSON.
- Map, mission and operation audit: 94 maps, 36 standalone missions and 27 operations; every name, description, team, flag, town, zone and secret, and every operation phase and narration, resolves to Chinese through the merged catalogues.
- Voice texts: 82/82 base lines and 114/114 mod lines have `"zh"`; none is missing Chinese.
- Mod data: every event and glossary term has a `"zh"` object; the `gran_guerra` rules and the `sonido_de_epoca` challenges are equally complete.
- Manual check: all 7 `*_zh.html` files have `lang="zh-CN"`, and every extracted block contains Chinese; the opening and closing counts of `strong`, `kbd`, `a`, `ul`, `li`, `code`, `p`, `h1`–`h3`, `table`, `tr` and `td` match the source; every internal anchor (`#menus`, `#orientacion`, `#explorador`, `#mando`, `#mezcla`…) still resolves, and internal links point to the sibling `_zh.html` files. The Spanish originals are unchanged.
- Release check (with `FRENTE_DATA` pointing to the installed game): all ten mods appear with their Chinese names, all 22 campaigns return a Chinese title through `campanas.texto()`, and `tr()` returns Chinese for mod weapons, maps and zones.
- Frozen 1.4.7 build check: the cx_Freeze launcher loads the patch `.py` files from `lib/juego/` before the shipped `.pyc`; the startup test shows no traceback, and generated maps return Chinese town and volcano names.
- Every modified JSON file parses; the source differences only add `"zh"` values inside existing objects or add catalogue keys; the code differences only send strings that were shown directly through `tr()`.

## Contributing to the translation

Edit `data/idiomas/zh/textos.json` in UTF-8, keep the Spanish keys unchanged, and then run:

```
python herramientas/i18n.py comprobar --idioma zh
```

The glossary and the data texts accept a `"zh"` object next to `"es"` and `"en"`. Mod catalogues keep the same structure in `data/mods/<mod>/idiomas/zh/textos.json`; mod campaigns accept a `"zh"` string next to each translatable node.

## Licence

The same as the project: PolyForm Noncommercial 1.0.0; content under CC BY-NC-SA 4.0.
