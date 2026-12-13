# How to contribute to Sound Front

Thank you for wanting to help. Sound Front (Frente Sonoro) is an audio game for blind people: every change must be usable without looking at the screen. This guide explains how to set up the environment, how the code is written, and how to contribute code, translations, sound packs, maps and missions. The Spanish original is [CONTRIBUTING.md](CONTRIBUTING.md).

## About requests and the use of AI

Sound Front is free, open-source and collaborative, and contributions are truly appreciated, above all those that come with code. Asking and proposing is great, and until now I have handled everything that has come in. But every big proposal means studying the code, programming it, testing it, translating it into every language of the game and documenting it, and much of that work is done with AI, which has a cost. Until now I have covered that cost alone, and I also have other projects.

Proposals written with AI from the game's code keep arriving: someone takes the repository, studies it, produces proposals and says where and how to change each thing, but does not take part with code. If someone uses AI to study the code and draft a proposal, it's only fair that they use the same AI to make the change and send it as a pull request. Otherwise I have to spend my own, and I also need them for my other projects.

From now on:

- Requests that appear to be AI-generated and don't come with code will be closed without being handled, with regret.
- Pull requests are gladly reviewed: the smaller and better tested, the better. The code rules are in this guide.
- Bug reports from players, with their log, are still handled as always.
- Translations, sounds and freely licensed voices are contributions too, and they are welcome.
- If you can't contribute code, a donation to the project also helps: <https://www.paypal.com/paypalme/hjbcdonaciones>

Thank you for understanding, and for playing.

## Before you start

- To report a bug or suggest an idea, open an issue at <https://github.com/hxebolax/FrenteSonoro/issues> with the matching template (bug, improvement, sounds or voices, translation). For bugs, say what you did, what you expected and what happened, and attach the session log (`data\logs\sesion.log`).
- For big changes, open an issue first and discuss the idea, so no work is done that later doesn't fit.
- Everything you contribute is published under the project's license (PolyForm Noncommercial 1.0.0 for the code and CC BY-NC-SA 4.0 for the content: non-commercial use, crediting the project). Only contribute what you made yourself or what has a compatible license, and say where it comes from.

## Setting up the environment

1. Install 64-bit Python 3.15 from python.org (regular CPython, not the free-threaded build), with the `py` launcher.
2. Clone the repository.
3. Run `entorno.bat`: it creates `.venv` and installs `requirements-dev.txt`.
4. `jugar.bat` opens the game, `probar.bat` runs the tests and `servidor.bat` starts a dedicated server.

## Code style

- Indent with tabs, not spaces. The ruff configuration in `pyproject.toml` reflects this.
- Variable and function names, comments and documentation are in Spanish (Spain).
- Every module starts with a docstring explaining what it does and its rules.
- Texts the player sees or hears go through `tr("...")` (or are marked with `es("...")` in fixed tables) so they can be translated. Never translate what the program compares: identifiers, data keys, file names or protocol messages.
- The simulation (`juego/simulacion`) knows nothing about sound, keyboard or window: it emits events. Sound and speech are decided in `juego/interfaz`.
- No pickle and no `eval` on data that comes from outside.
- Errors must not close the game: they are logged with `registro.log(...)` and the player is told.
- No message repeats every frame, and no aid reveals information the player shouldn't have (hidden enemies, for example).

## Accessibility: what is checked in every change

