# 如何制作《声音前线》模组

模组扩展游戏而不改动任何默认内容：把文件夹复制到 `data/mods/`，打开游戏后它出现在主菜单的**模组**中，可以在那里启用、停用并阅读说明。改动在重新打开游戏后生效。

所有可编辑内容都是 JSON 或声音文件：武器、兵种、载具、军队、人工智能、地图、任务、战役、音效目录、音乐总谱、语音句子和翻译。逻辑（直升机怎么飞、凝固汽油怎么燃烧）在游戏代码中，所有模组共用。

随游戏提供的十个示例模组在 `data/mods/`：打开看看它们是怎么做的。

## 模组文件夹

    data/mods/mi_mod/
        mod.json                 名片（必需）
        LEEME.txt                模组菜单中读到的内容：带来什么、怎么做
        datos/                   armas.json、clases.json、vehiculos.json、naciones.json、ia.json，以及1.4.0起的
                                 comandante.json、clima.json、logistica.json、progresion.json、eventos.json、
                                 glosario.json、reglas.json 和 retos.json
        operaciones/             连锁行动（1.4.0）
        mapas/                   地图名片
        misiones/                独立任务
        fuentes/campanas*.json   战役剧本（你写的部分）
        campanas/                构建好的战役（工具创建）
        sonidos/                 catalogo.json 和 <键>.ogg 文件
        packs/<id>/              完整音效包（可选）
        musica/partituras/       音乐的 JSON 总谱
        musica/<情形>/           曲目（工具创建或你自己放入）
        voces/frases.json        新句子
        voces/<语言>/<声音>/     录音（工具创建或你自己录制）
        voces/<语言>/narrador/   其战役的旁白
        idiomas/<代码>/textos.json   模组文本的翻译

只有 `mod.json` 必需；其余按模组需要。

## 名片：mod.json

    {
     "id": "mi_mod",
     "nombre": "Mi mod",
     "autor": "Tu nombre",
     "version": "1.0",
     "descripcion": "Una frase que se oye en el menú Mods.",
     "licencia": "CC BY 4.0",
     "activo_por_defecto": true,
     "requiere_version": "1.4.0",
     "musica": "sumar"
    }

- `id`：不能有空格和重音符号；也是文件夹名。
- `activo_por_defecto`：为 `false` 时，玩家必须在模组菜单中启用。
- `musica`：`sumar`（模组曲目加入默认音乐）或 `sustituir`（在其提供曲目的情形中只播放模组音乐）。

## 游戏数据（datos 文件夹）

每个文件的形式与 `data/datos/` 中的默认文件相同，并**按标识符**叠加：

- 新标识符添加一种武器、兵种、载具或军队。
- 已存在的标识符只改你写的字段（例如 `{"m1_garand": {"daño": 55}}`）。
- 在 `naciones.json` 中，现有军队的 `armas` 和 `vehiculos` 表也会合并：可以给美国加一种载具，而不必重写其余内容。

### 武器

最简单是从相似武器出发。字段在 `data/datos/armas.json` 的 `_info` 中说明。新历史武器的关键：

- `base`：通用类别（fusil、carabina、subfusil、ametralladora、ametralladora_apoyo、precision、pistola、pistola_silenciada、escopeta、antitanque、granada、mortero、lanzallamas、lanzagranadas、mina、claymore、trampa……）。游戏、机器人和音效靠它识别。
- `modo`：bala、proyectil、lanzar、colocar、carga、herramienta、observar、cuerpo、llama 或 mortero。
- `nacion`：所属军队（信息性）。
- `sonido`、`sonido_recarga`、`sonido_explosion`、`sonido_vacio`：音效目录键。
- 特殊字段：`perdigones`（霰弹枪）、`emplazada`（只有蹲下或卧倒才精准的机枪）、`silenciada`、`ruido`（枪声能传多少米）、`napalm`（{"radio", "duracion", "daño"}）、`antipersona`、`direccional`、`activacion` 和 `sin_explosion`（地雷与陷阱）。

