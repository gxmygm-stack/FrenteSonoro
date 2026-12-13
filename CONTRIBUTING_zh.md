# 如何为声临前线做贡献

感谢你愿意帮忙。声临前线（Frente Sonoro）是一款为盲人玩家设计的音频游戏：任何改动都必须在不看屏幕的情况下也能使用。本指南说明如何准备开发环境、代码的写法，以及如何贡献代码、翻译、音效包、地图和任务。西班牙语原文见 [CONTRIBUTING.md](CONTRIBUTING.md)，英文版见 [CONTRIBUTING_en.md](CONTRIBUTING_en.md)。

## 关于请求和使用人工智能

声临前线是免费、开源、协作的项目，我们真心感谢每一份贡献，尤其是附带代码的贡献。提出请求和建议当然很好，到目前为止我处理了收到的所有请求。但每个大的提议都意味着研究代码、编写、测试、翻译成游戏的所有语言并写好文档，其中很多工作要借助人工智能完成，而人工智能是有成本的。到现在为止，这些成本都由我一个人承担，而我还有其他项目。

不断有人用人工智能根据游戏代码写出提议：有人拿到仓库，研究它，提出建议，说明在哪里、怎样修改每一处，却不参与写代码。如果有人用人工智能研究代码并写出提议，那么公平的做法是用同一个人工智能完成修改，并以拉取请求（PR）的形式提交。否则就得由我投入自己的资源，而这些资源我的其他项目也需要。

从现在起：

- 看得出由人工智能生成、又没有附带代码的请求，将会很遗憾地直接关闭，不予处理。
- 我们很乐意审阅拉取请求：越小、测试越充分越好。代码规范见本指南。
- 玩家提交的错误报告（附上日志）仍然照常处理。
- 翻译、音效和采用自由许可的配音也是贡献，我们同样感谢。
- 如果你无法贡献代码，向项目捐款也是一种帮助：<https://www.paypal.com/paypalme/hjbcdonaciones>

感谢你的理解，也感谢你来玩。

## 开始之前

- 报告错误或提出想法，请在 <https://github.com/hxebolax/FrenteSonoro/issues> 用对应的模板（错误、改进、音效或配音、翻译）新建议题。报告错误时，请说明你做了什么、期望发生什么、实际发生了什么，并附上本次会话的日志（`data\logs\sesion.log`）。
- 大的改动请先开议题讨论想法，以免做了之后不合适。
- 你贡献的一切都按项目的许可发布（代码为 PolyForm Noncommercial 1.0.0，内容为 CC BY-NC-SA 4.0：非商业使用，并注明项目）。只贡献你自己做的或许可兼容的东西，并说明来源。

## 准备开发环境

1. 从 python.org 安装 64 位 Python 3.15（普通的 CPython，不要无 GIL 版本），并带 `py` 启动器。
2. 克隆仓库。
3. 运行 `entorno.bat`：它会创建 `.venv` 并安装 `requirements-dev.txt`。
4. `jugar.bat` 启动游戏，`probar.bat` 运行测试，`servidor.bat` 启动专用服务器。

## 代码风格

- 用制表符缩进，不用空格。`pyproject.toml` 中的 ruff 配置体现了这一点。
- 变量名、函数名、注释和文档使用西班牙语（西班牙）。
- 每个模块开头都有文档字符串，说明它做什么以及它的规则。
- 玩家能看到或听到的文字都要经过 `tr("...")`（固定表格中用 `es("...")` 标记），以便翻译。程序用于比较的东西一律不翻译：标识符、数据键、文件名或协议消息。
- 模拟部分（`juego/simulacion`）对声音、键盘和窗口一无所知：它只发出事件。声音和语音在 `juego/interfaz` 中决定。
- 不要对外部数据使用 pickle 或 `eval`。
- 错误不能让游戏关闭：用 `registro.log(...)` 记录并告诉玩家。
- 任何消息都不能每帧重复，任何辅助功能都不能泄露玩家不该知道的信息（例如隐藏的敌人）。

## 无障碍：每次改动都要检查的内容

- 每个新动作都有按键，在 `juego/interfaz/teclado.py` 的登记表中有描述和场景，并且不与同一场景中的其他按键冲突（测试 `test_teclas_sin_choques` 会检查）。
- 每个新界面或菜单都会读出标题、选项及其位置，有 F1 帮助，并可用 Esc 关闭。
- 对局中发生的一切都能听到：用从发生位置传来的三维声音、语音，或两者兼有。新增音效时，请把它加入目录（`data/sonidos/catalogo.json`），写上描述和分组，这样它会出现在"学习声音"中。
- 方位提示音（目录中标记为"sintetico"的声音）没有充分理由不要修改：玩家已经学会了它们。
- 数据一律通过 `juego/nucleo/cifrado.py`（`ruta`、`buscar`、`leer_json`、`escribir_json`、`borrar`）读写，绝不手动打开 `.json`：这样 `.json` 和 `.fsd` 都能同样工作。
- 有自己退出方式的新菜单（如暂停菜单）声明 `con_volver = False`；其他菜单会自动加上"返回"。
- 更新手册（`data/docs/manual.html` 及其各语言版本）。如果默认按键或手柄按钮有变化，请用 `.venv\Scripts\python.exe herramientas\generar_teclas.py` 重新生成按键列表（不要手改），完成后运行 `herramientas\verificar_docs.py`，它会检查链接、锚点以及提到的每个按键是否存在。
- 新增对局动作时也要考虑手柄：可以在 `juego/interfaz/mando.py` 的 `POR_DEFECTO` 中分配按钮。
- 每个新菜单都以"返回"选项结尾；只有是非问题和主菜单不带它（`con_volver=False`）。

