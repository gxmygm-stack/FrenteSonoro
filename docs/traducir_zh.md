# 翻译《声临前线》

《声临前线》以西班牙语写成：西班牙语文本既是源文本，也是翻译键。每种语言有一个 JSON 目录，保存每条文本的译文。没有翻译的内容会显示英语（英语也没有时显示西班牙语），所以半成品翻译永远不会弄坏游戏。

## 代码中如何工作

- `tr("文本")` 把一条西班牙语文本翻译成游戏当前语言（`juego/nucleo/i18n.py`）。
- `es("文本")` 只是标记文本，让工具收集；之后在使用时用 `tr` 翻译。用于模块导入时创建的表，那时语言尚未加载（例如 `teclado.py` 的描述或 `tutoriales.py` 的步骤）。
- 花括号占位符，如 `{n}` 或 `{nombre}`，在翻译后用 `.format` 填充。译文必须全部保留，但可以改变顺序。
- 绝不翻译程序用于比较的内容：标识符、数据键（`asalto`、`conquista`）、文件名、命令行选项或网络协议消息。
- 默认数据（武器、兵种、载具和座位的名称与描述，国家、玩家档案、地图、默认任务、声音组和描述）也走目录。玩家自己写的名称（地图、任务、士兵）不翻译。

## 文件

- `data/idiomas/<代码>/textos.json`（编译版游戏中为 `textos.fsd`）：目录。含 `_info`、`textos`（键：西班牙语文本；值：译文，缺失时为空），以及可选的 `_obsoletos`（已不存在文本的旧译文，留作恢复）。
- `data/idiomas/<代码>/idioma.json`（`idioma.fsd`）：语言代码和“选项 → 常规 → 语言”中显示的名称。

从源码工作时使用 `.json`。编译版游戏中它们被保护为 `.fsd`：要在编译版上翻译，可用内容编辑器（菜单“新建 → 语言”，创建新语言目录；F4 跳到下一条未翻译文本），或在语言文件夹中手动放一个可读的 `textos.json`，游戏也会读取。

## 步骤

1. 提取文本。若文件夹不存在则创建，保留已翻译内容，新增项留空，把已不存在的文本移出：

   ```
   .venv\Scripts\python.exe herramientas\i18n.py extraer --idioma fr --nombre Français
   ```

   它会说明有多少文本、多少缺失、多少被移作过时。

2. 用保存为 UTF-8 的文本编辑器翻译 `data\idiomas\fr\textos.json` 中的空值。建议：
   - 原样保留 `{...}` 占位符。
   - 遵守结尾标点：许多消息会与其他消息拼接。
   - 文本由读屏软件朗读：句子短，不用奇怪缩写或符号。
   - 按键按游戏中的叫法命名；如果把“Mayúsculas”改成“Shift”，整个目录都要一致。

3. 检查译文：

   ```
   .venv\Scripts\python.exe herramientas\i18n.py comprobar --idioma fr
   ```

   它会说明缺失多少文本，并对每个缺少或多余占位符的译文报警。占位符有错时返回错误码。

4. 在游戏中测试：“选项 → 常规 → 语言”，选择你的语言，然后重启游戏。

5. 每次代码变化后重复第1步：新文本以空值出现，已翻译内容保留。

## 工具收集什么

- `juego/` 和 `editor/` 代码中：`tr(...)`、`trf(...)`、`es(...)` 和 `_(...)` 的文本参数，以及各模块固定表的文本（`AVISOS`、`RADIO`、`ORDENES`、`DIRECCIONES`、`ELEVACIONES`、`BIOMAS`、`PUNTOS`、`NOMBRE_OBSTACULO`、`NOMBRES_BANDERAS`、`NOMBRES_PUEBLOS`、`TIPOS_EDIFICIO`、`ADJETIVOS`、`NOMBRES`、`CLASES_OBJETIVO`、`NOMBRE_EQUIPO`、`CONTEXTOS`、`PLANTILLAS`、`SI_NO`、`PAISAJES`，以及从 1.4.8 起的 `GRUPOS` 和 `ERAS`，即战争的时代）。看起来像内部键的字符串（只有小写字母、数字和下划线）不收集。
- 数据中：`data/datos/armas.json`、`clases.json` 和 `vehiculos.json`（名称、描述和座位），`naciones.json`（名称、军队、民族称谓和描述），`perfiles.json`（档案和附加组件的名称与描述），`data/mapas/*.json`（名称、描述和队伍，从 1.4.7 起还有旗帜、村庄、秘密和区域的名称），`data/misiones/*.json`（名称、简报和目标），`data/operaciones/*.json`，`data/campanas` 中的人物、旗帜和目标，`comandante.json`、`progresion.json`、`guerra.json` 和 `glosario.json`，每个模组的卡片（`data/mods/*/mod.json`：名称、描述、作者和许可证，即使模组已停用；从 1.4.8 起，之前在英语中也显示为西班牙语），每个声音包的卡片（`pack.json`）以及 `data/sonidos/catalogo.json`（描述和组）。

如果新增带可见文本的表，把表名加入 `herramientas/i18n.py` 的 `TABLAS`，或用 `es(...)` 标记每条文本。

## 不在目录中的内容

- **战役**：文本（名称、章节、叙述、简报、人物）按语言放在各战役内部（`{"es": ..., "en": ...}`），写在剧本 `herramientas/historia/campanas.json`。要加另一种语言，在剧本中加文本并重新运行 `herramientas/crear_campanas.py`。录制旁白放在 `data/voces/<语言>/narrador/`。

- **录制语音**：文本在 `data/voces/frases.json`，每种语言一个字段（`es`、`en`……）。录音放在 `data/voces/<代码>/`；某语言没有录音时使用西班牙语，缺某句时由读屏软件用游戏语言朗读。见 [packs_zh.md](packs_zh.md)。
- **用户文档**：菜单“手册与帮助”会打开 `data/docs/<名称>_<代码>.html`（如果存在，例如 `manual_fr.html`），否则打开西班牙语版。要翻译文档，复制成该名称，把 `lang="es"` 改成语言代码并翻译。
- **编辑器**：其文本与游戏一起收集，但 wxPython 菜单可能有自己的字符串；翻译后要检查编辑器。

## 当前状态

- 西班牙语：源语言，完整。
- 英语（`en`）：界面完整翻译（目录、数据、`frases.json` 中的语音句子）。`herramientas/recorrer_pantallas.py --idioma en` 可无错误遍历所有英文界面。用户文档已全部翻译。每次代码新增文本，都要重新提取、翻译新内容并检查。
- 简体中文（`zh`）：目录、十三个基础战役、七份手册、数据表和十个内置模组均已翻译；详见项目根目录 `docs/HELP_zh.md`。