### 载具

相同：从通用载具出发（`base`：jeep、blindado、tanque、caza、bombardero、lancha、destructor、antiaereo、artilleria、ametralladora_fija、helicoptero……）。关键字段：`vida`、`blindaje`（0、1、2）、`velocidad_max`、`giro`、`motor`（音效键）、`asientos`（含 `armas`、`torreta`、`protegido`、`indirecto`）、`punto_aparicion`，飞机还有 `sirena`（俯冲时声音）。直升机带 `"categoria": "aire", "locomocion": "helicoptero"`。

### 军队（naciones.json）

    "finlandia": {
     "nombre": "Finlandia", "ejercito": "Ejército finlandés", "gentilicio": "finlandeses", "era": "segunda_guerra",
     "descripcion": "...", "grito": "clamor_finlandia",
     "armas": {"fusil": ["m39"], "subfusil": ["suomi_kp31"], "lanzallamas": []},
     "vehiculos": {"tanque": "t26_capturado", "caza": "fokker_d21", "helicoptero": null}
    }

- `copia`：作为起点的另一军队 id；只需写变化（其 `armas` 和 `vehiculos` 表与原军队合并）。
- `armas`：通用类别 -> 军队武器列表；第一项是默认，其余在出生时选择。空列表表示该军队没有这种武器。
- `vehiculos`：地图通用载具 -> 军队载具。`null`：没有该载具（不放置）。
- `era`：`segunda_guerra`、`vietnam` 或你创造的新时代（例如 `corea`）；新时代以其标识符出现在快速对局中。
- `tuneles`：该军队出现时使用的隐藏隧道入口数量。
- `grito`：可选音效键，该军队小组在战斗中喊叫时播放。

### 智能（ia.json）

在 `doctrina` 中加入你的军队战术（看 `data/datos/ia.json` 的默认值：攻击性、谨慎、包抄、手榴弹、士气、撤退阈值、万岁冲锋、伏击、机枪使用……）。也可以修改难度等级。

### 兵种

`clases.json` 用**通用**武器定义每个兵种的槽位：每支军队把它们换成自己的武器。模组的新兵种在菜单中排在默认兵种之后。用 `"naciones": ["finlandia"]` 只允许这些军队选择（例如带 `"velocidad": 1.25` 的滑雪兵）。


## 地图

地图名片很短：生成器构建地形。复制 `data/mapas/h_*.json` 中的一个，修改：

- `id`、`nombre`、`descripcion`、`orden`（模组最好从300起）、`guerra`、`historico`（true 可出现在历史战役）。
- `bioma`：campo、desierto、costa、islas 或 puerto（地形和水的形状）。
- `paisaje`：nieve、ruinas、selva、volcan、bocage、estepa、montana、tropical 或 vacío（植被、地面和声音）。
- `tamano`（500到4000米）、`relieve`、`vegetacion`、`num_pueblos`、`semilla`。
- `nombres_banderas` 配 `orden_banderas: true`：按顺序的地点，从第一方基地到第二方基地。
- `nombres_pueblos`、`nombre_volcan`（主山）。
- `equipos`：{"A": {"nombre", "nacion", "vehiculos": {...变化...}, "tuneles": n}, "B": {...}}。
- `helicopteros`：true 在基地放直升机坪；`aviacion`、`armada`、`blindados`。
- `portaaviones`：false 使海岸和岛屿地形中的第一方不从航母、而从陆地开始（例如被伞兵占领的岛屿）。

- `pasos`：按地面改变脚步声，例如 `{"nieve": "paso_hielo"}`（地面：hierba、tierra、arena、roca、piedra、agua、madera、metal、hormigon、nieve、barro、escombros）。
- `ambiente`：地图的整体环境声；播放音效 `amb_<ambiente>`（例如 `"ambiente": "geiseres"`，模组目录中有 `amb_geiseres`）。

