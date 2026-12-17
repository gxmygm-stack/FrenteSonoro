# 简体中文语言包（`zh`）——帮助与发布说明

为 **《声临前线》（Frente Sonoro）1.4.11** 提供的简体中文本地化。界面、战役、模组、地图、语音文本与文档以可读的 `textos.json` 目录及带 `"zh"` 字段的 JSON 为源；随游戏发布的语言资源以受保护的 `.fsd` 形式提供，游戏通过 `zh` 语言目录读取。

## 1.4.11 主要内容

- 两场美军越南战争战役“北方的陆战队”和“最后的岁月”，以及越南历史战役、行动与海军陆战队。
- 五场波兰新战役与三个新战役任务；1940 年驻法波兰军队；纳尔维克、蒙巴尔、拉加尔德、波美拉尼亚壁垒等内容。
- 潜艇、深水炸弹、声呐、战俘、迫击炮观察员、阵亡者装备的声音、真实维修，以及敌人优先攻击指挥官。
- 宝马 R75 挎斗摩托车、MG 42 与 M45 四联装枪架、自动降落改进。
- 按键帮助与全部按键名称已按中文 Windows 习惯统一：方向键称“左箭头／右箭头／上箭头／下箭头”，`-` 称“连字符”，其余包括 `Shift`、`Ctrl`、`Alt`、`Tab`、`Esc`、`回车`、`空格`、`退格`、`Delete`、`Insert`、`Home`、`End`、`Page Up`、`Page Down`、`逗号`、`句号`、`小键盘 0–9`、`小键盘加号／减号／乘号／斜杠／小数点／回车`、`反引号`。

## 覆盖范围

| 范围 | 中文情况 |
| --- | --- |
| 基础界面目录（`data/idiomas/zh/textos.json`） | 6,290 条，全部有中文 |
| 十个内置模组的界面目录 | 2,326 条，覆盖各模组英文目录的全部键 |
| 基础战役（`data/campanas/*.json`） | 21/21，1,070 个节点 |
| 模组战役 | 10/10，439 个节点（合计 31 个战役、1,509 个节点） |
| HTML 手册（`data/docs/*_zh.html`） | 7/7，全部内容块已译；西语原版保留作回退 |
| 基础地图、任务、作战元数据 | 95 张地图、9 个任务、30 场作战：名称、描述、阵营、旗帜、村镇、区域、秘密 |
| 模组地图、任务、作战元数据 | 50 张地图、27 个任务、12 场作战：同类字段全部由模组目录覆盖 |
| 语音台词文本（`data/voces/frases.json` 及各模组） | 基础 92 条 + 模组 114 条，共 206 条，全部有中文 |
| 内置模组 | 10/10：界面、战役、事件、术语表、规则/挑战、完整 `LEEME_zh.txt` |
| 开发者指南 | `docs/mods_zh.md`、`docs/packs_zh.md`、`docs/traducir_zh.md` |
| 玩家/开发者文档 | `README_zh.md`、`LEEME_zh.txt`、`CHANGELOG_zh.md`、目录说明、`docs/HELP_zh.md` |

合计：**8,616 条界面/数据目录条目**（基础 6,290 + 模组 2,326）、**206 条语音台词文本**、**31 个战役 / 1,509 个节点**、**7 份手册**、**145 张地图**、**36 个独立任务**、**42 场作战**。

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
- **历史专名**（人物、部队、地名、武器型号）按史实保留原名或采用通行译名；首次出现且读者可能需要时加中文说明。军衔名称已全部翻译，不保留 `Private`、`Schütze`、`Serzhant` 等原文。

## 安装

1. 将压缩包解压并覆盖到游戏根目录（与 `FrenteSonoro.exe` 同级）。语言包只含中文资源和文档，不包含玩家选项、存档、地图或回放。
2. 启动游戏，选择 **选项 → 常规 → 语言 → 简体中文**。在中文 Windows 上，语言选项保持 `auto` 时会自动识别。
3. 若之前安装过旧版语言包，直接覆盖即可完成更新。

