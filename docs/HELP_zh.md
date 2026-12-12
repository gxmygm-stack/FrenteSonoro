# Simplified Chinese language pack (`zh`) — help and release notes

Drop-in Simplified Chinese localisation for **Frente Sonoro 1.4.7**. Everything is data-only: the pack ships a
readable `textos.json` catalogue, which the released game loads exactly like the protected `.fsd` files.

## What this pack covers

- **`data/idiomas/zh/textos.json` — 4,803 entries, 100 % of the Spanish source catalogue.** Menus, options,
  screen-reader prompts, tutorial steps, key and gamepad descriptions, weapon/vehicle/aircraft/ship names and
  descriptions, maps and place names, sound catalogue, network and server messages, statistics, ranks, medals,
  campaign-selection strings and accessibility options.
- **`data/idiomas/zh/idioma.json`** — language code and display name (`简体中文`).
- **`data/datos/*.json`** — Chinese added next to `es`/`en` for: the 50-term military glossary
  (term, definition, example), learning hints and aid-retirement notices, rule presets, shooting-range and
  listening challenges, medal names, community events, and persistent-war fronts and sides.
- **Small i18n fix:** war-front region names now go through `tr()`, so they follow the catalogue instead of
  always showing the Spanish name.
- **All 13 built-in campaign narratives** (`data/campanas/*.json`, 740 long texts, about 275,000 characters):
  titles, descriptions, character sheets, prologues, epilogues, per-mission briefings, chapter headings and the
  opening/closing narration of every mission. These are read aloud by the screen reader, so they are written as
  spoken prose: short clauses, full stops instead of piled-up commas, and no stage directions.

Campaign titles in Chinese:

| File | Spanish title | Chinese title |
| --- | --- | --- |
| `arena_y_sed` | Arenas de Kasbah | 沙与渴 |
| `islas_del_humo` | Archipiélago del Humo | 硝烟群岛 |
| `marea_de_acero` | Marea de Acero | 钢铁潮汐 |
| `vn_sur` | El olvidado | 被遗忘的人 |
| `vn_eeuu` | Cielos de cobre | 铜色天空 |
| `vn_norte` | El largo camino al sur | 南行长路 |
| `vn_vietcong` | Bajo la tierra | 地下 |
| `ww2_alemania` | El largo invierno | 漫长的冬天 |
| `ww2_eeuu` | De Normandía al Rin | 从诺曼底到莱茵河 |
| `ww2_japon` | Flores de ceniza | 灰烬之花 |
| `ww2_uk` | Ratas del desierto, tigres de la selva | 沙漠之鼠，丛林之虎 |
| `ww2_urss` | La Gran Guerra Patria | 伟大卫国战争 |
| `ww2_usmc` | Mar de fuego | 火海 |

## What is not translated yet
- **HTML manuals** (`data/docs/*.html`, 7 files). They stay in Spanish for now.
- **Recorded voice lines** are Spanish audio; their transcript strings stay Spanish so text and audio match.
- **Rank names** keep the national originals (`Private`, `Schütze`, `Serzhant`…), the same as the English pack.
- **Bundled mods** (`data/mods/*`) bring their own Spanish texts; they are independent content packs and are not
  translated here.

## Installation

1. Copy the `zh` folder into `<game>\data\idiomas\zh`, so that
   `<game>\data\idiomas\zh\textos.json` and `idioma.json` exist.
2. Start the game and choose **Options → General → Language → 简体中文**. The choice is stored in the player
   profile (`general.idioma`).
3. On Chinese Windows the language is detected automatically when the option is left on `auto`.

No `.fsd` conversion is needed: `cifrado.ruta()` falls back to the readable `.json` when no protected file is
present, and the language is discovered simply because the folder contains `textos.json`.

## Translation policy

- The **Spanish source is authoritative**; the English catalogue was used as a cross-check, not as a base.
- **Screen-reader first:** short sentences, full-width Chinese punctuation, no cryptic abbreviations, numbers and
  units written the way they are read aloud.
- **Placeholders are preserved verbatim:** `{name}`, `{x@y}`, `%s`, `%(name)s`, command-line flags
  (`--cooperativo`, `--listar`, `--guerra`), URLs, file names (`data/logs/actualizacion.log`, `alsoft.ini`) and
  data keys are never translated.
- **Key names follow Chinese Windows conventions:** `Shift`, `Ctrl`, `Alt`, 回车 (Enter), `Esc`, `Tab`,
  `Page Up`/`Page Down`, `Home`/`End`, 退格 (Backspace).
- **Terminology** is uniform across the catalogue, for example: `clase` 兵种, `perfil` 配置方案,
  `complemento` 附加组件, `mando` 手柄, `escuadra` 小队, `pelotón` 排, `compañía` 连, `batallón` 营,
  `regimiento` 团, `división` 师, `bandera` 旗帜, `ticket` 票, `carro` 坦克, `blindado` 装甲车,
  `caza` 战斗机, `bombardero` 轰炸机, `avión de ataque` 攻击机, `destructor` 驱逐舰,
  `acorazado` 战列舰, `portaaviones` 航空母舰, `lancha de desembarco` 登陆艇, `mortero` 迫击炮,
  `obús` 榴弹炮, `nido de ametralladora` 机枪巢, `mina direccional` 定向地雷.
- **46 source pairs differ only in capitalisation** (`El Mercado`/`El mercado`, `A`/`a`, `Control`/`control`).
  They are distinct keys and were translated separately according to context; they must not be merged.

## Source-text issues found (corrected in Chinese, worth fixing upstream)

1. Several entries end with a stray English sentence glued to the Spanish text, e.g. *“Choose your language:
   press Enter here.”*, *“To change the language, go down to the second option and press Enter.”* and
   *“Choose the game language with the arrow keys and press Enter.”* The Chinese covers the Spanish part only.
2. Three entries are truncated (`… con pulsar la palanca`, `… pulsando la palanca`); the Chinese completes the
   meaning as “by pressing the stick”.
3. `cada hora y media` (every hour and a half) and `cada media hora` (every half hour) are kept distinct.
4. Campaign narrative: `Nuts` (McAuliffe's reply) is kept as the historical word with a one-word gloss;
   the Assam Regiment appears only as “Assam” and is rendered 阿萨姆团; `Dong Ap Bia` is kept as the local
   name beside 伏兽山.

## Verification performed

- `herramientas/i18n.py comprobar --idioma zh` → `4803 textos, 0 sin traducir, 0 con huecos mal.`
- Extra QC: 4,803/4,803 keys present, no empty values, no duplicate ids, and the `{…}` plus `%s`/`%(…)s` token
  sets identical to the Spanish source for every entry.
- Campaign check: 13/13 files, 740/740 nodes carry a non-empty `"zh"`; every file still parses as JSON and the
  insertion only adds `"zh"` keys inside the existing objects.
- All edited JSON files parse; `data/datos` diffs only append `"zh"` values on the existing lines.

## Contributing

Edit `data/idiomas/zh/textos.json` in UTF-8, keep the Spanish key untouched, then run:

```
python herramientas/i18n.py comprobar --idioma zh
```

Glossary and data texts accept a `"zh"` object next to `"es"` and `"en"`.

## License

Same as the project: PolyForm Noncommercial 1.0.0; content under CC BY-NC-SA 4.0.
