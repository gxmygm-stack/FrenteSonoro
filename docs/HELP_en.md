# Simplified Chinese language pack (`zh`): help and release notes

Simplified Chinese localization for **Sound Front (Frente Sonoro, Chinese title 《声临前线》) 1.4.11**. Interface, campaigns, mods, maps, voice-line texts and documentation are authored as readable `textos.json` catalogues and JSON data with `"zh"` fields; the files shipped with the game are protected `.fsd` resources read through the `zh` language folder.

## What is new in 1.4.11

- Two new US Vietnam campaigns, "Northern Marines" and "The Last Years", plus new Vietnam historical battles, operations and the US Marines faction.
- Five new Polish campaigns and three new campaign missions; the 1940 Polish Army in France; Narvik, Montbard, Lagarde and the Pomeranian Wall.
- Submarines, depth charges, sonar, prisoners of war, mortar observers, audible equipment of the fallen, realistic repair and enemy forces prioritising commanders.
- BMW R75 sidecar motorcycle, MG 42 and M45 quad mount, improved automatic landing.
- Key help and all key labels now follow Chinese Windows conventions: arrows are 左箭头 / 右箭头 / 上箭头 / 下箭头, `-` is 连字符, alongside `Shift`, `Ctrl`, `Alt`, `Tab`, `Esc`, 回车, 空格, 退格, `Delete`, `Insert`, `Home`, `End`, `Page Up`, `Page Down`, 逗号, 句号, 小键盘 0–9 / 加号 / 减号 / 乘号 / 斜杠 / 小数点 / 回车, and 反引号.

## Coverage

