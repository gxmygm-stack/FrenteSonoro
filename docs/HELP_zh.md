# 简体中文语言包（`zh`）——帮助与发布说明

为 **《声临前线》（Frente Sonoro）1.4.10** 提供的简体中文本地化。绝大部分内容是数据：语言包提供可读的 `textos.json` 目录，以及已翻译的战役与数据 JSON；游戏会像读取受保护的 `.fsd` 一样读取它们。另有小型 `.py` 模块，用于修正原代码中未经 `tr()` 直接显示的名称；1.4.10 的 cx_Freeze 启动器会优先导入这些 `.py`，而不是随包发布的 `.pyc`。

## 覆盖范围

| 范围 | 中文情况 |
| --- | --- |
| 基础界面目录（`data/idiomas/zh/textos.json`） | 6,075 条，全部有中文 |
| 十个内置模组的界面目录 | 2,326 条，覆盖各模组英文目录的全部键 |
| 基础战役（`data/campanas/*.json`） | 21/21，1,053 个节点；其中 `vn_marines`、`vn_ultimos` 是 1.4.11 预览，未随 1.4.10 游戏部署 |
| 模组战役 | 10/10，434 个节点（合计 31 个战役、1,487 个节点） |
| HTML 手册（`data/docs/*_zh.html`） | 7/7，全部内容块已译；西语原版保留作回退 |
| 基础地图、任务、作战元数据 | 90 张地图、9 个任务、29 场作战：名称、描述、阵营、旗帜、村镇、区域、秘密 |
| 模组地图、任务、作战元数据 | 50 张地图、27 个任务、12 场作战：同类字段全部由模组目录覆盖 |
| 语音台词文本（`data/voces/frases.json` 及各模组） | 基础 92 条 + 模组 114 条，共 206 条，全部有中文 |
| 内置模组 | 10/10：界面、战役、事件、术语表、规则/挑战、完整 `LEEME_zh.txt` |
| 开发者指南 | `docs/mods_zh.md`、`docs/packs_zh.md`、`docs/traducir_zh.md` |
| 玩家/开发者文档 | `README_zh.md`、`LEEME_zh.txt`、`CHANGELOG_zh.md`、目录说明、`docs/HELP_zh.md` |

合计：**8,401 条界面/数据目录条目**（基础 6,075 + 模组 2,326）、**206 条语音台词文本**、**31 个战役 / 1,487 个节点**（含 2 个 1.4.11 预览战役）、**7 份手册**、**140 张地图**、**36 个独立任务**、**41 场作战**。1.4.10 游戏内实际可玩的是 19 个基础战役和 10 个模组战役。

十个模组及条目数：

| 文件夹 | 中文名 | 界面条目 | 战役 |
| --- | --- | ---: | --- |
| `sonido_de_epoca` | 时代之声 | 34 | — |
| `ultima_trinchera` | 最后一道战壕：波次生存 | 106 | `cinco_noches`（5 关） |
| `guerra_de_corea` | 朝鲜战争（1950—1953） | 221 | `corea_calma_matutina`（7 关） |
| `guerra_de_invierno` | 冬季战争（芬兰，1939—1940） | 224 | `invierno_finlandia`（7 关） |
| `filipinas` | 应许之岛（菲律宾，1941—1945） | 236 | `islas_de_la_promesa`（7 关） |
| `archipielago_de_ceniza` | 灰烬群岛（1943—1947） | 240 | `ac_la_ultima_campana`（7 关） |
| `comandos` | 特种作战（1940—1945） | 244 | `comandos_operaciones`（7 关） |
| `gran_guerra` | 大战（1914—1918） | 348 | `gran_guerra_cartas`（6 关） |
| `paracaidistas` | 翅膀与丝绸：空降作战（1941—1945） | 290 | `alas_y_seda`（7 关） |
| `resistencia` | 抵抗与游击（1941—1945） | 383 | `resistencia_voces`、`res_63_dias`（各 7 关） |

每个模组还翻译了事件名、术语表、独立任务名称/简报/目标、全部地图旗帜/村镇/秘密/火山与区域名、指挥官技能、天气、作战、语音台词文本，以及中文 `LEEME_zh.txt`；`gran_guerra` 另有网络规则集，`sonido_de_epoca` 另有聆听挑战和 `archivo_1940` 音效包中文说明。

## 未翻译的内容

- **录音语音**仍是西班牙语/英语音频。对应台词文本已在 `"zh"` 中提供中文，屏幕阅读器和任何字幕界面会显示中文；音频本身没有重新录制。
- **法律与署名文件**（`LICENSE`、`LICENCIAS.md`、`LICENSES_en.md`、`data/**/CREDITOS.md`）保留原文；它们是许可证与致谢，不是界面。
- **内部工程笔记**（`docs/arquitectura.md`、`decisiones.md`、`continuidad.md`、`investigacion_mejoras.md`、`red*.md`、`requisitos.md`、`mapas_y_misiones.md`、`CHANGELOG.md`、`CONTRIBUTING.md`）保留西班牙语。面向玩家和本地化工作的文档已翻译。
- **历史专名**（人物、部队、地名、武器型号）按史实保留原名或采用通行译名；首次出现且读者可能需要时加中文说明。军衔名称现已全部翻译，不再保留 `Private`、`Schütze`、`Serzhant` 等原文。