在游戏中用历史战役或快速对局测试。

## 任务与战役

独立任务用游戏的任务生成器（创建）制作，从 `data/misiones_usuario` 复制到模组的 `misiones` 文件夹。

战役以剧本形式写在 `fuentes/campanas_<任意名>.json`，遵循 `docs/guia_guion_campanas.md`（西英文本、叙述、人物、任务模板），用以下命令构建：

    .venv\Scripts\python.exe herramientas\crear_campanas.py --mod data\mods\mi_mod

即使模组在菜单中停用也能工作。剧本中每个任务可带 `nombres_objetivos`：按顺序列出每个目标名称（例如“飞马桥”），替代生成器给出的名称。

## 音效

1. 在 `sonidos/catalogo.json` 写入新键，格式同 `data/sonidos/catalogo.json`：

        {"sonidos": [{"clave": "disparo_suomi", "categoria": "efectos", "grupo": "Armas", "bucle": false,
          "descripcion": "Ráfaga del Suomi.", "receta": "disparo_subfusil", "params": {"duracion": 0.4, "lufs": -15, "tono": 0.2},
          "variantes": 3, "respaldo": "disparo_subfusil"}]}

   `respaldo` 是文件缺失时使用的音效。`opcional: true` 使文件缺失时什么都不播。
2. 把 `<键>.ogg`（以及 `<键>__2.ogg`……）放入 `sonidos/`：你自己的录音、自由许可录音，或用扩展音效生成器生成：

        <生成器的 python> herramientas\generar_sonidos.py --generador <生成器文件夹> --catalogo data\mods\mi_mod\sonidos\catalogo.json --salida data\mods\mi_mod\sonidos

3. 如果还有真实录音，按同名放入 `packs/real_cc0/`（`<键>.ogg`、`<键>__2.ogg`……），并写 `CREDITOS.md`，注明每个文件的作者、页面、许可和改动。不需要 `pack.json`：该文件夹不是新音效包，而是模组对默认“真实录音（CC0）”包的补充。选择该包时播放录音；选择“生成音效”包时播放 `sonidos/` 中的合成音。其他音效包同理：`packs/<包 id>/` 放模组的键。
   十个示例模组都这样做：所有录音来自 Freesound，许可 CC0，每个都在 `packs/real_cc0/CREDITOS.md` 中列出署名。

每个音效的查找顺序：所选包中的精确键，然后模组提供的该包版本（`packs/<id>/`），然后模组音效；若没有，按同一顺序找 `respaldo`；最后是默认音效。这样模组的新音效即使包里有其备用音也能播放，真实包中播放录音而非合成音，真实录音包也绝不会在已有相似音时混入合成音。



## 音乐

音乐写成 JSON 总谱，放在 `musica/partituras/*.json`（看 `herramientas/generar_musica.py` 的 `pieza_json` 函数和示例模组的总谱），用以下命令生成：

    .venv\Scripts\python.exe herramientas\generar_musica.py --mod data\mods\mi_mod

曲目进入 `musica/<情形>/`。情形：menu、carga、briefing、entrenamiento、combate_calma、combate_tension、combate_intenso、aire、mar、victoria、derrota、creditos、generador、sigilo。为某个时代加 `_<时代>`（例如 `combate_intenso_vietnam` 或 `combate_tension_segunda_guerra`）：只在该时代的战斗中播放。第二次世界大战（`_segunda_guerra`）加入默认音乐；其他时代则在其对局中替换默认音乐。也可以直接放入你自己制作的 OGG、MP3、WAV 或 FLAC。

## 语音

- `voces/frases.json`：{"frases": {"键": {"grupo": "radio", "es": "...", "en": "..."}}}（看 `data/voces/frases.json`）。
- 录音放在 `voces/<语言>/<声音>/<键>.ogg`，或生成：

        D:\...\带 Phonon 的 python herramientas\generar_voces.py --motor <模型> --idioma es,en --mod data\mods\mi_mod
        ……同一命令加 --narrador 生成模组战役旁白

