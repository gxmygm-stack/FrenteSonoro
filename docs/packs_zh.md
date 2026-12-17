# 音效包、音乐与语音（开发）

本文说明游戏如何加载音效、音乐和语音，以及默认内容如何生成。玩家指南见 `data/docs/packs.html`。

## 音效

### 目录

`data/sonidos/catalogo.json`（编译版中为 `catalogo.fsd`）有一个 `_info` 和一个 `sonidos` 列表。每条：

- `clave`：音效及其文件的名字（`disparo_fusil` 是 `data/sonidos/serie/disparo_fusil.ogg`）。
- `categoria`：混音总线：`efectos`、`vehiculos`、`ambiente`、`navegacion` 或 `interfaz`。各总线音量在选项中设置。
- `grupo`：在“学习音效”中出现的组（武器、爆炸、命中、身体与移动、载具、环境、对局、定向（固定信号）和菜单）。
- `bucle`：是否循环（发动机、环境、心跳）。
- `descripcion`：一句话说明含义。在“学习音效”中朗读，并会翻译。
- `sintetico`：游戏生成的定向信号为 true。它们没有文件，音效包也不改变它们。
- `receta` 和 `params`：`herramientas/generar_sonidos.py` 用来创建默认文件的配方（见下）。
- `variantes`：有多少条（`clave__2.ogg`、`clave__3.ogg`……）。
- `respaldo`（1.3.0）：该文件缺失时使用的另一键（例如 `disparo_mg42` 的备用键是 `disparo_ametralladora_pesada`）。沿备用链最多查找五个键，不重复。
- `opcional`（1.3.0）：为 true 且没有任何文件时，什么都不播。不会合成替代音（用于可选语音和喊声）。

1.3.0版：282条；20条合成，262条可被音效包替换。新增的是各军队的历史武器和载具（枪声、装填、发动机、加兰德的“叮”、斯图卡警笛）、喷火器、迫击炮、霰弹枪、定向地雷和陷阱、凝固汽油、直升机、喷气机、隧道、各军队喊声以及雪地、泥地和瓦砾脚步声。模组可用自己的 `sonidos/catalogo.json` 添加更多。

1.2.0版：174条；20条合成，154条可被替换。1.1.0增加了真实感：`casquillo`、`cerrojo`、`rebote`、`disparo_lejano`、`explosion_lejana`、`metralla`、`motor_arranque`、`avion_pasada`、`sirena_antiaerea` 和 `respiracion`。1.2.0的是潜行与天气：`cuchillo_tajo`、`cuchillo_golpe`、`disparo_silenciado`、`disparo_carabina`、`carga_colocar`、`carga_tic`（装药提示音，在定向总线播放）、`explosion_carga`、`alarma_enemiga`、`papeles`、`amb_lluvia`、`amb_noche`（蟋蟀）和 `trueno`。

### 游戏如何使用

`juego/interfaz/audio_mundo.py` 决定播放什么：

- 声速：60米外的他人枪声、爆炸和破坏会排队，在 `距离 / 343` 秒后播放（队列最多200）。`bala_pasa` 事件不延迟，所以近处弹啸先于远处枪响到达。
- 距离：轻武器在350米外使用 `disparo_lejano`；炮击或炸弹在1200米外、爆炸在900米外使用 `explosion_lejana`。
- 子弹在40米内播放 `casquillo`，栓动或精确步枪还播放 `cerrojo`。石头、金属或混凝土命中有时加 `rebote`。70米内爆炸加 `metralla`。
- 有人坐上静止载具驾驶座时 `motor_arranque`；飞机以超过35米/秒在140米内经过并开始远离时 `avion_pasada`；敌方飞机距基地550米内且你在基地400米内时循环 `sirena_antiaerea`；奔跑约7秒后循环 `respiracion`。

### 加载顺序

`juego/audio/sonidos.py`（`Banco`）为每个键加载：

1. 如果是 `sintetico`，用固定种子生成。永不改变。
2. 遍历键链（键及其备用键）。对每个键按顺序：所选音效包的文件（`audio.pack_sonidos`；`.ogg`、`.wav`、`.flac` 或 `.mp3`，及其 `__N` 条），没有则找启用模组的 `sonidos` 文件夹（列表中最后一个模组优先）。这样模组的新音效胜过包的备用音，真实录音包也会先用自己的备用音，而不是混入合成音。
3. 如果包和模组都没有链中的任何内容，在 `data/sonidos/serie` 中按同一链查找。若使用了备用音，记录在 `prestados`。
4. 如果仍没有：条目为 `opcional` 时不播；否则合成一个简单替代音并写入日志，游戏绝不会静音。