| Area | Chinese status |
| --- | --- |
| Base interface catalogue (`data/idiomas/zh/textos.json`) | 6,290 entries, all in Chinese |
| Interface catalogues of the ten built-in mods | 2,326 entries, covering every key of each mod's English catalogue |
| Base campaigns (`data/campanas/*.json`) | 21/21, 1,070 nodes |
| Mod campaigns | 10/10, 439 nodes (31 campaigns and 1,509 nodes in total) |
| HTML manuals (`data/docs/*_zh.html`) | 7/7, every content block translated; the Spanish originals stay as the fallback |
| Base map, mission and operation metadata | 95 maps, 9 missions, 30 operations: names, descriptions, sides, flags, towns, zones, secrets |
| Mod map, mission and operation metadata | 50 maps, 27 missions, 12 operations: the same fields, all covered by the mod catalogues |
| Voice line texts (`data/voces/frases.json` and each mod's) | 92 base + 114 mod lines, all in Chinese |
| Built-in mods | 10/10: interface, campaigns, events, glossary, rules/challenges, complete `LEEME_zh.txt` |
| Developer guides | `docs/mods_zh.md`, `docs/packs_zh.md`, `docs/traducir_zh.md` |
| Player and developer documents | `README_zh.md`, `LEEME_zh.txt`, `CHANGELOG_zh.md`, folder readmes, `docs/HELP_zh.md` |

In total: **8,616 interface and data catalogue entries** (6,290 base + 2,326 mods), **206 voice line texts**, **31 campaigns / 1,509 nodes**, **7 manuals**, **145 maps**, **36 standalone missions** and **42 operations**.

The ten mods and their entry counts:

| Folder | Chinese name | Interface entries | Campaign |
| --- | --- | ---: | --- |
| `sonido_de_epoca` | 时代之声 (Period Sound) | 34 | — |
| `ultima_trinchera` | 最后一道战壕：波次生存 (The Last Trench: wave survival) | 106 | `cinco_noches` (5 missions) |
| `guerra_de_corea` | 朝鲜战争（1950—1953）(Korean War) | 221 | `corea_calma_matutina` (7 missions) |
| `guerra_de_invierno` | 冬季战争（芬兰，1939—1940）(Winter War) | 224 | `invierno_finlandia` (7 missions) |
| `filipinas` | 应许之岛（菲律宾，1941—1945）(The Islands of the Promise) | 236 | `islas_de_la_promesa` (7 missions) |
| `archipielago_de_ceniza` | 灰烬群岛（1943—1947）(The Archipelago of Ash) | 240 | `ac_la_ultima_campana` (7 missions) |
| `comandos` | 特种作战（1940—1945）(Special Operations) | 244 | `comandos_operaciones` (7 missions) |
| `gran_guerra` | 大战（1914—1918）(The Great War) | 348 | `gran_guerra_cartas` (6 missions) |
| `paracaidistas` | 翅膀与丝绸：空降作战（1941—1945）(Wings and Silk) | 290 | `alas_y_seda` (7 missions) |
| `resistencia` | 抵抗与游击（1941—1945）(Resistance and Partisans) | 383 | `resistencia_voces`, `res_63_dias` (7 missions each) |

Each mod also has translated event names, glossary, standalone mission names, briefings and objectives, all map flag, town, secret, volcano and zone names, commander abilities, weather, operations, voice line texts, and a Chinese `LEEME_zh.txt`. `gran_guerra` also has a network rule set, and `sonido_de_epoca` also has listening challenges and the Chinese readme of the `archivo_1940` sound pack.

## What is not translated

- **Recorded voices** are still Spanish and English audio. The matching line texts are provided in Chinese under `"zh"`, so the screen reader and any subtitle screen show Chinese; the audio itself was not re-recorded.
- **Legal and credit files** (`LICENSE`, `LICENCIAS.md`, `LICENSES_en.md`, `data/**/CREDITOS.md`) keep their original text; they are licences and acknowledgements, not interface.
- **Internal engineering notes** (`docs/arquitectura.md`, `decisiones.md`, `continuidad.md`, `investigacion_mejoras.md`, `red*.md`, `requisitos.md`, `mapas_y_misiones.md`, `CHANGELOG.md`, `CONTRIBUTING.md`) stay in Spanish. The documents for players and for localization work are translated.
- **Historical proper names** (people, units, places, weapon models) keep their original names or use the common Chinese rendering; a short Chinese explanation is added the first time they appear, when readers may need it. Military ranks are all translated; originals such as `Private`, `Schütze` or `Serzhant` are no longer kept.

## Installation

1. Unpack the archive over the game's root folder, next to `FrenteSonoro.exe`. The pack contains only Chinese resources and documentation; it does not include player options, saves, maps or replays.
2. Start the game and choose **Options → General → Language → 简体中文 (Simplified Chinese)**. On a Chinese Windows, it is detected automatically while the language option stays on `auto`.
3. If an older language pack is installed, simply overwrite it with this one.

## Translation principles

- **The Spanish original is the reference**; the English catalogue is only used for cross-checking, not as the source.
- **Screen readers first:** short sentences, Chinese full-width punctuation, no obscure abbreviations; numbers and units are written as they are said aloud.
- **Placeholders are kept word for word:** `{name}`, `{x@y}`, `%s`, `%(name)s`, command line switches (`--cooperativo`, `--listado`, `--guerra`), URLs, file names (`data/logs/actualizacion.log`, `alsoft.ini`) and data keys are never translated.
- **Key names follow Chinese Windows conventions:** `Shift`, `Ctrl`, `Alt`, 回车, `Esc`, `Tab`, `Page Up`/`Page Down`, `Home`/`End`, 退格, `Delete`, `Insert`, 左/右/上/下箭头, 逗号, 句号, 连字符, 空格, keypad keys, 反引号.
- **Consistent terminology:** `clase` 兵种 (class), `perfil` 配置方案 (profile), `complemento` 附加组件 (add-on), `mando` 手柄 (controller), `escuadra` 小队 (squad), `pelotón` 排 (platoon), `compañía` 连 (company), `batallón` 营 (battalion), `regimiento` 团 (regiment), `división` 师 (division), `bandera` 旗帜 (flag), `ticket` 兵力值 (ticket), `carro` 坦克 (tank), `blindado` 装甲车 (armoured vehicle), `caza` 战斗机 (fighter), `bombardero` 轰炸机 (bomber), `avión de ataque` 攻击机 (attack aircraft), `destructor` 驱逐舰 (destroyer), `acorazado` 战列舰 (battleship), `portaaviones` 航空母舰 (aircraft carrier), `lancha de desembarco` 登陆艇 (landing craft), `mortero` 迫击炮 (mortar), `obús` 榴弹炮 (howitzer), `nido de ametralladora` 机枪巢 (machine gun nest), `mina direccional` 定向地雷 (directional mine), `tubo lanzatorpedos` 鱼雷发射管 (torpedo tube), `carga de profundidad` 深水炸弹 (depth charge), `submarino` 潜艇 (submarine).
- Base source entries that differ only in capitalization (`El Mercado`/`El mercado`, `Control`/`control`) are different keys, are translated separately according to context, and are not merged.
- Mod texts follow the tone of the base campaigns; real people and units keep their historical names, with a Chinese explanation when readers need it.
- When a typo, a copy-and-paste mismatch, or a wrong or missing side or unit name is found in the source, the Chinese text follows the correct counterpart and the issue is logged below; source errors are not copied.

## Fixes and consistency work

1. Several base entries had an English sentence stuck after the Spanish; the Chinese covers only the Spanish part. Three truncated entries were completed as "press the stick" (按下摇杆).
2. The source `manual.html` still has a 1.4.8 title and download link while its body already describes 1.4.11; `manual_zh.html` keeps the same title as the source instead of changing the version on its own, pending an upstream update.
3. Campaign narration: `Nuts` keeps the historical original word with a Chinese rendering; the Assam Regiment, written only as "Assam" in the source, is rendered as "阿萨姆团"; `Dong Ap Bia` keeps the local name, with "伏兽山" added.
4. In `data/mods/filipinas/campanas/islas_de_la_promesa.json`, mission 5 names the rescue objective `el piloto derribado` (the downed pilot), but the person rescued is the prisoner of war Harlan; the Chinese uses "战俘", and the source objective name should be corrected.
5. In `data/mods/resistencia`, the narration mixed in the label "Filas Grises"; the Chinese consistently uses "灰色军团". In the Warsaw sewer passage, `túnel` and `boca de la alcantarilla` are rendered as 下水道 and 下水道口, and Magda's `disparar contra la puerta` as 开枪 (shooting), not 开炮 (firing a cannon).
6. Town, flag, zone and objective-zone names, rank tables, the mods menu, campaign characters and music metadata that used to be shown without `tr()` are now in the catalogues and displayed through `tr()`.
7. Mod maps' missing flag, town, zone and team names were added; `res_partisanos` in `data/mods/resistencia/datos/naciones.json` was changed to `partisanos`; `USAFFE` in `data/mods/filipinas/datos/glosario.json` now has the full Chinese term "美国远东陆军".
8. New 1.4.11 entries: `Montaje cuádruple M45` and its descriptions are unified as "M45 四联装枪架"; `sidecar` is "挎斗摩托车 / 挎斗机枪手"; `torreta eléctrica` is the powered gun mount (电动枪架), not a tank turret; `escuadra` is "小队", never "班"; `tubo` in the submarine context is "鱼雷发射管"; a destroyer's `popa` is "舰尾", while a submarine uses "艇首 / 艇尾".
9. Submarines and ships use common Chinese names: `Gato` class "小鲨鱼级", `HMS Upholder` "支持者"号, `ORP Orzeł` "鹰"号, `ORP Sokół` "隼"号, `ORP Grom` "雷霆"号.
10. Polish campaigns: `10.º Regimiento de Cazadores Montados` / `10.º de Cazadores a Caballo` is uniformly "第10骑马步枪团"; `La colina Działek` is "贾韦克山"; `Maczuga` is transliterated "马楚加" with the meaning 狼牙棒 (mace) explained.
11. Nicknames are transliterated with an explanation: Irena "克罗普卡" (小圆点); other foreign names and nicknames are not translated by meaning.
12. Chinese documentation unified: `Lagarde` is "拉加尔德" (not "拉加德"); `private missions` is "列兵任务" (not "普通士兵任务"); the BMW R75 is "挎斗摩托车"; the `-` key is "连字符"; the M45 is "四联装枪架".
13. Key help: `juego/interfaz/teclado.py` no longer passes raw `pygame.key.name()` strings through `tr()`, so `a` can no longer become "在" or `p` another word; unlisted single-character keys are shown as uppercase letters; when the main key is itself `Ctrl`, `Shift` or `Alt`, the modifier prefix is not repeated; keypad keys, backquote and left/right Alt have display names and matching English and Chinese catalogue entries.

## Checks performed

- `python herramientas/i18n.py comprobar --idioma zh` → 6,290 base entries, 0 untranslated, no placeholder errors.
- Base catalogue: no empty values; every `{…}`, `%s` and `%(…)s` marker set matches the Spanish source.
- Base campaigns: 21/21 files and 1,070/1,070 nodes have a non-empty `"zh"`.
- Mod catalogues: 2,326 entries; every English key is covered; extra keys are proper names that only exist as Spanish strings.
- Mod campaigns: 10/10 files and 439/439 nodes have a non-empty `"zh"`; every file still parses as JSON.
- Map, mission and operation audit: 145 maps, 36 standalone missions and 42 operations; every name, description, team, flag, town, zone, secret and operation phase/narration resolves to Chinese.
- Voice texts: 92/92 base lines and 114/114 mod lines have `"zh"`.
- Manual check: all 7 `*_zh.html` files have `lang="zh-CN"` and every extracted block contains Chinese; every internal anchor and `_zh.html` link still resolves; the Spanish originals are unchanged.
- Source tests: `pruebas/test_1411_nombres_teclas.py`, the language/date/1.4.11 tests and `herramientas/validate_json.py` all pass.
- Release check: all ten mods appear with their Chinese names, all 31 campaigns return a Chinese title, and `tr()` returns Chinese for mod weapons, maps and zones; every modified JSON parses.

## Contributing to the translation

Edit `data/idiomas/zh/textos.json` in UTF-8, keep the Spanish keys unchanged, and then run:

```
python herramientas/i18n.py comprobar --idioma zh
```

The glossary and the data texts accept a `"zh"` object next to `"es"` and `"en"`. Mod catalogues keep the same structure in `data/mods/<mod>/idiomas/zh/textos.json`; mod campaigns accept a `"zh"` string next to each translatable node.

## Licence

The same as the project: PolyForm Noncommercial 1.0.0; content under CC BY-NC-SA 4.0.