## 翻译

模组文本（武器名称、描述、地图、任务）用西班牙语写，译文放在 `idiomas/en/textos.json`：{"textos": {"Texto en español": "Text in English"}}。模组可以带一整种新语言：`idiomas/fr/idioma.json`（{"nombre": "Français"}）和 `idiomas/fr/textos.json`。

## 1.4.0 为模组带来的新内容

十个示例模组已适配1.4.0（每个模组1.1版），每个 `LEEME.txt` 末尾逐文件说明它使用的内容。最完整的是 `gran_guerra`。全部是 JSON，与默认内容合并：不需要重复任何东西。

### 新数据如何合并

模组 `datos` 文件夹中的 `comandante.json`、`clima.json`、`logistica.json`、`eventos.json`、`progresion.json`、`reglas.json`、`glosario.json`、`retos.json` 和 `heridas.json` 与默认内容**深度合并**（`juego/simulacion/datos.py`，`_leer` 和 `_mezclar`）：

- 字典在任意深度按键合并：`{"obras": {"tipos": {"trinchera_gg": {...}}}}` 添加一种工事，保留默认工事和 `obras` 的其余部分。
- 带 `id` 的元素列表（事件、术语表条目、挑战、徽章）按 `id` 合并：新项添加，已存在项修改。
- 模组的其他任何值（数字、文本、没有 `id` 的列表如 `umbrales`）替换默认值。

模组通常同时启用，几乎所有这些会影响所有对局。因此只属于你时代的内容按时代或军队区分（见下），新标识符带模组前缀。

### 指挥官（comandante.json）

    {"por_era": {"primera_guerra": {
        "reconocimiento": {"nombre": "Avión de observación", "descripcion": "...", "retraso": 18,
                           "sonido": "motor_biplano_lineal_gg"},
        "suministros": {"nombre": "Columna de porteadores", "sonido": "paso_barro"}}},
     "por_nacion": {"gg_alemania": {"artilleria": {"arma": "gg_fk96_77"}},
                    "china_corea": {"napalm": null}}}

- `por_era` 修改该时代军队（`naciones.json` 的 `era`）的技能，`por_nacion` 修改某支军队的技能。不要对 `segunda_guerra` 或 `vietnam` 用 `por_era`：会改动默认战斗。用 `por_nacion`。
- 每个改动写在默认技能之上：`nombre`、`descripcion`、`coste`、`recarga`、`retraso`、`duracion`、`proyectiles`、`dispersion`、`radio`、`daño`、`marcar_s`、`suministro`、`tickets`……
- `arma`：爆炸声和伤害使用的武器（`armas.json` 中的武器；如果有 `napalm`，会留下火焰）。
- `sonido`：听到的键（炮兵发射、飞机、补给空投或增援到达）；`sonido_silbido`：来袭炮弹的声音。
- `null` 移除技能。新技能（例如 `napalm`）带 `"como"`：作用（`artilleria`、`humo`、`reconocimiento`、`suministros` 或 `refuerzos`）。机器人指挥官也会使用。
- 玩家在指挥官无线电和提示中听到本方军队的技能名称。

### 天气（clima.json）

    {"estados": {"ventisca_chosin": {"nombre": "ventisca", "como": "nieve", "vista": 0.35, "oido": 0.6,
                                     "barro": 0.05, "frena": 0.4, "aviso": "La ventisca ciega..."}}}