模组也可在 `data/mods/<id>/packs/<pack>/` 带完整音效包：它们与 `data/sonidos/packs` 的包一起出现在选项列表中。示例模组“时代之声”带 `archivo_1940` 包（把真实录音滤成四十年代新闻片）。

从 1.4.8 起，在选项中切换音效包、均衡或其强度（以及使用立体声引擎时每只耳朵的高频）时，音效库在后台重新加载（`Banco.recargar`）：工作线程负责读取、解码和均衡，主线程一点点安装各个键，每个键连同它的所有录音一次替换。语音会在开始时、超过一秒时每 25%、以及完成时提示。正在播放的循环会继续使用原来的缓冲区，直到重新开始。每段射击录音必须只有一发射击：游戏每发射击播放一段录音，按武器的射速播放。

### 音效包格式

`data/sonidos/packs/<文件夹>/pack.json`（或受保护的 `pack.fsd`；游戏两者都读），含 `nombre`、`autor`、`version`、`descripcion` 和 `licencia`，以及以键名命名的音效文件。包 id 是文件夹名。示例包（`data/sonidos/packs/ejemplo`）为 CC0，可作模板。

1.3.0起，出厂包是“真实录音（CC0）”，`data/sonidos/packs/real_cc0`（`audio.pack_sonidos` 默认为 `real_cc0`；`serie` 是生成音效）。使用 `serie` 包的玩家在打开1.3.0时会被切换一次；`audio.pack_revisado_13` 标记防止重复，因此再次选择 `serie` 会保留。1.2.0中有360条真实录音（来自 Freesound，CC0 或公有领域），覆盖154个可替换音效，常用音效和二战武器、载具、飞机有3到5条（若有 CC0 录音）。其文件夹的 `CREDITOS.md` 为每个文件列出键、原题、作者、页面、许可和所做改动（裁剪、单声道、归一化）。它像其他包一样工作，不改变定向信号。

内容编辑器可创建音效包（菜单“新建 → 音效包”），并有窗口查看包中的键、试听、添加、替换、添加变体或删除文件。

技术建议：所有3D音效（除 `ambiente` 外）用单声道，44.1 kHz，循环无接缝，开头无静音，留足音量余量。

### 生成默认音效

`herramientas/generar_sonidos.py` 使用扩展音效生成器（独立程序，MIT 许可），根据每条目的 `receta` 和 `params` 写出 `data/sonidos/serie/<键>.ogg`：

- 配方可以是文本（生成器目录的标识符或自由描述），或带物理模型及参数的对象 `{"familia": ..., "params": {...}}`。
- `params` 是生成参数（时长、距离、环境、强度、音调、大小、LUFS……）。
- 工具对循环条目设 `bucle=True`，除环境外都用单声道，除非 `params` 另有说明。额外条使用 `variacion=1, 2...`；一切确定性。

用法，使用生成器的 Python：

```
<生成器的 python> herramientas\generar_sonidos.py --generador <生成器文件夹> [--solo a,b] [--forzar]
```

文件夹也可放在 `GENERADOR_SONIDOS` 环境变量中。加 `--comprobar` 不生成：检查每个键都有文件并符合规则（单声道、循环无接缝、时长和峰值）。

添加新音效：在目录中加条目，生成文件，在代码中用其键，并运行 `herramientas\i18n.py extraer` 收集描述。

## 音乐

`juego/audio/musica.py` 用 `pygame.mixer.music` 播放音乐，独立于3D引擎，不占用 OpenAL 源。

- 情形：`menu`、`carga`、`briefing`、`entrenamiento`、`combate_calma`、`combate_tension`、`combate_intenso`、`aire`、`mar`、`victoria`、`derrota`、`creditos`、`generador` 和 `sigilo`。各是 `data/musica` 的一个文件夹。
- 按时代的音乐（1.3.0）：在其他时代的对局中（`Musica.era`，由 `partida.iniciar_local` 根据军队设置；例如 `vietnam`），如果存在 `<情形>_<时代>` 文件夹且有曲目，就播放它们。默认带 `aire_vietnam`、`briefing_vietnam`、`combate_calma_vietnam`、`combate_tension_vietnam`、`combate_intenso_vietnam`、`derrota_vietnam`、`sigilo_vietnam` 和 `victoria_vietnam`。对局外，时代恢复为空。
- 模组：`data/mods/<id>/musica/<情形>` 的曲目加入默认音乐；如果模组写 `"musica": "sustituir"` 且该情形有曲目，则只播放模组的。
- 切换情形时从文件夹随机选一个文件（`.ogg`、`.mp3`、`.wav` 或 `.flac`），淡出0.9秒、淡入1.5秒。除 `victoria` 和 `derrota` 外都循环。
- 战斗情形之间的切换会合并：最多每8秒一次。
- 每个界面在 `musica` 属性中声明情形。对局中 `PantallaJuego._musica_dinamica` 根据上下文（飞机、船）和近战（120米内发现敌人及距上次战斗时间）选择。
- 空文件夹表示该情形静音。

