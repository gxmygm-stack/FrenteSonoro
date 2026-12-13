# Simplified Chinese language pack (`zh`) — help and release notes

Drop-in Simplified Chinese localisation for **Frente Sonoro 1.4.7**. Almost everything is data: the pack ships readable
`textos.json` catalogues and translated campaign/data JSON, which the released game loads exactly like the
protected `.fsd` files. Seven small `.py` modules fix names that the original code printed without `tr()`; the
1.4.7 cx_Freeze launcher imports those ahead of its shipped `.pyc`.

## Coverage

| Area | Chinese |
| --- | --- |
| Base UI catalogue (`data/idiomas/zh/textos.json`) | 4,877 of 4,877 entries |
| Ten bundled mods' UI catalogues | 2,108 entries, 100 % of each mod's English catalogue |
| Base campaigns (`data/campanas/*.json`) | 13 of 13, 740 nodes |
| Mod campaigns | 9 of 9, 387 nodes (22 campaigns in total, 1,127 nodes) |
| HTML manuals (`data/docs/*_zh.html`) | 7 of 7, 2,093 blocks; Spanish originals kept as fallback |
| Base map / mission / operation metadata | 49 maps, 9 missions, 15 operations: names, descriptions, teams, flags, towns, zones, secrets |
| Mod map / mission / operation metadata | 45 maps, 27 missions, 12 operations: same fields, 100 % covered by the mod catalogues |
| Voice-line text (`data/voces/frases.json` and each mod) | 82 base lines + 114 mod lines, all with Chinese text |
| Bundled mods | 10 of 10: UI, campaigns, events, glossary, rules/challenges, full `LEEME_zh.txt` |
| Developer guides | `docs/mods_zh.md`, `docs/packs_zh.md`, `docs/traducir_zh.md` |
| Player/developer docs | `README_zh.md`, `LEEME_zh.txt`, `CHANGELOG_zh.md`, folder guides, `docs/HELP_zh.md` |

Totals: **6,985 UI/data catalogue entries** (4,877 base + 2,108 mod), **196 voice-line strings**, **22 campaigns /
1,127 nodes**, **7 manuals**, **94 maps**, **36 standalone missions**, **27 operations**.

The ten mods and their key counts:

| Folder | Chinese name | UI strings | Campaign |
| --- | --- | ---: | --- |
| `sonido_de_epoca` | 时代之声 | 27 | — |
| `ultima_trinchera` | 最后一道战壕：波次生存 | 101 | `cinco_noches` (5 missions) |
| `guerra_de_corea` | 朝鲜战争（1950—1953） | 201 | `corea_calma_matutina` (7) |
| `guerra_de_invierno` | 冬季战争（芬兰，1939—1940） | 205 | `invierno_finlandia` (7) |
| `filipinas` | 应许之岛（菲律宾，1941—1945） | 235 | `islas_de_la_promesa` (7) |
| `archipielago_de_ceniza` | 灰烬群岛（1943—1947） | 228 | `ac_la_ultima_campana` (7) |
| `comandos` | 特种作战（1940—1945） | 228 | `comandos_operaciones` (7) |
| `gran_guerra` | 大战（1914—1918） | 325 | `gran_guerra_cartas` (6) |
| `paracaidistas` | 翅膀与丝绸：空降作战（1941—1945） | 282 | `alas_y_seda` (7) |
| `resistencia` | 抵抗与游击（1941—1945） | 276 | `resistencia_voces` (7) |

Each mod also has translated event names, glossary terms, standalone mission names/briefings/objectives, every map
flag/town/secret/volcano and zone name, commander abilities, weather, operations, voice-line text and a Chinese
`LEEME.txt`; `gran_guerra` also has its network rule set, and `sonido_de_epoca` its listening challenges.

## What is not translated

- **Recorded voice lines** are Spanish/English audio. Their transcript strings now carry Chinese in `"zh"`, so the
  screen reader and any subtitle surface read Chinese; the audio itself is not re-recorded.
- **Rank names** keep the national originals (`Private`, `Schütze`, `Serzhant`…), the same as the English pack.
- **Legal and attribution files** (`LICENSE`, `LICENCIAS.md`, `LICENSES_en.md`, `data/**/CREDITOS.md`) stay in
  their original language; they are licences and credits, not UI.
