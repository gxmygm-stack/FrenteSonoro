# 《声临前线》（Frente Sonoro）许可证与制作人员

具有法律效力的是西班牙语原文 LICENCIAS.md 以及各许可证本身的文本；本中文译文仅供参考，如有出入，以它们为准。

本文件列出游戏本身的许可证，以及随游戏分发的每个第三方组件的许可证。也可以在游戏内的“关于”→“许可证与制作人员”中阅读。

## Frente Sonoro

Copyright © 2026 Héctor J. Benítez Corredera.

《声临前线》的代码（juego、editor 和 herramientas 文件夹，以及 main.py、servidor_main.py 和 editor.py 程序）以 PolyForm Noncommercial 1.0.0 许可证分发（全文见 LICENSE 文件）。

项目自有内容（武器、兵种和载具数据，地图文件，任务，战役，目录，文本，文档，由项目生成的音乐和声音，以及由项目计算的 HRTF 头型）以知识共享 署名-非商业性使用-相同方式共享 4.0 国际许可证（CC BY-NC-SA 4.0）分发，见 LICENCIA_CONTENIDOS.txt 文件。

简而言之：可以使用、复制、修改和分享《声临前线》及其修改版本，但始终只能用于非商业目的，并须注明《声临前线》（Frente Sonoro）项目及其作者。不允许出售，也不允许用于商业目的。1.3.1 版及以前的代码以 GPL-3.0 许可证发布；从 1.4.0 版起以上述许可证发布。

下面列出的所有第三方内容都保留各自的许可证。这些许可证都不妨碍以非商业目的分发本游戏：LGPL 库（pygame-ce、libsndfile 和 OpenAL Soft）作为可替换的独立库随附，而 Phonon 语音本身就是非商业的。

## Python

Python 3.15，由 Python Software Foundation 开发。PSF 许可证（Python Software Foundation License）。编译后的游戏包含解释器及其标准库。

## pygame-ce

pygame Community Edition 2.5.8。用于窗口、键盘和备用混音器。GNU LGPL 2.1 版许可证。以未修改的动态链接库形式分发；其源代码位于 https://github.com/pygame-community/pygame-ce。

## SDL

Simple DirectMedia Layer 2，包含在 pygame-ce 中，连同其音频格式库。zlib 许可证。

## NumPy

NumPy 2.5.4。用于地图地形和音频的数值计算。3 条款 BSD 许可证；其中包含的部分组件采用 0BSD、MIT、zlib 和 CC0 许可证。编译后的游戏包含同一版本的两份副本：一份是 PyPI 的官方版本（lib\numpy），另一份是为老电脑编译、对处理器没有特殊要求的版本（lib_antiguo\numpy，来自 terceros\numpy_antiguo），许可证相同。

## soundfile 和 libsndfile

soundfile 0.14.0（3 条款 BSD 许可证）通过 libsndfile 库读写声音文件。libsndfile 随该软件包附带，采用 GNU LGPL 2.1 版许可证。

## accessible_output2

accessible_output2 0.17，由 Christopher Toth 及贡献者开发。通过读屏软件和 Windows 语音输出。MIT 许可证。它使用同一作者的 libloader 和 platform_utils 软件包（MIT 许可证），并包含多种读屏软件的客户端库（例如 NV Access 的 NVDA 控制器客户端，采用 GNU LGPL 2.1 版许可证），每个库都遵循其制造商的条款。

## pywin32

pywin32 312，由 Mark Hammond 及贡献者开发。用于访问 Windows 和 SAPI。PSF 许可证。

## cryptography

cryptography 51.0.1，由 Python Cryptographic Authority 开发。用于验证更新的 Ed25519 签名。Apache 2.0 或 3 条款 BSD 许可证，任选其一。它包含 OpenSSL（Apache 2.0 许可证），并使用 cffi（MIT-0 许可证）和 pycparser（3 条款 BSD 许可证）。

## wxPython

wxPython 4.3.2，配合 wxWidgets 3.3。用于数据编辑器的界面。wxWindows Library Licence 3.1 许可证（LGPL 2.0 或更高版本，附带一项例外，允许分发用它编译的程序）。

## sounddevice

如果编译时已安装 sounddevice（MIT 许可证），则会连同 PortAudio 库（MIT 许可证）一起包含。这是可选组件。

## cx_Freeze

cx_Freeze 8.7.4 用于把程序转换为 Windows 可执行文件。PSF 2.0 许可证（源自 Python 的许可证）。它只在编译时使用；编译后的游戏中保留它的小型启动程序，采用同一许可证。

## OpenAL Soft

OpenAL Soft，由 Chris Robinson 及贡献者开发。用于带 HRTF 的 3D 音频。GNU LGPL 第 2 版许可证（Library General Public License）。随游戏分发的是未经修改的 OpenAL Soft 预编译库 soft_oal.dll，由游戏在运行时加载。许可证文本随库附带：源代码中为 terceros/openal_soft/LICENCIA_OpenAL_Soft.txt，编译后的游戏文件夹中为 LICENCIA_OpenAL_Soft.txt。其源代码位于 https://github.com/kcat/openal-soft，可以用其他兼容版本替换该 DLL。

## SADIE II HRTF