- Every new action has a key, appears in the registry in `juego/interfaz/teclado.py` with its description and context, and doesn't clash with another in the same context (the `test_teclas_sin_choques` test checks this).
- Every new screen or menu says its title, the option and its position, has help with F1 and closes with Escape.
- Everything that happens in a match can be heard: with a 3D sound from where it happens, with speech, or both. If you add a sound, add it to the catalogue (`data/sonidos/catalogo.json`) with its description and group, so it appears in "Learn the sounds".
- The orientation cues (marked "sintetico" in the catalogue) are not changed without a very good reason: players have learned them.
- Data is always read and written with `juego/nucleo/cifrado.py` (`ruta`, `buscar`, `leer_json`, `escribir_json`, `borrar`), never by opening the `.json` by hand: that way it works the same with `.json` and `.fsd`.
- New menus that have their own exit (like the pause menu) declare `con_volver = False`; the rest get "Back" automatically.
- Update the manual (`data/docs/manual.html` and its translations). If keys or default controller buttons change, regenerate the list with `.venv\Scripts\python.exe herramientas\generar_teclas.py` (don't edit it by hand), and when done run `herramientas\verificar_docs.py`, which checks links, anchors and that every key mentioned exists.
- If you add a match action, think about the controller too: it can be assigned to a button in `POR_DEFECTO` in `juego/interfaz/mando.py`.
- Every new menu ends with the "Back" option; only yes/no questions and the main menu remove it (`con_volver=False`).

## Tests

- Run `probar.bat` before proposing a change. All tests must pass.
- Tests are in `pruebas/`, run without a window or sound ("dummy" SDL drivers), and those that write files use a temporary `data` folder (the `data_temporal` fixture).
- If you fix a bug, add a test that would have caught it. If you add a game rule (damage, capture, ammunition, seats...), add its test in `pruebas/test_simulacion.py`.
- Automatic tests don't replace playing: if your change affects sound, speech or controls, try it with headphones and a screen reader, and say so in the proposal.
- GitHub Actions runs the tests on every push (`.github/workflows/pruebas.yml`).
- For big changes, also run the check tools: `recorrer_pantallas.py` (also with `--idioma en`), `resolver_tutoriales.py`, `probar_generadores.py`, `probar_red.py` and `jugar_automatico.py --todo`. They are described in the README.

## Proposing code

1. Create a branch from `main`.
2. Make small changes focused on one thing.
3. Run `probar.bat` and, if you like, `ruff check`.
4. Open a pull request explaining what changes, why and how you tested it.

## Translations

The game is written in Spanish and translated with JSON catalogues (`.json` in the source, protected `.fsd` in the compiled game). The full procedure is in [docs/traducir_en.md](docs/traducir_en.md). In short:

1. `.venv\Scripts\python.exe herramientas\i18n.py extraer --idioma xx --nombre "Language name"`
2. Translate the empty values in `data\idiomas\xx\textos.json`, keeping placeholders in braces such as `{n}`.
3. `.venv\Scripts\python.exe herramientas\i18n.py comprobar --idioma xx`
4. If you like, also translate the documents in `data\docs` as `manual_xx.html`, `teclas_xx.html` and so on: the game opens the version in the active language if it exists; otherwise the English one (`_en`), and finally the Spanish one.

Anything missing in a language is shown in English, not in Spanish; Spanish is the source language and is always complete.

### Languages always up to date

Every change that is pushed must leave all the game's languages up to date (today Spanish, English and Simplified Chinese):

- `herramientas\i18n.py extraer` and `comprobar` for each language, with 0 untranslated texts.
- Campaigns, data with texts per language (`{"es": ..., "en": ..., "zh": ...}`) and voice lines, in every language.
- The manuals in `data\docs` (`manual.html`, `manual_en.html`, `manual_zh.html`...), what's new, the `CHANGELOG` of each language, the READMEs and the LEEME files of each folder.

## Sound packs

A pack is a folder with a `pack.json` (or `pack.fsd`) and files named after the key of the sound they replace. Read [data/docs/packs_en.html](data/docs/packs_en.html) and [docs/packs_en.md](docs/packs_en.md). Packs are shared separately from the game; the repository only has the example pack and the real recordings pack. Always state the license and author of the sounds.

## Maps and missions

- Create the map with the game's generator or the editor, and the mission with the mission generator.
- To propose them as built-in content, copy the map file to `data/mapas` or the mission to `data/misiones` (as readable `.json`: `.fsd` files never go in the repository; the build creates them), add its name and description, and check that the `test_mapas_de_serie_completos` and `test_campana_de_serie_valida` tests pass.
- The file format, including campaigns, is in [docs/mapas_y_misiones.md](docs/mapas_y_misiones.md).
- Campaigns are written in the script `herramientas/historia/campanas*.json` (texts in Spanish and English) and generated with `herramientas/crear_campanas.py`; don't edit `data/campanas` by hand. The tool keeps the translations of other languages already in `data/campanas` (such as Chinese) as long as the Spanish text hasn't changed.
- Maps are generated from the map file with a seed: changing the generator changes every map. If you touch `juego/mundo/generador.py` in a way that changes the result, raise `VERSION_GENERADOR` and say so in the proposal.

## Music and voices

- The built-in music is procedural; if you want to contribute your own music, state its license. The `data/musica` folders are explained in `data/musica/LEEME_en.txt`.
- Voices are generated with `herramientas/generar_voces.py`. New recordings must follow the names in `data/voces/frases.json` and have a compatible license. Voices of an army in its own language, whatever the game's language, go in `data/voces/nacionales/<nation>_<n>/`.

## Security

- Never upload the private signing key (`herramientas/claves`). It is excluded by `.gitignore`.
- If you find a security problem (for example, in the updater or the network protocol), tell the author on Mastodon (<https://comunidad.nvda.es/@HXeBoLaX>) before publishing it.