## 翻译原则

- **以西班牙语原文为准**；英语目录只用于交叉核对，不作为底本。
- **屏幕阅读器优先：** 句子短，使用中文全角标点，不用晦涩缩写；数字和单位按口语习惯书写。
- **占位符逐字保留：** `{name}`、`{x@y}`、`%s`、`%(name)s`、命令行开关（`--cooperativo`、`--listado`、`--guerra`）、URL、文件名（`data/logs/actualizacion.log`、`alsoft.ini`）和数据键一律不翻译。
- **按键名遵循中文 Windows 习惯：** `Shift`、`Ctrl`、`Alt`、回车、`Esc`、`Tab`、`Page Up`/`Page Down`、`Home`/`End`、退格、`Delete`、`Insert`、左/右/上/下箭头、逗号、句号、连字符、空格、小键盘各键、反引号。
- **术语统一：** `clase` 兵种、`perfil` 配置方案、`complemento` 附加组件、`mando` 手柄、`escuadra` 小队、`pelotón` 排、`compañía` 连、`batallón` 营、`regimiento` 团、`división` 师、`bandera` 旗帜、`ticket` 兵力值、`carro` 坦克、`blindado` 装甲车、`caza` 战斗机、`bombardero` 轰炸机、`avión de ataque` 攻击机、`destructor` 驱逐舰、`acorazado` 战列舰、`portaaviones` 航空母舰、`lancha de desembarco` 登陆艇、`mortero` 迫击炮、`obús` 榴弹炮、`nido de ametralladora` 机枪巢、`mina direccional` 定向地雷、`tubo lanzatorpedos` 鱼雷发射管、`carga de profundidad` 深水炸弹、`submarino` 潜艇。
- 只有大小写差异的基础条目（如 `El Mercado`/`El mercado`、`Control`/`control`）是不同键，按上下文分别翻译，不合并。
- 模组文字沿用基础战役的语气；真实人物和部队保留历史名称，读者需要时加中文说明。
- 发现源文笔误、复制粘贴错配、阵营/单位名错漏时，中文按正确对应项处理，并在下方登记；不照搬源文错误。

## 已修正与统一的内容