- **Internal engineering notes** (`docs/arquitectura.md`, `decisiones.md`, `continuidad.md`,
  `investigacion_mejoras.md`, `red*.md`, `requisitos.md`, `mapas_y_misiones.md`, `CHANGELOG.md`,
  `CONTRIBUTING.md`) remain in Spanish. Player-facing and localisation-facing documentation is translated.

## Installation

1. Copy the package over the game root, next to `FrenteSonoro.exe`. Keep the `lib\juego\*.py` files: 1.4.7's
   cx_Freeze launcher imports a same-named `.py` ahead of its shipped `.pyc`, and those seven files carry the
   map/town/volcano/objective fixes.
2. Run `quitar_fsd_para_chino.ps1` from the package root. It moves every `.fsd` that has a Chinese `.json`
   counterpart into `data\_fsd_backup_zh\`; no file is deleted.
3. Start the game and choose **Options → General → Language → 简体中文**. On Chinese Windows the language is
   detected automatically when the option is left on `auto`.
4. To restore the original files, run `quitar_fsd_para_chino.ps1 -Restaurar`.

No `.fsd` conversion is needed: `cifrado.ruta()` falls back to readable `.json` when no protected file is present,
and the language is discovered because the folder contains `textos.json`.

## Translation policy

- The **Spanish source is authoritative**; the English catalogue was used as a cross-check, not as a base.
- **Screen-reader first:** short sentences, full-width Chinese punctuation, no cryptic abbreviations, numbers and
  units written the way they are read aloud.
- **Placeholders are preserved verbatim:** `{name}`, `{x@y}`, `%s`, `%(name)s`, command-line flags
  (`--cooperativo`, `--listar`, `--guerra`), URLs, file names (`data/logs/actualizacion.log`, `alsoft.ini`) and
  data keys are never translated.
- **Key names follow Chinese Windows conventions:** `Shift`, `Ctrl`, `Alt`, 回车 (Enter), `Esc`, `Tab`,
  `Page Up`/`Page Down`, `Home`/`End`, 退格 (Backspace).
- **Terminology** is uniform across the catalogue and all mods: `clase` 兵种, `perfil` 配置方案,
  `complemento` 附加组件, `mando` 手柄, `escuadra` 小队, `pelotón` 排, `compañía` 连, `batallón` 营,
  `regimiento` 团, `división` 师, `bandera` 旗帜, `ticket` 票, `carro` 坦克, `blindado` 装甲车,
  `caza` 战斗机, `bombardero` 轰炸机, `avión de ataque` 攻击机, `destructor` 驱逐舰,
  `acorazado` 战列舰, `portaaviones` 航空母舰, `lancha de desembarco` 登陆艇, `mortero` 迫击炮,
  `obús` 榴弹炮, `nido de ametralladora` 机枪巢, `mina direccional` 定向地雷.
- **46 base source pairs differ only in capitalisation** (`El Mercado`/`El mercado`, `A`/`a`, `Control`/`control`).
  They are distinct keys and were translated separately according to context; they must not be merged.
- Mod prose follows the same voice as the base campaigns; real people and units keep their historical names, with
  a Chinese gloss where a reader needs it.

## Source-text issues found (corrected in Chinese, worth fixing upstream)

1. Several base entries end with a stray English sentence glued to the Spanish text, e.g. *“Choose your language:
   press Enter here.”*, *“To change the language, go down to the second option and press Enter.”* and
   *“Choose the game language with the arrow keys and press Enter.”* The Chinese covers the Spanish part only.
2. Three base entries are truncated (`… con pulsar la palanca`, `… pulsando la palanca`); the Chinese completes
   the meaning as “by pressing the stick”.
3. `cada hora y media` (every hour and a half) and `cada media hora` (every half hour) are kept distinct.
4. Campaign narrative: `Nuts` (McAuliffe's reply) is kept as the historical word with a one-word gloss;
   the Assam Regiment appears only as “Assam” and is rendered 阿萨姆团; `Dong Ap Bia` is kept as the local
   name beside 伏兽山.
5. The source `teclas.html` had a version mismatch: the `title` said 1.4.7 while the `h1` said 1.4.5. The Chinese
   `teclas_zh.html` follows the `title` and reads 1.4.7.
6. The source `manual.html` was stale in two places: the document title said 1.3.0 and the install step told players
   to download `FrenteSonoro-1.3.0.zip`, while the body already documents the 1.4.0 orientation aids. The Chinese
   `manual_zh.html` reads 1.4.7 in both places. The reference to the aids “de la 1.4.0” is historical and is kept.
7. `data/mods/filipinas/campanas/islas_de_la_promesa.json`, mission 5, names the rescue objective
   `el piloto derribado` (“the downed pilot”), but the mission rescues the prisoner Harlan, not a pilot. The
   Chinese uses 战俘 and registers the key `el prisionero`; the source objective name should be corrected.
8. `data/mods/filipinas` mission 5 briefing and narration already speak of a prisoner, confirming the objective
   name is a copy-paste slip from mission 2.
9. `data/mods/resistencia` had a mixed English/Chinese label in the source narration (“Filas Grises”, the Grey
   Ranks); the Chinese uses 灰色军团 consistently.
10. `data/mapas/*.json` and mod maps store village names and volcano names that the original generator printed
    without passing through `tr()`. The patch translates them at generation time; otherwise a Chinese UI would show
    Spanish toponyms (`Douvres`, `La Madre Ceniza`).
11. The base mission objective zone `Base de Aliados` existed only as data and was absent from the extraction
    catalogue; it is now translated as 盟军基地. The extractor was extended to cover objective zones and embedded
    mission-map fields.
12. `data/datos/clases.json` has a medical-class note that was never in the catalogue; it is now translated.
13. Mod maps had 144 flag/town/zone/team names absent from their catalogues (e.g. `Armia Krajowa`, `Bryggen`,
    `Passchendaele`); all are now in the corresponding `idiomas/zh/textos.json`.

## Verification performed

- `python herramientas/i18n.py comprobar --idioma zh` → `4877 textos, 0 sin traducir, 0 con huecos mal.`
- Extra QC: 4,877/4,877 base keys present, no empty values, no duplicate ids, and the `{…}` plus `%s`/`%(…)s`
  token sets identical to the Spanish source for every entry.
- Base campaigns: 13/13 files, 740/740 nodes carry a non-empty `"zh"`.
- Mod catalogues: 2,108 entries; every English key is covered, and the extra keys are intentional names that only
  existed as Spanish strings (map flags/towns/zones, `el prisionero`, extra character names, and so on).
- Mod campaigns: 9/9 files, 387/387 nodes carry a non-empty `"zh"`; every file still parses as JSON.
- Map/mission/operation audit: 94 maps, 36 standalone missions and 27 operations; every name, description, team,
  flag, town, zone, secret and operation phase/narration resolves to Chinese through the merged catalogue.
- Voice text: 82/82 base lines and 114/114 mod lines carry `"zh"`; no line is left without Chinese text.
- Mod data: every event and glossary term has a `"zh"` object; `gran_guerra` rules and `sonido_de_epoca`
  challenges too.
- Manual check: 7/7 `*_zh.html` files have `lang="zh-CN"`, every extracted block contains Chinese, `strong`, `kbd`,
  `a`, `ul`, `li`, `code`, `p`, `h1`–`h3`, `table`, `tr` and `td` open/close counts match the source, all internal
  anchors (`#menus`, `#orientacion`, `#explorador`, `#mando`, `#mezcla`…) still resolve, and internal links point
  to the `_zh.html` siblings. The Spanish originals are unchanged.
- Release check with `FRENTE_DATA` pointed at the installed game: all ten mods appear with Chinese names, all 22
  campaigns return a Chinese title through `campanas.texto()`, and `tr()` returns Chinese for mod weapons, maps
  and zones.
- Frozen 1.4.7 check: the cx_Freeze launcher loads the patched `.py` modules from `lib/juego/` ahead of the
  shipped `.pyc`; a launch test produced no traceback and the generated maps returned Chinese town/volcano names.
- All edited JSON files parse; the source diffs only add `"zh"` values inside existing objects or add catalogue
  keys; the code diff only routes existing raw strings through `tr()`.

## Contributing

Edit `data/idiomas/zh/textos.json` in UTF-8, keep the Spanish key untouched, then run:

```
python herramientas/i18n.py comprobar --idioma zh
```

Glossary and data texts accept a `"zh"` object next to `"es"` and `"en"`. Mod catalogues follow the same shape in
`data/mods/<mod>/idiomas/zh/textos.json`; mod campaigns take a `"zh"` string next to `"es"` and `"en"` in every
translatable node.

## License

Same as the project: PolyForm Noncommercial 1.0.0; content under CC BY-NC-SA 4.0.