- `como`：听起来像哪种默认状态（despejado、viento、niebla、lluvia、tormenta 或 nieve），并同样掩盖脚步；`vista` 和 `oido` 乘以机器人和玩家的视听觉；`barro` 是每分钟泥；`frena` 是地面载具减速；`aviso` 是到来时说的话。
- 在地图名片中使用（`"clima": {"dinamico": true, "inicial": "nieve", "estados": {"nieve": 3, "ventisca_chosin": 2}}`，数字为各状态权重），也用于行动阶段（`"clima": "ventisca_chosin"`）。
- 用自有标识符（`ventisca_chosin`、`aguacero`、`monzon`、`lluvia_de_ceniza`），避免覆盖其他模组。

### 后勤与工事（logistica.json）

`{"obras": {"tipos": {"trinchera_gg": {"nombre", "coste", "segundos", "radio", "alto", "sonido"}}}}` 添加一种工事（用 `vehiculo` 代替 `radio` 和 `alto` 时，工事是固定武器）。地图名片说明工兵建造哪些：`"tipos_obra": ["trinchera_gg", "alambrada", "nido"]`。

### 地图：区域、秘密和纪念日

- `zonas`：`[{"nombre", "descripcion"}]` 给生成器已经这样称呼的区域（旗帜和村庄）加描述；`[{"nombre", "x", "y", "radio", "ambiente", "descripcion"}]` 是新地点（x、y 为距角的米数）。进入时和按 Shift+L 听到。
- `secretos`：`[{"tipo": "lugar", "cerca": "<旗帜名>", "nombre", "texto"}]`，如果地点不能自动选择（很陡的山顶）可用 `pos`。
- `aniversario`：`"1916-10-24"`。那天该战斗在历史战役中排第一。

### 连锁行动（operaciones 文件夹）

每个行动一个文件，像 `data/operaciones` 中那样：`id`、`orden`（最好从330起，不与其他模组重复）、`nombre`、`guerra`、`descripcion`、`narracion`、`tickets`、`batallones`、`clima_dinamico`、`fases`（2到4个，每个含 `mapa`、`nombre`、`narracion`、`hora`、`clima`，如果行动A方是地图B方则 `invertir: true`）、`refuerzos`、`final_A`、`final_B` 和 `bandos`。每项增援除 `tipo` 和 `nombre` 外可带：`sonido`（到达时听到的键）、`arma`（爆炸）、`alfombra`（true：一线炸弹；false：目标周围落弹）、`impactos`、`duracion_s`、`llegada_s` 和 `tickets`。

### 军衔、事件、术语表、规则和挑战

- `progresion.json`：`{"rangos": {"<军队>": [九个军衔，从低到高]}}`，用该军队的语言。
- `eventos.json`：`{"eventos": [{"id", "nombre": {"es", "en"}, "fecha": "MM-DD", "mapa", "multiplicador"}]}`。
- `glosario.json`：`{"terminos": [{"id", "es": {"termino", "definicion", "ejemplo"}, "en": {"term", "definition", "example"}}]}`。
- `reglas.json`：`{"conjuntos": {"<id>": {"orden", "nombre": {"es", "en"}, "descripcion": {"es", "en"}, ...}}}`；未写的取自 `estandar`。
- `retos.json`：`{"retos": [{"id", "tipo", "nombre": {...}, "descripcion": {...}, ...}]}`，同默认挑战；挑战可使用模组的音效键。

### 翻译

区域、秘密、技能、天气状态、工事和行动的西班牙语文本会走翻译：把英文版放入 `idiomas/en/textos.json`。术语表、事件、规则和挑战本来就用两种语言写。测试 `pruebas/test_mods_140.py` 检查十个示例模组。

## 检查模组

1. 把文件夹复制到 `data/mods/`，打开游戏进入**模组**：应显示启用。
2. 查看日志 `data/logs/sesion.log`：JSON 有错会说明。
3. 在快速对局或历史战役玩地图，在战役中玩战役。
4. 内容编辑器也能打开模组的 JSON。

## 许可

在 `mod.json` 和 `LEEME.txt` 中写明你的模组以及每个非你所有的音效、音乐或语音的许可。用 Phonon 模型生成的语音为 CC BY-NC 4.0（非商业）。