`herramientas/generar_musica.py` 不用录音或 AI 模型，直接作曲并合成默认音乐：带速度、调性、进行和合成乐器层的乐曲，共同主主题，无接缝循环，逐曲调整响度。它是确定性的（按曲名种子）。选项：`--solo`、`--forzar`、`--lista`、`--partituras` 和 `--mod`。1.3.0起也写成 JSON 总谱（`pieza_json` 函数）：新的默认总谱在 `herramientas/musica/partituras`，模组在 `<mod>/musica/partituras`；用 `--mod <文件夹>` 生成到 `<mod>/musica/<情形>`。`adjuntos/musica/PROMPTS_MUSICA.html`（由 `herramientas/prompts_musica_html.py` 创建）有外部生成器提示词，每条带“复制”按钮。`adjuntos/musica/PROMPTS_MUSICA.md` 有用外部生成器创作音乐的说明。

## 语音

`juego/audio/voces.py` 在启动时加载录音。

- `data/voces/frases.json`（编译版中为 `frases.fsd`）：`voces`（七套语音，含阵营、性别、描述及各语言的引擎语音）和 `frases`（键、各语言文本和组）。1.0.0版有45句：无线电、命令、喊声和指挥。
- 录音：`data/voces/<语言>/<声音>/<键>.ogg`（或 `.wav`、`.flac`）。游戏语言没有文件夹时使用 `es`。
- 语音套：`aliado_1` 到 `aliado_3`、`eje_1` 到 `eje_3` 和 `mando`。每个士兵按编号始终使用同一声音（`Voces.voz_de`）。
- 每条录音在引擎中注册两次：原样（`voz/<声音>/<键>`，用于喊叫者的3D喊声）和带电台效果（`radio/<声音>/<键>`：300到3000 Hz 带通、轻饱和和电流杂音），加载时计算。
- `Voces.decir` 返回录音时长，不存在则返回0；此时调用方用读屏软件朗读。对局界面在播放指挥录音时延迟读屏语音。

`herramientas/generar_voces.py` 通过 `ptts` 包用 Gradium 的 Phonon 40m multilingual 模型生成录音（如果电脑上 Phonon 不可用或指定 `--sapi`，则用 SAPI 5）。写出24 kHz 单声道 OGG，无静音，峰值约 −3 dBFS，并在 `data/voces/<语言>/generado.json` 记录所用引擎、声音及每个文件的指纹。不重做未变化的内容，绝不覆盖手动放入的 `.wav`。选项：`--motor`、`--idioma`、`--solo`、`--forzar`、`--sapi`、`--comprobar`、`--salida`、`--hilos`、`--narrador`、`--campanas` 和 `--mod`（`<mod>/voces/frases.json` 的句子、`<mod>/campanas` 的战役，输出到 `<mod>/voces`）。模型不随游戏分发。

许可：Phonon 语音为 CC BY-NC 4.0（非商业，注明 Gradium）。见 `data/voces/CREDITOS.md` 和 `LICENCIAS.md`。

## 战役旁白

战役旁白放在 `data/voces/<语言>/narrador/`，命名为 `<战役>_prologo`、`<战役>_epilogo`、`<战役>_<n>_inicio` 和 `<战役>_<n>_fin`。用 `generar_voces.py --narrador` 生成（模组战役加 `--mod`）。没有录音时由游戏语音朗读文本。1.3.0中有三个原版战役和“铜色天空”（`vn_eeuu`）的西班牙语录音；其他战役目前由语音朗读。模组的旁白放在 `<mod>/voces/<语言>/narrador/`。

句子目录（`frases.json`）在1.3.0中有64句：20句无线电、22句喊声、12句指挥和10句命令。模组在 `voces/frases.json` 中添加自己的句子。
