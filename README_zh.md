# 声临前线（Frente Sonoro）

[Español](README.md) · [English](README_en.md) · **简体中文**

**一款 3D 合成兵种战争音频游戏，专为不看屏幕也能完整游玩而设计。**

步兵、装甲、飞机、直升机和舰船在同一片战场上作战，背景覆盖第二次世界大战与越南战争。一切靠听觉进行：双耳声、读屏语音、盲文显示，以及贯穿每项机制的方位辅助。

> **中文译名说明：** 正式译名为 **声临前线**。原名 *Frente Sonoro* 直译是“声音前线”；“声临”既取“声临其境”之意，也谐“身临前线”，更贴合这款靠声音判断方位、靠听觉作战的游戏。可执行文件、仓库与更新地址仍沿用 *Frente Sonoro*。

- **版本：** 1.4.11
- **平台：** 64 位 Windows 10 与 11，便携版（无需安装）
- **语言：** 西班牙语、英语与简体中文（界面与主要文档）；录制语音为西班牙语和英语，语音台词文本已提供中文
- **作者：** Héctor J. Benítez Corredera
- **许可：** 非商业使用并注明项目名称（代码 PolyForm Noncommercial 1.0.0；内容 CC BY-NC-SA 4.0）
- **下载：** [版本发布页](https://github.com/hxebolax/FrenteSonoro/releases/latest)

《声临前线》是一款原创游戏，灵感来自大规模合成兵种战役的广度。它不使用任何商业游戏的地图、声音、标志、角色或代码。

## 目录

**玩家部分**

- [1.4.11 版新内容](#1411-版新内容)
- [1.4.10 版新内容](#1410-版新内容)
- [1.4.9 版新内容](#149-版新内容)
- [五分钟上手](#五分钟上手)
- [系统要求](#系统要求)
- [你会体验到什么](#你会体验到什么)
  - [内置无障碍功能](#内置无障碍功能)
  - [声音](#声音)
  - [真实物理](#真实物理)
  - [无视觉方位感](#无视觉方位感)
  - [战斗、伤势与班组](#战斗伤势与班组)
  - [军队、武器与载具](#军队武器与载具)
  - [游玩方式](#游玩方式)
  - [指挥、后勤与战线](#指挥后勤与战线)
  - [学习游玩](#学习游玩)
  - [多人游戏与社区](#多人游戏与社区)
  - [自定义](#自定义)
  - [创作内容与模组](#创作内容与模组)
- [头部追踪（OpenTrack）](#头部追踪opentrack)
- [主要按键](#主要按键)
- [更新](#更新)
- [玩家帮助与文档](#玩家帮助与文档)

**开发者部分**

- [开发环境搭建](#开发环境搭建)
- [项目结构](#项目结构)
- [架构概要](#架构概要)
- [测试与验证](#测试与验证)
- [内容工具](#内容工具)
- [受保护数据与编辑器](#受保护数据与编辑器)
- [翻译](#翻译)
- [编译与发布版本](#编译与发布版本)
- [参与贡献](#参与贡献)
- [技术文档](#技术文档)

**另外：** [制作人员](#制作人员) · [支持项目](#支持项目) · [许可](#许可) · [贡献者](#贡献者)

---

# 玩家部分

## 1.4.11 版新内容

美军的越南战争、更多波兰内容、潜艇和战俘。几乎都是大家在论坛和 GitHub 上提出的（[完整说明](https://github.com/hxebolax/FrenteSonoro/releases/tag/v1.4.11)、[玩家新内容](data/docs/novedades_zh.html)、[更新日志](CHANGELOG_zh.md)）：

- **美军的越南战争：** 陆战队和 1970-1972 年的两场新战役、十一场历史战役、四个行动，以及越南的美国海军陆战队军队。
- **更多波兰内容：** 五场战役（维索卡、蒙巴尔、拉加德、纳尔维克和波美拉尼亚壁垒）、三个战役任务和 1940 年的波兰军队。现在共有 89 场历史战役和 30 个行动。
- **普通士兵任务：** 在一些任务中由一位有名字的战友指挥，他用无线电给你下命令并等你。
- **潜艇：** 从 U 艇到小鲨鱼级，在潜望镜深度发射鱼雷；驱逐舰配有声呐和深水炸弹。
- **战俘**和**迫击炮观察员**；阵亡者的装备能听到了；真实维修和敌人优先攻击指挥官作为选项。
- **载具：** 宝马 R75 边三轮摩托，以及 MG 42 和 M45 防空武器。
- **飞机：** 拦截任务的飞机会起飞，地面管制，以及几乎重做的自动降落：80 次测试中降落 72 次，没有坠毁。
- **修正：** 勃朗宁不再说“eh”，教程 3、10 和 12，信标带你到载具旁，边缘警告。
- **更小的更新：** 从下一个版本起，只会下载有变化的内容。

## 1.4.10 版新内容

你的小队在载具上会真正服从命令，而且无论从哪个版本升级，更新都会让游戏完整而干净。几乎都是大家在论坛上提出的（[完整说明](https://github.com/hxebolax/FrenteSonoro/releases/tag/v1.4.10)、[玩家版新内容](data/docs/novedades_zh.html)、[更新日志](CHANGELOG_zh.md)）：

- **“上我的车”已修复：** 即使旁边有更近的载具，士兵也会上你的车；他们在车上时，没有人会自行下车或去开车（再也不会有人不停地上车下车）。
- **“你来开”：** 新命令，让你小队的一名士兵驾驶你的载具，把你送到你指定的地方，你专心射击。
- **枪托砸击**（长枪，<kbd>Alt</kbd> + <kbd>F</kbd>）：正面击倒并打晕，从背后可使敌人失去战斗力。
- **可以让跑道失效：** 轰炸敌方跑道，在修复之前他们的飞机无法起飞。
- **看不见也能驾驶：** 传感器会提醒横在路上的载具，<kbd>Alt</kbd> + <kbd>Q</kbd> 会告诉你在往哪里开、哪个方向畅通。
- **更新：完整而干净：** 打开新版本时，游戏会检查全部文件，只下载缺少的部分，删除旧版本遗留的文件，然后重新启动。你的数据永远不会被改动。

## 1.4.9 版新内容

完整的中国战场，一直打到 1945 年，外加许多修正，几乎都是大家在论坛和 GitHub 上提出的（[完整说明](https://github.com/hxebolax/FrenteSonoro/releases/tag/v1.4.9)、[玩家版新内容](data/docs/novedades_zh.html)、[更新日志](CHANGELOG_zh.md)）：

- **菜单不再卡死：** 在某些电脑上，“战役”和“历史战役”每次按键都很慢，按住方向键时菜单会自己移动，游戏随之卡死。现在在所有电脑上都会立即响应。
- **完整的自动更新：** 现在也会带来以前被跳过的新战役、行动、模组、音乐和语音，并删除某个版本撤下的录音（机枪开火时听到的“eh”）。如果你从 1.4.8 升级后缺少内容，主菜单会提供“完成更新”。
- **完整的中国战场：** “八年”打到 1945 年，新增两章（衡阳和雪峰山），另有六场新的历史战役：万家岭、昆仑关、常德、衡阳、松山和湘西。
- **指挥官的补给箱** 会一直留在地面直到本局结束，可以用信标标记并前往。
- **驱逐舰教程：** 舰船开始时朝向开阔海面，掉头时不用停船，还能听到已转的角度。
- **更忠于历史：** 在埃本-埃马尔和克里特，德国伞兵不再配备 1943 年才出现的 FG 42 和铁拳。
- **语言：** 中文由 gxmygm-stack 校订，首次启动的欢迎语现在会使用你的语言。

## 五分钟上手

1. 从[版本发布页](https://github.com/hxebolax/FrenteSonoro/releases/latest)下载 `FrenteSonoro-x.y.z.zip`。
2. 解压到任意位置，会得到 `FrenteSonoro` 文件夹。
3. 戴上耳机，运行 `FrenteSonoro.exe`。
4. 第一次启动会打开一个八步向导：玩家档案、语音、声音、操作与辅助。每个选项按 **F1 都会说明用途**。之后可从“选项”重新打开。
5. 推荐顺序：“学习与帮助 → 3D声音实验室”，然后“开始游戏 → 训练与教程”。

无需安装：你的选项、档案和对局都保存在游戏的 `data` 文件夹中。要把游戏带到另一台电脑，复制整个文件夹即可。

## 系统要求

- 64 位 Windows 10 或 11。无需安装 Python：编译版已内置。老电脑也能运行：如果处理器不支持现代指令集，游戏会使用为其准备的数学库。
- 耳机。用音箱也能玩，但会丢失部分空间信息。
- 读屏软件（NVDA、JAWS、讲述人……）；如果没有，则使用 Windows 语音（SAPI 5）。
- 可选：Xbox、PlayStation、Nintendo 或兼容手柄，盲文显示，以及用于语音聊天的麦克风。
- 若要通过互联网开设对局：在作为服务器的那台电脑的路由器上开放 TCP 端口。

## 你会体验到什么

### 内置无障碍功能

- 全部操作都可用键盘或手柄完成。所有按键和所有手柄按钮均可更改。使用手柄时，教程会播报手柄按钮而不是键盘按键。
- 启动时跟随 Windows 语言：西班牙语、英语、简体中文，或 `data\idiomas` 中新增的任何翻译。某种语言缺少的内容会用英语播报。
- 游戏通过你的读屏软件及其盲文显示朗读。消息有优先级：紧急信息会打断，旧提示会过期，Ctrl 让语音闭嘴，并可翻阅历史记录复听。
- 可按通道设置简短、普通或详细播报（无线电、目标、战斗和方位），更改时会给出示例。
- 所有菜单的所有选项都有 F1 帮助。若在菜单中停留不动，游戏可重复当前选项。
- 十二种玩家档案可一次性调整大量选项：第一次接触、有经验的盲人玩家、低视力、听力受限、单手、手抖等。另有左手、自适应手柄或盲文显示等附加组件。
- 面向低视力（大字号、高对比度、字幕、声音指示器、高对比度地图、无闪烁）、听力受限（单声道、平衡、分耳均衡、动态范围）和行动不便（切换代替按住、自动前进、防抖、确认延迟、粘滞修饰键、单手方案）的选项。

### 声音

- 基于 OpenAL Soft 的双耳 3D 声音：戴耳机可分辨前后、上下。另有立体声与单声道回退。
- 双耳声音适用于任何耳机：如果 Windows 只能输出 7.1（USB 游戏耳机、SteelSeries Sonar 等），游戏会自行计算 3D 声音并以立体声输出。
- 音量按动作游戏标准测量（战斗中约 -18 LUFS），总音量最高 400%，声音传播距离可调。
- 可调方向增强：后方声音更闷，上方声音略尖，以免把前后、上下听混。
- 八种 HRTF 头型，可选最贴合你耳朵的一种：默认一种、项目计算三种、约克大学 SADIE II 数据库实测四种。
- 内置 CC0 真实录音包，逐个文件注明作者与来源。自带声音目录共 382 个声音（其中 46 个是 1.4.8 新增的），一个不缺。每段武器录音都只有一发射击：全自动时，游戏按武器的真实射速把它们连起来。
- 每种武器的声音始终一致，便于凭听觉辨认，音高变化几乎不可察觉。想要变化的人可开启“每次射击使用不同录音”。
- 声音物理：声速 343 米/秒（掠过的子弹先于远处枪声被听到）、遮挡、经门/缺口/墙角的传播、按地形产生的混响，以及远处枪炮声。
- 带优先级的混音：关键声音（手榴弹、掠过的子弹、受伤）会压过其他声音。另有峰值限制器和发声数上限，避免混乱。
- 可感受到的压制：密集火力下声音会变闷，能听到呼吸和心跳。可调整或关闭。
- 真实的 3D 声音（1.4.8），每一部分都可在“选项”→“声音与音乐”→“3D声音真实感”中单独开关：多普勒效应、高频随距离衰减、每个地点的回声、驾驶舱与装甲、按材料遮挡、固定在世界中的环境声、枪声响起时安静下来的动物、分层爆炸、武器的精确射速和三种混音配置。掠过的子弹正好在它经过的地方发出爆裂声。
- 附近墙壁的回声，就像回声定位：你的脚步、射击和手杖声会从墙壁反射回来。聆听模式（按住 7 键，静止并蹲下或卧倒）可以听清附近的脚步声。
- 真实地点录制的回声（卷积）：教堂、地堡、隧道、森林和金属驾驶舱，脉冲响应来自 OpenAIR（约克大学）和 Freesound。
- 使用 OpenTrack 的头部追踪（输出“UDP over network”，127.0.0.1，端口 4242）：用摄像头或手机，转动头部，声音随之转动。[“声临前线的 OpenTrack”下载包](https://xebolax.synology.me/FrenteSonoro/OpenTrack-para-FrenteSonoro.zip)已全部配置好，附西班牙语、英语和中文说明。
- 原创管弦乐覆盖每种情境与时代，模组中也有：83 首由项目提示词经 Google Flow Music 生成；每种语言录制 570 多句语音：无线电、命令、战斗喊话、司令部与战役旁白。

### 真实物理

从 1.4.8 起，游戏有了自己的物理，单机和服务器完全相同。子弹以真实速度飞行、下坠、在空气中减速并被风吹偏；能打穿树篱和木头，但打不穿石头。坦克的装甲分面，按角度跳弹，履带、车轮、发动机和炮塔会损坏。手榴弹按地面反弹，冲击波会把人掀倒推开，炸弹炸出的弹坑可以当掩体。风会吹动降落伞、烟幕、子弹、炮弹和飞机；载具有质量，受坡度和泥泞影响，会侧滑但绝不翻车。瞄准辅助和机器人会修正下坠和提前量。

### 无视觉方位感

- “我在哪里”（L）播报最近的旗帜与战线，另有区域描述（Shift + L）。
- 罗盘、转向下一个正方位，以及 45 度和 180 度转身。
- 墙壁、水面、高低差、门和楼梯扫描；无需转身即可指向的方向扫描；以及按障碍物类型发出不同音调的盲杖。
- 通用雷达、仅敌人雷达或仅载具雷达、旗帜与目标。
- 可绕开障碍的路线信标、带网格的地图探索器，以及想前进却没动时的提示。
- “有人看见你”和“有人瞄准你”的提示；附近即将落弹时提示“卧倒！”；丢失锁定目标时有声音提示。
- 飞行辅助（升降速度表、地平线、近地与失速警告、高度与航向助手、自动降落）、驾驶用近距传感器和航行用测深仪。
- 瞄准辅助可分级，且绝不会暴露你队伍真正看不见的敌人。如果你愿意，Tab 可以只选择你的武器射程内的敌人。

### 战斗、伤势与班组

- 七个兵种：突击、侦察、卫生员、工兵、反坦克、支援和特种兵。主武器在出生时选择。工兵携带六件武器，其中有反坦克地雷和防步兵地雷（第二次世界大战中用本国军队的：德国的 S-35 跳雷、美国的 M2 跳雷或苏联的 POMZ-2 桩雷）。
- 伤势：出血、包扎、呼叫卫生员的重伤员、拖到掩体后，以及把你扶起的卫生员。
- 每次死亡的旁白：谁击倒了你、用什么、多远、从哪个方向（Ctrl + M 重复）。
- 班组：向小队下达命令、楔形队形，以及你倒下后接管班组中的另一名士兵。
- 潜行与狙击手：夜晚和天气会改变可见与可听范围；哨兵、警报、无声匕首，以及凭听觉猎杀狙击手。
- 可配置的敌方智能：视觉、听觉、记忆、掩体利用、压制、士气、撤退，以及每支军队特有的战术，并对凭听觉游玩者保持公平。五种难度，其中一种可自定义。

### 军队、武器与载具

- 二十一支真实军队：
  - 第二次世界大战：美国、海军陆战队、英国与英联邦、苏联、德国（以及 1939—1940 年的德军）、日本（以及 1937—1938 年的日军）、意大利、波兰的三支军队（1939 年的波兰军队、西方的波兰武装力量和东方的波兰第一集团军），以及中国的两支军队：1937—1945 年的中国军队和缅甸的 X 部队。
  - 越南战争：美国、南越、澳大利亚与新西兰、北越、越共，以及 1954 年的法兰西联盟。
- 256 种武器和 197 种载具，每种都有自己的声音：从 M1加兰德、Kar98k、PPSh-41 到 M16 和 AK-47；从谢尔曼、虎式、T-34 到喷火、斯图卡、休伊、眼镜蛇和幽灵。
- 吉普车、装甲输送车、坦克、战斗机、轰炸机、登陆艇、驱逐舰、航空母舰、运输与武装直升机、喷火喷射器、内河巡逻艇和固定阵地。
- 越共地道、陷阱，以及可在任意空地降落的直升机，让越南战争成为另一种战争。

### 游玩方式

- **战役：** 二十一个带旁白的战役，含人物、奖章和进度。其中十八个取材于二战与越南战争双方，共 151 个任务（其中五个讲述波兰士兵：从韦斯特普拉特和第 303 中队到卡西诺山、法莱斯和柏林；还有讲述中国士兵、从上海到缅甸的“八年”；另有两个讲述美国在越南：1965 年至 1969 年的陆战队，以及 1970 年至 1972 年的最后岁月）；另三个是原创故事。
- **历史战役：** 89 场发生在真实地点的战役，从奥马哈海滩、韦斯特普拉特、上海四行仓库、衡阳、斯大林格勒、硫磺岛，到德浪河谷、溪山、奠边府。选择阵营即可开战。
- **行动：** 三十场把历史战役串联起来的行动，前后连贯并有增援。
- **征服与团队对抗**，可在六张内置地图和 73 张历史地图上进行。
- **自定义快速对局：** 地图最大 4,000 米，双方军队可选，每队最多 64 名士兵，可设时刻、天气和载具。
- **独立任务**，目标环环相扣（夺取、防守、破坏、救援、渗透、猎杀狙击手……），也可游玩自己创建的任务。
- **联网对抗机器人的合作模式**：波次、任务、战役和行动。

### 指挥、后勤与战线

- 无线电指挥官有五种技能：炮击、烟幕、侦察、补给和增援。可由玩家或机器人担任。
- 小队集结点、补给卡车、前哨，以及固定点位的工兵工事。
- 可预测的墙壁与胸墙破坏、随天气预报变化的天气、照明弹和探雷器。

### 学习游玩

- 十二个按顺序进行的引导教程：移动与辨向；步兵战斗；你的武器与手榴弹；兵种、装备与小队；地面载具；固定武器；航空；从飞机上轰炸；直升机；登陆与舰船；驱逐舰；以及你的首次征服。Shift + K 重复指令，Shift + O 给出提示。
- 3D声音实验室和声音库，可试听游戏中的每个声音。
- 靶场与听觉挑战（带奖章）：枪声来自哪个方向、是什么武器、距离多远、什么载具正在靠近。
- 军事术语表、收录各军武器与载具的军械库、可选的自适应难度，以及随你熟练而自动撤除的辅助。

### 多人游戏与社区

- 权威服务器，可独立运行（`FrenteSonoroServidor.exe`）或内置在游戏中；机器人会给真人让位，重连后仍是同一名士兵。
- 位置语音聊天（听到附近的人，且能听出方位）和小队无线电，使用 Opus 编码。文字聊天按频道用不同语音朗读。
- 局域网服务器浏览器，以及可选的公开服务器列表。
- 按服务器设定规则、地图投票和管理。“全员盲玩”规则让看得见与看不见的玩家条件对等。
- 排行榜、战队、按军队划分的军衔、回放与观战模式、持久战与事件，并为新手服务器提供标记。

### 自定义

《声临前线》面向差异很大的玩家群体，因此几乎所有内容都能在“选项”中调整：

- 各类声音的音量、混音、HRTF、均衡和左右耳音量；
- 游戏说话多少，以及如何播报方向：时钟方位、左右、度数或正方位；
- 距离用米或步数；
- 瞄准、导航、飞行和驾驶辅助；
- 自动暂停、防坠落、自动拾取和自动射击；
- 按键、手柄（含方向振动）、按键重复和单手方案；
- 面向低视力的画面与字幕；
- 难度和敌人行为。

### 创作内容与模组

- **无障碍生成器**：地图（八种景观：雪地、废墟、丛林、火山、树篱田、草原、山地和热带）与任务。地图可听描述、用探索器走遍并保存。
- **内容编辑器**（`FrenteSonoroEditor.exe`），支持读屏，可编辑武器、兵种、载具、地图、任务、声音、语音、语言和模组。
- **模组：** 在“模组”菜单中启用。内置十个示例：
  - 朝鲜战争；
  - 大战（第一次世界大战）；
  - 冬季战争；
  - 抵抗与游击队；
  - 伞兵；
  - 菲律宾；
  - 突击队；
  - 最后战壕（波次生存）；
  - 灰烬群岛（虚构战争）；
  - 时代之声（仅音频）。

  每个模组都有自己的真实声音、语音、行动和同时代指挥官。
- **声音包、音乐包和语音包**：用同名文件覆盖，即可替换任意声音或录音。

## 头部追踪（OpenTrack）

开启头部追踪后，你真的转动头部，游戏里的声音也会跟着转：如果枪声在正前方，你把头转向右边，它就会移到你的左边。这是解决耳机上前后混淆的最好办法。只转动听觉：武器、瞄准和士兵的朝向都不会动。可追踪左右转动（最多 180 度）、俯仰（最多 90 度）和侧倾（最多 90 度）。如果 OpenTrack 停止，游戏不会等待：听觉会自动回到正中。

### 需要什么

- 声临前线 1.4.8 或更新版本，耳机，以及 HRTF 环绕声（默认开启）。
- **声临前线的 OpenTrack** 包，从我们的服务器下载：**[OpenTrack-para-FrenteSonoro.zip](https://xebolax.synology.me/FrenteSonoro/OpenTrack-para-FrenteSonoro.zip)**（约 69 MB）。里面是 OpenTrack 2026.1.0 自由软件（[github.com/opentrack/opentrack](https://github.com/opentrack/opentrack)），已经为游戏配置好，附启动器、安卓应用以及西班牙语、英语和中文说明。
- 能追踪头部的设备，以下任选其一：
  - 普通摄像头（笔记本自带或 USB 的），身上什么都不用戴；
  - 绑在耳机上的安卓手机，配合包里附带的免费应用 FreePIE IMU；
  - 装有能把头部转动发送给 OpenTrack 的应用的 iPhone（例如 Smart Head Track for OpenTrack 或 Head Tracker）。

### 包里已经配置好的内容

- 摄像头追踪器“neuralnet tracker”（识别人脸，无需标记或灯光）和防抖的 Accela 滤波器。
- “UDP over network”输出到 127.0.0.1 端口 4242：正是游戏监听的地址。
- 开始时自动居中，随时按 **Pause** 键重新居中。
- 自动启动：OpenTrack 打开时，检测到 `FrenteSonoro.exe` 启动就开始追踪，游戏关闭时停止。
- 手机用的配置使用不与游戏冲突的端口：安卓 5555，iPhone 5550。
- 便携模式：设置保存在它自己的文件夹里。已删除不需要的模块（Wii、Kinect、Tobii、Eyeware、Hydra、Rift）。

### 如何开始使用

1. 下载[这个包](https://xebolax.synology.me/FrenteSonoro/OpenTrack-para-FrenteSonoro.zip)，解压到你自己的文件夹，例如“文档”或桌面（不要放进“Program Files”）。
2. 在游戏中进入 选项 → 声音与音乐 → “头部追踪（OpenTrack）”，勾选复选框，端口保持 4242。立即生效。
3. 打开 `1 Abrir OpenTrack con la webcam.bat`（用摄像头打开 OpenTrack）。第一次运行时如果 Windows 提示，选择“更多信息”和“仍要运行”，并在专用网络上允许网络访问。
4. 面向前方，打开游戏：OpenTrack 会自动开始。也可以在它的窗口中按空格键，焦点一开始就在 Start 按钮上。
5. 查看这些选项中的“状态”一行：应显示“正在接收”和你头部的角度。

使用安卓手机：安装 `FreePIE_IMU_Android9.apk`，在应用里填写电脑的 IP 和端口 5555，然后打开 `1b Abrir OpenTrack con el movil Android.bat`。使用 iPhone 应用：填写电脑的 IP 和端口 5550，然后打开 `1c Abrir OpenTrack con una app de iPhone.bat`。

### 游戏选项

| 选项 | 作用 | 默认 |
|---|---|---|
| 头部追踪（OpenTrack） | 开启或关闭 | 关闭 |
| OpenTrack端口 | 4242、4243、4244、5005 或 6000；必须与 OpenTrack 一致 | 4242 |
| 反转头部转动方向 | 向右转头时声音也往右移时勾选 | 关闭 |
| 状态 | 显示是否收到数据及角度，或错误信息 | — |

### 遇到问题

- “正在端口4242等待OpenTrack数据”：OpenTrack 没有运行；按 Start，或在 OpenTrack 打开的情况下启动游戏。
- “无法监听端口4242”：其他程序占用了该端口；关闭它，或在游戏和 OpenTrack 中更换端口。
- “正前方”不在你面对的方向：面向前方，按 Pause。
- 声音发抖：让脸上更亮一些（摄像头在黑暗中无法工作）。
- 手机没有数据：确认同一 Wi-Fi、IP 和端口正确，并且 Windows 防火墙允许 `opentrack.exe` 在专用网络上接收数据。

更多细节见[手册](data/docs/manual_zh.html#opentrack)。

## 主要按键

以下为默认按键；全部可在“选项 → 按键”中更改。完整列表见 [data/docs/teclas_zh.html](data/docs/teclas_zh.html)，游戏内按 F1 可播报当前可用按键。

| 操作 | 按键 |
|---|---|
| 移动 | W、S、A、D；左 Shift 奔跑 |
| 转身与瞄准 | 方向键；逗号和句号转 45 度；减号键转身 180 度 |
| 姿态 | X 蹲下，Z 卧倒，J 跳跃 |
| 射击与换弹 | 空格、R；1 到 6 切换武器；G 手榴弹；Shift + F 匕首 |
| 载具 | E 或回车上下车；X 切换座位；I 载具状态 |
| 我在哪里 | L；Shift + L 描述区域 |
| 罗盘与正方位转向 | C；Ctrl + C |
| 扫描、方向扫描与盲杖 | Q；Ctrl + Q；Alt + Q |
| 聆听模式（静止并蹲下或卧倒） | 按住 7 |
| 通用、敌人与物体雷达 | N；Ctrl + N；Alt + N |
| 路线信标与地图探索器 | B；F3 |
| 生命、旗帜、记分板与目标 | H、O、M、K |
| 包扎与上次死亡 | Ctrl + F；Ctrl + M |
| 无线电、命令与切换士兵 | Y；U；Shift + U |
| 指挥官、战报与集结点 | Ctrl + R；Ctrl + H；Ctrl + P |
| 近距语音与小队无线电 | Alt + V；Alt + R（按住或按两次） |
| 文字聊天 | F9 全体，F10 队伍，Shift + F9 小队 |
| 网络与社区菜单 | Alt + M |
| 帮助 | F1 当前按键；Shift + F1 全部操作 |
| 重复指令与提示 | Shift + K；Shift + O |
| 语音 | Ctrl 闭嘴；F2 重复；Page Up / Page Down 翻阅历史 |
| 暂停 | Esc |

使用手柄时，左摇杆移动，右摇杆转身和瞄准，右扳机射击，左扳机奔跑。按钮功能随情境变化，可在“选项 → 手柄”中重新分配。

## 更新

游戏启动时会查找新版本。安装前会核对三项：作者的数字化签名（Ed25519）、安装包大小和 SHA-256 指纹。然后：

- 创建备份；
- 安装，且不改动你的数据；
- 若新版本无法启动，则回滚。

下载过程中，按任意键都会播报进度（“42%：430 兆中的 180 兆”），Esc 取消；下次会从断点继续。

绝不安装更旧的版本，也绝不安装未签名版本。在“选项 → 更新”中可选择检查位置（游戏服务器、GitHub 或两者），或关闭检查。

## 玩家帮助与文档

以下内容也可在游戏内“学习与帮助”中打开：

- [手册](data/docs/manual_zh.html)
- [按键列表](data/docs/teclas_zh.html)
- [各版本更新内容](data/docs/novedades_zh.html)
- [声音包、音乐包与语音包](data/docs/packs_zh.html)
- [地图与任务生成器](data/docs/generadores_zh.html)
- [模组](data/docs/mods_zh.html)
- [内容编辑器](data/docs/editor_zh.html)

发现错误或有想法？请在 <https://github.com/hxebolax/FrenteSonoro/issues> 提交问题。若出现故障，原因会记录在 `data\logs\sesion.log`：请把它附在问题报告中。

---

# 开发者部分

## 开发环境搭建

需要 **64 位 Python 3.15**（标准 CPython，不是无 GIL 变体），并通过 `py` 启动器安装。

```
git clone https://github.com/hxebolax/FrenteSonoro.git
cd FrenteSonoro
entorno.bat
jugar.bat
```

| 文件 | 作用 |
|---|---|
| `entorno.bat` | 用 `py -3.15` 创建 `.venv` 并安装 `requirements-dev.txt` |
| `jugar.bat` | 从源码启动游戏（`main.py`） |
| `servidor.bat` | 从源码启动专用服务器（`servidor_main.py`），选项与可执行文件相同 |
| `editor.bat` | 内容编辑器（`editor.py`） |
| `probar.bat` | 运行测试（`pytest pruebas`） |
| `compilar.bat` | 测试、用 cx_Freeze 编译、数据保护、自检、打包 ZIP 并生成签名 `version.json` |
| `publicar.bat` | 把编译版本发布到游戏服务器 |

依赖（版本固定在 `requirements.txt`）：pygame-ce、numpy、soundfile、accessible-output2、pywin32、cryptography 和 wxPython；开发还需 pytest 和 cx_Freeze。OpenAL Soft 以 DLL 形式放在 `terceros/openal_soft`。设置环境变量 `FRENTE_SIN_PAUSA` 后，`.bat` 结束时不会暂停。

## 项目结构

```
main.py                 游戏启动
servidor_main.py        专用服务器
editor.py               内容编辑器（wxPython）
juego/
  nucleo/               路径、选项、日志、翻译、数据加密
  mundo/                3D 地图、地图生成器、导航、地图目录
  simulacion/           权威模拟：士兵、武器、载具、模式、
                        伤势、战线、指挥官、后勤、天气、行动
  ia/                   机器人、战术与各军队条令
  red/                  协议、服务器、客户端、快照、语音聊天
  comunidad/            排行榜、战队、回放、持久战、事件
  audio/                OpenAL/HRTF 引擎、混音、传播、声音库、音乐、语音
  interfaz/             界面、对局、方位、键盘、手柄、语音、教程
  servicios/            签名更新器
editor/                 编辑器模型、架构与窗口
data/                   游戏数据（武器、兵种、载具、军队、AI、档案）、
                        地图、任务、战役、行动、模组、声音、音乐、
                        语音、HRTF、语言与用户文档
herramientas/           编译、签名、发布、翻译、内容生成器、
                        测试机器人，以及真实录音流水线（sonidos_cc0）
pruebas/                pytest 测试
docs/                   技术文档
terceros/               OpenAL Soft 及其许可
```

## 架构概要

- **固定步长的权威模拟。** 本地对局和服务器共用同一个模拟（`juego/simulacion/simulacion.py`）。本地由客户端进程内运行；联网时服务器运行模拟，并向每名玩家发送经过过滤的快照：只包含该玩家有权知道的信息（`juego/red/instantanea.py`）。这样没人能听到不该听的内容。
- **界面是屏幕栈**（`juego/interfaz/app.py`）。每个屏幕接收按键，通过 `voz.py` 说话，并通过声音库发声。打开或关闭屏幕的按键在松开前不会再次生效。
- **音频。** `motor.py` 管理带 HRTF 的 OpenAL 声源。`mezcla.py` 把声音分到带优先级的总线，处理闪避、发声数上限和限制器。`propagacion.py` 计算遮挡和经门的传播路径。`sonidos.py` 按此顺序查找每个键：所选声音包、模组声音包、模组声音、回退声音、内置声音。
- **数据优先于代码。** 武器、载具、军队、AI、规则、进度、混音以及几乎所有可调内容都放在 `data/datos/*.json`。模组通过深度合并叠加（`juego/simulacion/datos.py`）。
- **无障碍是硬性要求。** 每个选项都有 F1 帮助（有测试检查）。所有文本都经过 `tr()` 并有翻译。键盘上的每个操作也都能在手柄上完成。

更多细节见 [docs/arquitectura.md](docs/arquitectura.md)，设计取舍见 [docs/decisiones.md](docs/decisiones.md)。

## 测试与验证

所有工具都无需窗口和声音即可运行。在项目文件夹中用 `.venv\Scripts\python.exe` 执行。

| 工具 | 检查内容 |
|---|---|
| `pytest pruebas` | 近 600 项测试：核心、世界、模拟、AI、网络、音频、界面、模组、声音和学习 |
| `herramientas\jugar_automatico.py --todo` | 加速游玩全部战役、任务、地图和战役（设置 `FRENTE_TODOS_LOS_MODS=1` 时也含模组），记录异常和错误 |
| `herramientas\recorrer_pantallas.py [--idioma en]` | 机器人进入所有屏幕并更改所有选项 |
| `herramientas\resolver_tutoriales.py` | 机器人按真实条件完成十二个教程 |
| `herramientas\probar_generadores.py` | 生成 30 张地图和 15 个任务，并检查可玩性 |
| `herramientas\probar_red.py [--voz --exe ...]` | 专用服务器加四个客户端、重连、垃圾消息和语音聊天 |
| `herramientas\vigilar_voz.py` | 游玩教程、战役、任务、战役和模组，测试信标，并在读屏反复播报时报警 |
| `herramientas\medir_volumen.py [--escena] [--comparar]` | 用 OpenAL 静音计算一局或固定场景的真实响度（LUFS，ITU-R BS.1770） |
| `herramientas\verificar_docs.py` | 文档中的链接、锚点和按键 |
| `herramientas\i18n.py comprobar --idioma en` | 未翻译文本和错位占位符 |
| `herramientas\generar_sonidos.py --comprobar` | 声音目录中不缺任何声音 |

编译时会再次运行测试，并以自检模式启动编译后的游戏，检查启动时间、签名、音频引擎以及声音是否齐全。

## 内容工具

- `herramientas\datos_segunda_guerra.py` 和 `datos_vietnam.py`：军队、武器、载具和声音键。
- `herramientas\datos_polonia.py`：三支波兰军队和 1939—1940 年的德军。它只添加自己的内容；如果重新运行 `datos_segunda_guerra.py`，之后需要再运行它。
- `herramientas\datos_china.py`：两支中国军队和 1937—1938 年的日军，规则与 `datos_polonia.py` 相同。
- `herramientas\datos_usmc_vietnam.py`：越南的海军陆战队（1967年4月前使用M14）、其载具，以及1970年起配30发弹匣的XM177。
- `herramientas\datos_apellidos.py`：各军队（包括模组中的军队）士兵的姓氏。运行 `datos_segunda_guerra.py` 之后，依次运行 `datos_polonia.py`、`datos_china.py`、`datos_usmc_vietnam.py` 和本工具。
- `herramientas\datos_fisica.py`：真实物理的数据（武器的初速、弹道系数和穿深；载具的质量和分面装甲）。可以按需多次运行；运行任何军队的 `datos_*.py` 之后都要再运行一次。加 `--comprobar` 时只报告是否缺少内容。
- `herramientas\crear_mapas_historicos.py`：89 场历史战役的地图。
- `herramientas\crear_campanas.py [id] [--mod carpeta]`：根据 `herramientas\historia` 中的剧本生成战役（见 [docs/guia_guion_campanas.md](docs/guia_guion_campanas.md)）。
- `herramientas\crear_perfiles.py`：玩家档案。
- `herramientas\generar_voces.py --motor <modelo> --idioma es,en [--solo claves] [--narrador] [--mod carpeta]`：录制语音与旁白。
- `herramientas\generar_musica.py`、`generar_sonidos.py`、`coser_bucle.py`：音乐、合成声音和循环。
- `herramientas\crear_hrtf.py` 和 `convertir_sofa.py`：自制 HRTF 档案和 SOFA 数据库转换。
- `herramientas\sonidos_realismo.py`：目录中真实感声音的键（子弹、跳弹、弹壳、碎石、动物、雨……），每个都有后备声音。只添加自己的内容。
- `herramientas\sonidos_cc0\`：真实录音流水线。只在 Freesound 搜索 CC0 并核对许可，然后按配方裁剪和归一化，写入制作人员并验证。最后一步 `una_toma_por_arma.py` 让每件武器只保留同一次录音的片段。见其 `LEEME_PROYECTO.txt`。
- `herramientas\generar_teclas.py`：根据按键注册表重新生成 `data\docs\teclas.html`。

## 受保护数据与编辑器

在源码中，数据是可读的 `.json`。编译时，`data` 下所有 `.json` 都会转换为 `.fsd`：压缩、加密并签名，以免有人误改，并能检测损坏文件。若残留任何 `.json`，编译会失败。游戏两种格式都能读取。

内容编辑器可打开、验证并保存这两种格式。它提供模板、撤销与重做、搜索、地图与任务测试，以及声音包管理。

## 翻译

源码中的文本是西班牙语，放在 `tr()` 中，通过 `data/idiomas/<代码>/textos.json` 的目录翻译。某种语言缺失的文本会显示英语（如果英语也没有，则显示西班牙语），因此未完成的翻译不会破坏任何东西。

- `herramientas\i18n.py extraer --idioma xx` 把新文本加入目录。
- `herramientas\i18n.py comprobar --idioma xx` 检查缺失内容。

语音按语言生成。完整指南：[docs/traducir_zh.md](docs/traducir_zh.md)。

## 编译与发布版本

1. 提升 `juego/__init__.py` 中的 `VERSION`，并在 `CHANGELOG.md`、`data/docs/novedades.html` 和 `herramientas/novedades.txt` 中记录改动。
2. 运行 `compilar.bat`。生成 `dist\FrenteSonoro`（便携版）、`dist\FrenteSonoro-x.y.z.zip` 和 `dist\version.json`；若存在私钥 `herramientas\claves\firma_ed25519.key`，还会签名。
3. 运行 `publicar.bat`。它会核对版本、签名和 SHA-256，并把 ZIP 与清单复制到游戏服务器，也就是默认更新源。
4. 在 GitHub 上创建标签 `vx.y.z` 的版本，并附上 **两个文件**：`FrenteSonoro-x.y.z.zip` 和 `version.json`。更新器会从与清单相同的地址下载 ZIP。

私钥只保存在 `herramientas\claves`，绝不提交到仓库。公钥在 `juego/servicios/actualizador.py` 的 `CLAVES_PUBLICAS_ED25519` 中。若仓库改名，只需修改 `juego/__init__.py` 中的 `REPOSITORIO_GITHUB`。

### 老处理器：两个 numpy

官方 numpy（2.4 起）要求处理器支持 x86-64-v2 指令集（SSE4.2、SSSE3、POPCNT 等）。在更老的处理器上加载它，Windows 会以代码 0xC000001D 关闭程序。Python 3.15 没有低于该要求的 numpy 轮子，因此编译版内置两个：

- `lib\numpy`：PyPI 官方版，用于现代处理器。
- `lib_antiguo\numpy`：同一版本，用 `-Dcpu-baseline=none` 编译且不含 BLAS。处理器支持现代指令时仍会使用，因为它在启动时选择。

`juego/nucleo/procesador.py` 在导入 numpy 前向 Windows 查询可用指令（`IsProcessorFeaturePresent`），并把对应文件夹放到前面。若所选版本加载失败，会尝试另一个；若都失败，游戏会大声说明并正常退出。环境变量 `FRENTESONORO_NUMPY=antigua`（或 `oficial`）可强制指定，便于测试。

老处理器轮子放在 `terceros/numpy_antiguo`，可直接使用：`compilar.bat` 通过 `herramientas/poner_numpy_antiguo.py` 把它放进编译产物，并用它启动编译后的游戏。只有 numpy 或 Python 版本变化时才需重建，使用 `herramientas\compilar_numpy_antiguo.bat`，需要带 C++ 工具的 Visual Studio。这与《布拉沃港》使用的是同一套机制。

## 参与贡献

请阅读 [CONTRIBUTING_zh.md](CONTRIBUTING_zh.md)。我们真心感谢附带代码的贡献；由人工智能生成、又没有附带代码的请求会被关闭（原因见 CONTRIBUTING）。三条基本规则：

- 所有新内容都必须能在不看屏幕的情况下使用，带 F1 帮助，并已翻译；
- 测试必须通过；
- 新增内容必须使用与项目非商业用途兼容的许可。

## 技术文档

- [架构](docs/arquitectura.md) · [决策记录](docs/decisiones.md) · [需求矩阵](docs/requisitos.md) · [连续性：状态与后续任务](docs/continuidad.md)
- [网络与协议](docs/red.md) · [网络与社区](docs/red_y_comunidad.md)
- [地图与任务格式](docs/mapas_y_misiones.md) · [战役剧本](docs/guia_guion_campanas.md)
- [声音包、音乐与语音](docs/packs_zh.md) · [如何制作模组](docs/mods_zh.md) · [翻译](docs/traducir_zh.md)
- [玩家测试指南](docs/guia_pruebas_con_jugadores.md)
- [CHANGELOG_zh.md](CHANGELOG_zh.md)（中文变更日志） · [CHANGELOG.md](CHANGELOG.md)（西班牙语原文） · [LICENCIAS.md](LICENCIAS.md)

---

## 制作人员

- 设计、程序与指导：Héctor J. Benítez Corredera。
- 真实录音：Freesound，CC0 或公有领域许可。每个文件的作者与来源见各声音包的 `CREDITOS.md`。
- 合成回退声音：使用同作者的扩展声音生成器进行物理建模（MIT）。
- 内置音乐：根据项目提示词（`adjuntos/musica/PROMPTS_MUSICA.md`）用 Google Flow Music（Lyria 模型）生成，并用 `herramientas/importar_musica.py` 处理。早期按程序生成的版本可用 `herramientas/generar_musica.py` 重现。
- 语音：Gradium 的 Phonon 40m multilingual 模型（CC BY-NC 4.0，非商业使用）。
- 简体中文翻译：gxmygm-stack（社区）。英文翻译协助：sandon（audiogames.net 论坛）。波兰士兵的构想与历史资料：MichalBrajer123。中国军队的构想：piano777wzy。
- 实测 HRTF：约克大学 SADIE II 数据库（Apache 2.0）。
- 在真实地点录制的回声（脉冲响应）：四个来自约克大学音频实验室的 OpenAIR（CC BY 4.0，www.openairlib.net），一个来自 Freesound（CC0）。作者和修改见 `data/sonidos/ir/CREDITOS.md`。
- 3D 音频：OpenAL Soft。窗口与输入：pygame-ce 和 SDL。编辑器：wxPython。

完整组件与许可列表见 [LICENCIAS.md](LICENCIAS.md)。

联系：Mastodon <https://comunidad.nvda.es/@HXeBoLaX> · 问题反馈 <https://github.com/hxebolax/FrenteSonoro/issues>

## 支持项目

如果你喜欢《声临前线》并愿意支持它的开发，可以请我喝杯咖啡：<https://www.paypal.com/paypalme/hjbcdonaciones>。

## 许可

Copyright © 2026 Héctor J. Benítez Corredera 及《声临前线》的贡献者。

你可以在非商业目的下使用、复制、修改和分发《声临前线》及其修改版，但必须注明项目《声临前线》及其作者。不得出售或用于商业目的。

- 代码：PolyForm Noncommercial 1.0.0（[LICENSE](LICENSE)）。
- 自有内容（数据、地图、战役、文本、文档、音乐与生成声音）：Creative Commons 署名-非商业性使用-相同方式共享 4.0（[LICENCIA_CONTENIDOS.txt](LICENCIA_CONTENIDOS.txt)）。
- 1.3.1 及更早版本的代码以 GPL-3.0 发布。

本软件不提供任何担保。第三方组件、声音、音乐和语音各有自己的许可，收录于 [LICENCIAS.md](LICENCIAS.md)。

## 贡献者

《声临前线》的成长离不开游玩、测试和参与贡献的每一个人。衷心感谢在 GitHub 上做出贡献的各位：

| 贡献者 | 贡献 |
|---|---|
| [gxmygm-stack](https://github.com/gxmygm-stack) | 完整的简体中文翻译：界面、22 个战役、10 个模组和 7 本手册，以及后续修正（拉取请求 2、3、6、7、8 和 9）。 |
| [MichalBrajer123](https://github.com/MichalBrajer123) | 提议加入波兰士兵和波兰战役，并提供了相关历史（问题 4），以及 1.4.11 的波兰战役；普通士兵任务（问题 18）和能听到阵亡者装备（问题 19）。正在准备波兰语语音。 |
| [piano777wzy](https://github.com/piano777wzy) | 提议加入中国军队和真实物理，两者都在 1.4.8 中实现（问题 5）。 |
| [jcandler1991](https://github.com/jcandler1991) | 提出希望游戏有英文版（问题 1），由此开始了完整的翻译。 |
| [ebram212131](https://github.com/ebram212131) | 报告了自动驾驶、教程、按键名称以及每次整包下载的更新问题（问题 17），并提议版本间补丁。 |

还要感谢论坛里的朋友：audiogames.net 的 sandon 完善了英文目录；Def-Leppard 提供了想法和问题反馈；tyrion-lannister 提出了潜艇、战俘、真实维修等想法和大量反馈；miguelo、jere25 以及每个版本都来测试的其他朋友；以及西班牙语和英语论坛中所有告诉我们哪里出错、还缺什么的人。

想参与贡献？请阅读 [CONTRIBUTING_zh.md](CONTRIBUTING_zh.md)。