## 安装

1. 将压缩包覆盖到游戏根目录，与 `FrenteSonoro.exe` 同级。保留 `lib\juego\*.py`：1.4.10 的 cx_Freeze 启动器会优先导入同名 `.py`，这些文件承载地图/村镇/火山/目标区域、模组菜单、战役人物、军衔与武器变体等显示修正。
2. 从包根目录运行 `quitar_fsd_para_chino.ps1`。它会把所有存在中文 `.json` 对应文件的 `.fsd` 移入 `data\_fsd_backup_zh\`，不删除任何文件。
3. 启动游戏，选择 **选项 → 常规 → 语言 → 简体中文**。在中文 Windows 上，语言选项保持 `auto` 时会自动识别。
4. 如需恢复原文件，运行 `quitar_fsd_para_chino.ps1 -Restaurar`。

不需要转换 `.fsd`：没有受保护文件时，`cifrado.ruta()` 会回退到可读的 `.json`；语言目录因包含 `textos.json` 而被识别。

## 翻译原则

- **以西班牙语原文为准**；英语目录只用于交叉核对，不作为底本。
- **屏幕阅读器优先：** 句子短，使用中文全角标点，不用晦涩缩写；数字和单位按口语习惯书写。
- **占位符逐字保留：** `{name}`、`{x@y}`、`%s`、`%(name)s`、命令行开关（`--cooperativo`、`--listado`、`--guerra`）、URL、文件名（`data/logs/actualizacion.log`、`alsoft.ini`）和数据键一律不翻译。
- **按键名遵循中文 Windows 习惯：** `Shift`、`Ctrl`、`Alt`、回车、`Esc`、`Tab`、`Page Up`/`Page Down`、`Home`/`End`、退格。
- **术语统一：** `clase` 兵种、`perfil` 配置方案、`complemento` 附加组件、`mando` 手柄、`escuadra` 小队、`pelotón` 排、`compañía` 连、`batallón` 营、`regimiento` 团、`división` 师、`bandera` 旗帜、`ticket` 票、`carro` 坦克、`blindado` 装甲车、`caza` 战斗机、`bombardero` 轰炸机、`avión de ataque` 攻击机、`destructor` 驱逐舰、`acorazado` 战列舰、`portaaviones` 航空母舰、`lancha de desembarco` 登陆艇、`mortero` 迫击炮、`obús` 榴弹炮、`nido de ametralladora` 机枪巢、`mina direccional` 定向地雷。
- **46 组基础源文只有大小写差异**（`El Mercado`/`El mercado`、`A`/`a`、`Control`/`control`）。它们是不同的键，按上下文分别翻译，不能合并。
- 模组文字沿用基础战役的语气；真实人物和部队保留历史名称，读者需要时加中文说明。
- 发现源文笔误、复制粘贴错配、阵营/单位名错漏时，中文按正确对应项处理，并在下方登记；不照搬源文错误。

## 已发现并修正的源文问题

1. 多条基础条目在西班牙语后粘着一句英文，例如 *“Choose your language: press Enter here.”*、*“To change the language, go down to the second option and press Enter.”*、*“Choose the game language with the arrow keys and press Enter.”*。中文只覆盖西班牙语部分。
2. 三条基础条目被截断（`… con pulsar la palanca`、`… pulsando la palanca`）；中文补足为“按下摇杆”。
3. `cada hora y media`（每一小时半）与 `cada media hora`（每半小时）保持区分。
4. 战役叙述：`Nuts`（麦考利夫的著名答复）中文先译“胡扯”，再用括号保留历史原词；阿萨姆团在源文中只写作 “Assam”，中文作“阿萨姆团”；`Dong Ap Bia` 保留当地名称，并附“伏兽山”。
5. 1.4.7 时期源文 `teclas.html` 的 `title` 与 `h1` 版本不一致；1.4.10 源文与中文 `teclas_zh.html` 均已统一为 1.4.10。
6. 源文 `manual.html` 的标题和安装步骤仍写 1.4.8，而正文已经介绍 1.4.10 的枪托砸击、跑道轰炸与“你来开”，甚至预告 1.4.11 的内容。中文 `manual_zh.html` 与源文保持一致，未擅自改版本号；待上游把手册版本更新到 1.4.10 后再同步。
7. `data/mods/filipinas/campanas/islas_de_la_promesa.json` 第 5 关把营救目标写作 `el piloto derribado`（被击落的飞行员），但该关营救的是战俘哈兰，不是飞行员。中文用“战俘”，并登记键 `el prisionero`；源文目标名应更正。
8. 同一模组第 5 关的简报和旁白已经说的是战俘，证实目标名是从第 2 关复制粘贴的错误。
9. `data/mods/resistencia` 的旁白里混入英文/中文标签“Filas Grises”（灰色军团）；中文统一为“灰色军团”。
10. `data/mapas/*.json` 和模组地图保存的村镇名、火山名，原生成器未经 `tr()` 直接显示。补丁在生成时翻译；否则中文界面会显示西班牙语地名（`Douvres`、`La Madre Ceniza`）。
11. 基础任务目标区域 `Base de Aliados` 只存在于数据中，未进入提取目录；现译为“盟军基地”。提取器已扩展到目标区域和任务内嵌地图字段。
12. `data/datos/clases.json` 有一条医疗兵备注从未进入目录；现已翻译。
13. 模组地图曾有 144 个旗帜/村镇/区域/队伍名不在目录中（如 `Armia Krajowa`、`Bryggen`、`Passchendaele`）；现全部进入对应 `idiomas/zh/textos.json`。
14. `data/mods/resistencia/datos/naciones.json` 把内部标识 `res_partisanos` 误填为阵营外号；源文改为 `partisanos`，中文为“游击队员”。
15. `data/mods/filipinas/datos/glosario.json` 的术语 `USAFFE`（美国远东陆军）只有缩写；中文术语统一为“美国远东陆军”，定义与例句保持。
16. 军衔表（`progresion.json` 的 `rangos`）、机器人名称里的军衔、武器时代变体名和音效包名称/说明和模组许可证说明原先直接显示西班牙语/英语；现全部翻译并经 `tr()` 显示。
17. 模组菜单的名称、描述、作者，以及战役人物名、目标区域、撤退点原先把原始字符串直接显示；现统一经 `tr()`/`campanas.texto()` 显示。
18. 音乐目录中的描述性元数据（配器、调式、速度说明）原为西班牙语；现已补入对应模组目录，便于检索与后续界面使用。

## 已执行的校验

- `python herramientas/i18n.py comprobar --idioma zh` → `6075 textos, 0 sin traducir, 0 con huecos mal.`
- 基础目录：6,075/6,075 个键存在，无空值，无重复 id；每条 `{…}`、`%s`、`%(…)s` 标记集合与西班牙语源文完全一致。
- 基础战役：21/21 个文件、1,053/1,053 个节点带非空 `"zh"`。
- 模组目录：2,326 条；每个英文键都有覆盖；额外键是只以西班牙语字符串存在的专名（地图旗帜/村镇/区域、`el prisionero`、额外人物名等）。
- 模组战役：10/10 个文件、434/434 个节点带非空 `"zh"`；每个文件仍可解析为 JSON。
- 地图/任务/作战审计：140 张地图、36 个独立任务、41 场作战；每个名称、描述、队伍、旗帜、村镇、区域、秘密和作战阶段/旁白都能通过合并目录解析为中文。
- 语音文本：基础 92/92 条、模组 114/114 条带 `"zh"`；没有一条缺少中文。
- 模组数据：每个事件和术语都有 `"zh"` 对象；`gran_guerra` 规则和 `sonido_de_epoca` 挑战同样完整。
- 手册检查：7/7 个 `*_zh.html` 均为 `lang="zh-CN"`，每个提取块都含中文；`strong`、`kbd`、`a`、`ul`、`li`、`code`、`p`、`h1`–`h3`、`table`、`tr`、`td` 的开闭计数与源文一致；所有内部锚点（`#menus`、`#orientacion`、`#explorador`、`#mando`、`#mezcla`…）仍可解析，内部链接指向 `_zh.html` 同级文件。西语原版未改。
- 发布检查（`FRENTE_DATA` 指向已安装游戏）：十个模组均以中文名出现，源码中的 31 个战役（含 2 个 1.4.11 预览）均通过 `campanas.texto()` 返回中文标题，`tr()` 对模组武器、地图和区域返回中文。
- 冻结版 1.4.10 检查：cx_Freeze 启动器从 `lib/juego/` 优先加载补丁 `.py`，而不是随包 `.pyc`；启动测试无 traceback，生成地图返回中文村镇/火山名。
- 所有修改过的 JSON 均可解析；源文差异只在既有对象内增加 `"zh"` 值或增加目录键；代码差异只把原本直接显示的字符串送入 `tr()`。

## 参与翻译

用 UTF-8 编辑 `data/idiomas/zh/textos.json`，保持西班牙语键不变，然后运行：

```
python herramientas/i18n.py comprobar --idioma zh
```

术语表和数据文本在 `"es"`、`"en"` 旁接受 `"zh"` 对象。模组目录在 `data/mods/<mod>/idiomas/zh/textos.json` 中保持同样结构；模组战役在每个可翻译节点旁接受 `"zh"` 字符串。

## 许可证

与项目一致：PolyForm Noncommercial 1.0.0；内容采用 CC BY-NC-SA 4.0。