1. 多条基础条目在西班牙语后粘着一句英文，中文只覆盖西班牙语部分；三条被截断的条目已补足为“按下摇杆”。
2. 源文 `manual.html` 标题和安装步骤仍写 1.4.8，而正文已介绍到 1.4.11。中文 `manual_zh.html` 与源文保持一致，未擅自改版本号；待上游更新手册版本后再同步。
3. 战役叙述：`Nuts` 先译“胡扯”并用括号保留历史原词；阿萨姆团在源文中只写 “Assam”，中文作“阿萨姆团”；`Dong Ap Bia` 保留当地名称并附“伏兽山”。
4. `data/mods/filipinas/campanas/islas_de_la_promesa.json` 第 5 关的目标名写成 `el piloto derribado`（被击落的飞行员），但该关营救的是战俘哈兰；中文用“战俘”，源文目标名应更正。
5. `data/mods/resistencia` 的旁白里混入“Filas Grises”标签；中文统一为“灰色军团”。华沙下水道段落的 `túnel`、`boca de la alcantarilla` 统一译作“下水道”“下水道口”，玛格达 `disparar contra la puerta` 译作“朝大门开枪”而不是“开炮”。
6. 基础地图、模组地图里未经 `tr()` 显示的村镇名、旗帜名、区域名、目标区域、军衔表、模组菜单、战役人物名、音乐元数据等已全部进入目录并经 `tr()` 显示。
7. 模组地图曾缺失的旗帜/村镇/区域/队伍名已补齐；`data/mods/resistencia/datos/naciones.json` 的 `res_partisanos` 改为 `partisanos`；`data/mods/filipinas/datos/glosario.json` 的 `USAFFE` 补全中文术语“美国远东陆军”。
8. 1.4.11 新词条中：`Montaje cuádruple M45` 与相关说明统一为“M45 四联装枪架”；`sidecar` 统一为“挎斗摩托车／挎斗机枪手”；`torreta eléctrica` 指电动枪架，不作“炮塔”；`escuadra` 统一为“小队”，不写“班”；`tubo` 在潜艇语境为“鱼雷发射管”；驱逐舰的 `popa` 为“舰尾”，潜艇为“艇首／艇尾”。
9. 潜艇与舰名采用通行中文译名：`Gato` 级“小鲨鱼级”，`HMS Upholder`“支持者”号，`ORP Orzeł`“鹰”号，`ORP Sokół`“隼”号，`ORP Grom`“雷霆”号。
10. 波兰战役：`10.º Regimiento de Cazadores Montados` / `10.º de Cazadores a Caballo` 统一为“第10骑马步枪团”；`La colina Działek` 译“贾韦克山”；`Maczuga` 音译“马楚加”并注明意为“狼牙棒”。
11. 人物绰号按音译加说明：伊雷娜·“克罗普卡”（小圆点）；其他外文姓名与绰号不按词义翻译。
12. 中文文档统一：`Lagarde` 作“拉加尔德”（不写“拉加德”）；`private missions` 作“列兵任务”（不写“普通士兵任务”）；宝马 R75 作“挎斗摩托车”；`-` 键作“连字符”；`M45` 作“四联装枪架”。
13. 按键帮助：`juego/interfaz/teclado.py` 不再把 `pygame.key.name()` 的原始键名直接送入 `tr()`，避免 `a` 被译成“在”、`p` 被译成其他词；未列入名称表的单字符键统一显示为大写字母；主键本身是 `Ctrl`/`Shift`/`Alt` 时不再重复加修饰键前缀；补充小键盘、反引号、左右 `Alt` 的显示名称，并在英中目录中同步词条。

## 已执行的校验

- `python herramientas/i18n.py comprobar --idioma zh` → 基础目录 6,290 条，0 条未翻译，占位符无异常。
- 基础目录无空值；每条 `{…}`、`%s`、`%(…)s` 标记集合与西班牙语源文一致。
- 基础战役 21/21 个文件、1,070/1,070 个节点带非空 `"zh"`。
- 模组目录 2,326 条；每个英文键都有覆盖；额外键是只以西班牙语字符串存在的专名。
- 模组战役 10/10 个文件、439/439 个节点带非空 `"zh"`；每个文件仍可解析为 JSON。
- 地图/任务/作战审计：145 张地图、36 个独立任务、42 场作战；每个名称、描述、队伍、旗帜、村镇、区域、秘密和作战阶段/旁白都能解析为中文。
- 语音文本：基础 92/92 条、模组 114/114 条带 `"zh"`。
- 手册检查：7/7 个 `*_zh.html` 均为 `lang="zh-CN"`，每个提取块都含中文；内部锚点和指向 `_zh.html` 的内部链接仍可解析；西语原版未改。
- 源码测试：`pruebas/test_1411_nombres_teclas.py`、语言/日期/1.4.11 相关测试与 `herramientas/validate_json.py` 全部通过。
- 发布检查：十个模组均以中文名出现，31 个战役均返回中文标题，`tr()` 对模组武器、地图和区域返回中文；修改过的 JSON 全部可解析。

## 参与翻译

用 UTF-8 编辑 `data/idiomas/zh/textos.json`，保持西班牙语键不变，然后运行：

```
python herramientas/i18n.py comprobar --idioma zh
```

术语表和数据文本在 `"es"`、`"en"` 旁接受 `"zh"` 对象。模组目录在 `data/mods/<mod>/idiomas/zh/textos.json` 中保持同样结构；模组战役在每个可翻译节点旁接受 `"zh"` 字符串。

## 许可证

与项目一致：PolyForm Noncommercial 1.0.0；内容采用 CC BY-NC-SA 4.0。