# Translating Sound Front

Sound Front is written in Spanish: the Spanish text is both the source text and the translation key. Each language has a JSON catalogue with the translation of each text. Anything not translated appears in English (and, if it is not in English either, in Spanish), so a partial translation never breaks the game.

## How it works in the code

- `tr("texto")` translates a text written in Spanish into the game language (`juego/nucleo/i18n.py`).
- `es("texto")` only marks a text so the tool collects it; it is translated later, when used, with `tr`. It is used in tables created when the module is imported, when the language has not been loaded yet (for example, the descriptions in `teclado.py` or the steps in `tutoriales.py`).
- The placeholders in braces, such as `{n}` or `{nombre}`, are filled in with `.format` after translating. The translation must keep all of them, although it can change their order.
- Anything the program compares is never translated: identifiers, data keys (`asalto`, `conquista`), file names, command line options or network protocol messages.
- The built-in data (names and descriptions of weapons, classes, vehicles and seats, nations, player profiles, maps, built-in missions, sound groups and descriptions) also goes through the catalogue. Names the player writes (their maps, their missions, their soldier) are not translated.

## The files

- `data/idiomas/<código>/textos.json` (`textos.fsd` in the compiled game): the catalogue. It has an `_info`, the `textos` (key: the Spanish text; value: the translation, empty if missing) and, if there are any, the `_obsoletos` (translations of texts that no longer exist, kept in case they come back).
- `data/idiomas/<código>/idioma.json` (`idioma.fsd`): the code and the name of the language as shown in Options, General, Language.

From the source code you work with the `.json` files. In the compiled game they are protected as `.fsd`: to translate on top of the compiled game, use the content editor (New menu, Language, creates the catalogue for a new language; F4 jumps to the next untranslated text), or put a readable `textos.json` by hand in the language folder, which the game also reads.

## Step by step

1. Extract the texts. It creates the folder if it does not exist, keeps what is already translated, adds new texts empty and sets aside what no longer exists:

   ```
   .venv\Scripts\python.exe herramientas\i18n.py extraer --idioma fr --nombre Français
   ```

   It says how many texts there are, how many are missing and how many were set aside as obsolete.

2. Translate the empty values in `data\idiomas\fr\textos.json` with a text editor that saves in UTF-8. Tips:
   - Keep the `{...}` placeholders exactly.
   - Respect the final punctuation: many messages are joined with others.
   - The texts are read with a screen reader: short sentences, no unusual abbreviations or symbols.
   - Name keys the way the game says them; if you change "Mayúsculas" to "Shift", do it the same way across the whole catalogue.

3. Check the translation:

   ```
   .venv\Scripts\python.exe herramientas\i18n.py comprobar --idioma fr
   ```

   It says how many texts are missing and warns about each translation that is missing a placeholder or has an extra one. If there are bad placeholders, it returns an error code.

4. Test it in the game: Options, General, Language, choose yours and open the game again.

5. Repeat step 1 every time the code changes: new texts appear empty and what is already translated is kept.

## What the tool collects

- In the code of `juego/` and `editor/`: the text arguments of `tr(...)`, `trf(...)`, `es(...)` and `_(...)`, and the texts of each module's fixed tables (`AVISOS`, `RADIO`, `ORDENES`, `DIRECCIONES`, `ELEVACIONES`, `BIOMAS`, `PUNTOS`, `NOMBRE_OBSTACULO`, `NOMBRES_BANDERAS`, `NOMBRES_PUEBLOS`, `TIPOS_EDIFICIO`, `ADJETIVOS`, `NOMBRES`, `CLASES_OBJETIVO`, `NOMBRE_EQUIPO`, `CONTEXTOS`, `PLANTILLAS`, `SI_NO`, `PAISAJES` and, since 1.4.8, `GRUPOS` and `ERAS`, with the eras of the wars). Strings that look like internal keys (only lower case letters, numbers and underscores) are not collected.
- In the data: `data/datos/armas.json`, `clases.json` and `vehiculos.json` (name, description and seats), `naciones.json` (name, army, demonym and description), `perfiles.json` (name and description of profiles and add-ons), `data/mapas/*.json` (name, description and teams, and since 1.4.7 the names of flags, towns, secrets and zones), `data/misiones/*.json` (name, briefing and objectives), `data/operaciones/*.json`, the characters, flags and objectives of `data/campanas`, `comandante.json`, `progresion.json`, `guerra.json` and `glosario.json`, each mod's card (`data/mods/*/mod.json`: name, description, author and licence, even if the mod is disabled; since 1.4.8, before that they came out in Spanish in English too), each sound pack's card (`pack.json`) and `data/sonidos/catalogo.json` (description and group).

If you add a new table with visible texts, add its name to `TABLAS` in `herramientas/i18n.py`, or mark each text with `es(...)`.

## What is not in the catalogue

- **Campaigns**: their texts (names, chapters, narrations, briefings, characters) go by language inside each campaign (`{"es": ..., "en": ...}`), written in the script `herramientas/historia/campanas.json`. For another language, add its text to the script and run `herramientas/crear_campanas.py` again. Recorded narrations go in `data/voces/<idioma>/narrador/`.

- **Recorded voices**: their texts are in `data/voces/frases.json`, with one field per language (`es`, `en`...). The recordings go in `data/voces/<código>/`; if a language has none, the Spanish ones are used and, if a line is missing, the screen reader says it in the game language. See [packs_en.md](packs_en.md).
- **User documentation**: the Manual and help menu opens `data/docs/<nombre>_<código>.html` if it exists (for example `manual_fr.html`) and, if not, the Spanish version. To translate a document, copy it with that name, change `lang="es"` to the language code and translate it.
- **The editor**: its texts are collected with the game's, but the wxPython menus can have their own strings; check the editor after translating.

## Current status

- Spanish: source language, complete.
- English (`en`): interface fully translated (catalogue, data, voice lines in `frases.json`). `herramientas/recorrer_pantallas.py --idioma en` goes through every screen in English without errors. The user documentation is fully translated. Every time texts are added to the code, you have to extract again, translate what is new and check.