## 测试

- 提交改动前请运行 `probar.bat`。所有测试都必须通过。
- 测试在 `pruebas/` 中，无窗口无声音运行（SDL 的 "dummy" 驱动），写文件的测试使用临时的 `data` 文件夹（夹具 `data_temporal`）。
- 修复错误时，请添加一个本可以发现它的测试。新增游戏规则（伤害、占领、弹药、座位……）时，请在 `pruebas/test_simulacion.py` 中添加测试。
- 自动测试不能代替实际游玩：如果你的改动影响声音、语音或操作，请戴耳机、开读屏软件试一试，并在提议中说明。
- GitHub Actions 会在每次推送时运行测试（`.github/workflows/pruebas.yml`）。
- 大的改动还请运行检查工具：`recorrer_pantallas.py`（也加 `--idioma en`）、`resolver_tutoriales.py`、`probar_generadores.py`、`probar_red.py` 和 `jugar_automatico.py --todo`。README 中有说明。

## 提交代码

1. 从 `main` 创建分支。
2. 做小而专注于一件事的改动。
3. 运行 `probar.bat`，如果愿意，也运行 `ruff check`。
4. 提交拉取请求，说明改了什么、为什么改、怎么测试的。

## 翻译

游戏用西班牙语编写，通过 JSON 目录翻译（源码中是 `.json`，编译后的游戏中是受保护的 `.fsd`）。完整流程见 [docs/traducir_zh.md](docs/traducir_zh.md)。简而言之：

1. `.venv\Scripts\python.exe herramientas\i18n.py extraer --idioma xx --nombre "语言名称"`
2. 翻译 `data\idiomas\xx\textos.json` 中的空值，保留 `{n}` 这样的花括号占位符。
3. `.venv\Scripts\python.exe herramientas\i18n.py comprobar --idioma xx`
4. 如果愿意，也可以把 `data\docs` 中的文档翻译成 `manual_xx.html`、`teclas_xx.html` 等：游戏会打开当前语言的版本；没有的话打开英文版（`_en`），最后才是西班牙语版。

某种语言缺少的内容会用英语显示，而不是西班牙语；西班牙语是源语言，始终完整。

### 各语言始终保持最新

每次推送的改动都必须让游戏的所有语言保持最新（目前是西班牙语、英语和简体中文）：

- 对每种语言运行 `herramientas\i18n.py extraer` 和 `comprobar`，未翻译文本为 0。
- 战役、按语言存放文字的数据（`{"es": ..., "en": ..., "zh": ...}`）和语音台词，包含所有语言。
- `data\docs` 中的手册（`manual.html`、`manual_en.html`、`manual_zh.html`……）、更新内容、各语言的 `CHANGELOG`、各 README 以及各文件夹的 LEEME 文件。

## 音效包

音效包是一个文件夹，内含 `pack.json`（或 `pack.fsd`）以及以所替换声音的键命名的文件。请阅读 [data/docs/packs_zh.html](data/docs/packs_zh.html) 和 [docs/packs_zh.md](docs/packs_zh.md)。音效包与游戏分开分享；仓库中只有示例包和真实录音包。请务必注明声音的许可和作者。

## 地图和任务

- 用游戏的生成器或编辑器制作地图，用任务生成器制作任务。
- 想作为内置内容提交时，把地图文件复制到 `data/mapas`，或把任务复制到 `data/misiones`（使用可读的 `.json`：仓库中从不放 `.fsd`，它们由编译生成），加上名称和描述，并确认 `test_mapas_de_serie_completos` 和 `test_campana_de_serie_valida` 测试通过。
- 文件格式（包括战役）见 [docs/mapas_y_misiones.md](docs/mapas_y_misiones.md)。
- 战役写在剧本 `herramientas/historia/campanas*.json` 中（西班牙语和英语文字），用 `herramientas/crear_campanas.py` 生成；不要手改 `data/campanas`。只要西班牙语原文没变，这个工具会保留 `data/campanas` 中已有的其他语言翻译（例如中文）。
- 地图由地图文件加随机种子生成：修改生成器会改变所有地图。如果你修改 `juego/mundo/generador.py` 导致结果变化，请提高 `VERSION_GENERADOR` 并在提议中说明。

## 音乐和配音

- 内置音乐是程序生成的；如果你想贡献自己的音乐，请注明许可。`data/musica` 的各文件夹在 `data/musica/LEEME_zh.txt` 中有说明。
- 配音用 `herramientas/generar_voces.py` 生成。新的录音必须遵循 `data/voces/frases.json` 中的名称，并采用兼容的许可。某支军队用其本国语言的配音（无论游戏是什么语言）放在 `data/voces/nacionales/<国家>_<n>/` 中。

## 安全

- 绝不要上传私有签名密钥（`herramientas/claves`）。它已被 `.gitignore` 排除。
- 如果发现安全问题（例如在更新程序或网络协议中），请先通过 Mastodon（<https://comunidad.nvda.es/@HXeBoLaX>）告诉作者，再公开。