四个 HRTF 头型测自约克大学的 SADIE II 数据库（KU100 和 KEMAR 人工头，以及受试者 H3 和 H4），Copyright 2018 University of York，采用 Apache 2.0 许可证。它们已转换为 OpenAL Soft 格式（64 个采样点的最小相位，左耳为镜像）；所做的修改和原始论文的出处（DOI 10.3390/app8112029）见 data/hrtf/LICENCIA_SADIE_II.txt，其中也附有许可证全文。“声临前线 小头、中头、大头”头型由项目用头部模型计算得出（herramientas/crear_hrtf.py）。

## 声音

内置音效（data/sonidos/serie）是为《声临前线》专门制作的，采用物理建模合成，使用 Héctor J. Benítez Corredera 的扩展声音生成器（Generador de Sonidos Extendidos，MIT 许可证）。其中不含任何第三方录音。它们是本项目的原创作品，与游戏的其余部分以相同条件一起分发。

定向提示音（信标、雷达、接近警告、飞行提示音等）由游戏在启动时自行合成。

示例音效包（data/sonidos/packs/ejemplo）使用同一工具制作，采用 CC0 许可证：可以无条件使用和修改。

## “真实录音（CC0）”音效包

音效包 data/sonidos/packs/real_cc0 包含 360 段取自 Freesound（freesound.org）的真实录音。每段录音的页面上都标明了知识共享 0 许可证（CC0 1.0，公有领域贡献），其中一些来自美国政府的视频，属于公有领域。可以使用、修改和分享，无需征得许可。尽管如此，该文件夹中的 CREDITOS.md 文件仍为每个文件列出了原标题、作者或上传者、页面地址、许可证以及所做的修改（剪裁、转为单声道、标准化和转换为 OGG）。

## 脉冲响应（在真实地点录制的回声）

文件夹 data/sonidos/ir 包含游戏用于卷积混响的五个脉冲响应。该文件夹中的 CREDITOS.md 文件为每个脉冲响应列出了地点、作者、页面、许可证以及所做的修改（转为 48 kHz、去掉开头的静音、尾部最多剪裁到 3 秒以及标准化）。

- ir_iglesia.wav、ir_hormigon.wav、ir_tunel.wav 和 ir_bosque.wav 来自约克大学音频实验室（Audiolab）的开放脉冲响应库 OpenAIR（Open Acoustic Impulse Response Library），采用知识共享署名 4.0 国际许可证（CC BY 4.0），https://creativecommons.org/licenses/by/4.0/。按其页面要求署名：www.openairlib.net；Audiolab, University of York。教堂：St Andrew's Church，作者 Damian T. Murphy。混凝土：R1 Nuclear Reactor Hall（KTH，斯德哥尔摩），作者 Dr. Damian T. Murphy。隧道：Innocent Railway Tunnel（爱丁堡），作者 Andrew Chadwick 和 Simon Shelley。森林：Abies Grandis Forest, Wheldrake Wood（约克），作者 Sinuo Feng、Frank Stevens、Andrew Chadwick 和 Richie Cully。已按上文所述进行修改。
- ir_metal.wav 是 Freesound 上 djericmark 的“Elevator Interior IR”（https://freesound.org/people/djericmark/sounds/724550/），采用知识共享 0 许可证（CC0 1.0）。

## 音乐

内置音乐（data/musica 以及模组中的音乐）：

- 文件名以 `_flow_NN.ogg` 结尾的乐曲，由项目作者使用 Google Flow Music（Google 的 Lyria 模型）根据项目原创的提示词（adjuntos/musica/PROMPTS_MUSICA.md）生成，并用 herramientas/importar_musica.py 为游戏做了处理（剪裁、音量和循环）。根据 Google Flow Music 的条款，Google 不主张对每位用户所创作原创内容的所有权；其使用须遵守 Google 服务条款和生成式 AI 使用限制政策。与项目的其他自有内容一样，这些乐曲以 CC BY-NC-SA 4.0 许可证分发。它们可能带有 Google 为生成的音频添加的、听不见的 SynthID 水印。
- 从 1.4.2 版起，游戏和示例模组（data/mods/<mod>/musica）的全部音乐都属于这一类。此前的乐曲是不使用录音或人工智能模型、通过程序作曲和合成的，可以用 herramientas/generar_musica.py 根据项目和模组的乐谱重新生成。

两者都是本项目的原创作品，与游戏的其余部分以相同条件一起分发。

## 语音

内置语音（data/voces）使用 Gradium 的 Phonon 40m multilingual 语音合成模型（https://huggingface.co/gradium/phonon-40m-multilingual），通过 Python 软件包 ptts 0.7.1 生成。

模型和语音的许可证：知识共享 署名-非商业性使用 4.0 国际许可证（CC BY-NC 4.0），https://creativecommons.org/licenses/by-nc/4.0/。必须注明 Gradium，且不得用于商业目的。《声临前线》是免费的；如果将来以商业目的分发，就必须替换这些语音。

与模型直接输出的结果相比，这些文件经过了剪裁和标准化，喊叫声还经过了压缩。游戏中不包含该模型。

如果有语音是用 Windows 的 SAPI 语音生成的（当电脑上无法运行 Phonon 时，工具会这样做），这些录音须遵守其制造商的使用条款。data/voces/<idioma>/generado.json 文件说明了每套语音使用的引擎和声音。更多细节见 data/voces/CREDITOS.md。

## 开发工具

pytest（MIT 许可证）用于测试，不包含在编译后的游戏中。
