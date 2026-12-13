# Licencias y créditos de Frente Sonoro

Este archivo recoge la licencia del juego y la de cada componente de terceros que se distribuye con él. También se lee dentro del juego, en Acerca de, Licencias y créditos.

## Frente Sonoro

Copyright © 2026 Héctor J. Benítez Corredera.

El código de Frente Sonoro (las carpetas juego, editor y herramientas, y los programas main.py, servidor_main.py y editor.py) se distribuye con la licencia PolyForm Noncommercial 1.0.0 (texto completo en el archivo LICENSE).

Los contenidos propios (datos de armas, clases y vehículos, fichas de mapas, misiones, campañas, catálogos, textos, documentación, música y sonidos generados por el proyecto y los perfiles HRTF calculados por el proyecto) se distribuyen con la licencia Creative Commons Reconocimiento-NoComercial-CompartirIgual 4.0 Internacional (CC BY-NC-SA 4.0), en el archivo LICENCIA_CONTENIDOS.txt.

En pocas palabras: se puede usar, copiar, modificar y repartir Frente Sonoro y versiones modificadas, siempre sin fines comerciales y nombrando al proyecto Frente Sonoro y a sus autores. No se permite venderlo ni usarlo con fines comerciales. Hasta la versión 1.3.1 el código se publicó con la licencia GPL-3.0; desde la 1.4.0 se publica con estas licencias.

Todo lo de terceros que se nombra a continuación conserva su propia licencia. Ninguna de ellas impide distribuir el juego sin fines comerciales: las bibliotecas LGPL (pygame-ce, libsndfile y OpenAL Soft) van como bibliotecas aparte que se pueden sustituir, y las voces Phonon ya son no comerciales.

## Python

Python 3.15, de la Python Software Foundation. Licencia PSF (Python Software Foundation License). El juego compilado lleva dentro el intérprete y su biblioteca estándar.

## pygame-ce

pygame Community Edition 2.5.8. Ventana, teclado y mezclador de sonido de respaldo. Licencia GNU LGPL versión 2.1. Se distribuye sin modificar, como biblioteca enlazada dinámicamente; su código fuente está en https://github.com/pygame-community/pygame-ce.

## SDL

Simple DirectMedia Layer 2, incluida en pygame-ce, junto con sus bibliotecas de formatos de audio. Licencia zlib.

## NumPy

NumPy 2.5.4. Cálculo numérico para el relieve de los mapas y el audio. Licencia BSD de 3 cláusulas; algunas partes incluidas tienen licencias 0BSD, MIT, zlib y CC0. El juego compilado lleva dos copias de la misma versión: la oficial de PyPI (lib\numpy) y otra compilada sin exigencias de procesador para equipos antiguos (lib_antiguo\numpy, de terceros\numpy_antiguo), con la misma licencia.

## soundfile y libsndfile

soundfile 0.14.0 (licencia BSD de 3 cláusulas) lee y escribe archivos de sonido mediante la biblioteca libsndfile, que va dentro del paquete y tiene licencia GNU LGPL versión 2.1.

## accessible_output2

accessible_output2 0.17, de Christopher Toth y colaboradores. Salida por lectores de pantalla y por la voz de Windows. Licencia MIT. Usa los paquetes libloader y platform_utils del mismo autor (licencia MIT) e incluye las bibliotecas cliente de varios lectores de pantalla (por ejemplo, el cliente de control de NVDA, de NV Access, con licencia GNU LGPL versión 2.1), cada una con las condiciones de su fabricante.

## pywin32

pywin32 312, de Mark Hammond y colaboradores. Acceso a Windows y a SAPI. Licencia PSF.

## cryptography

cryptography 51.0.1, de la Python Cryptographic Authority. Verificación de la firma Ed25519 de las actualizaciones. Licencia Apache 2.0 o BSD de 3 cláusulas, a elección. Incluye OpenSSL (licencia Apache 2.0) y usa cffi (licencia MIT-0) y pycparser (licencia BSD de 3 cláusulas).

## wxPython

wxPython 4.3.2 con wxWidgets 3.3. Interfaz del editor de datos. Licencia wxWindows Library Licence 3.1 (LGPL 2.0 o posterior con una excepción que permite distribuir programas compilados con ella).

## sounddevice

Si está instalado al compilar, se incluye sounddevice (licencia MIT) con la biblioteca PortAudio (licencia MIT). Es opcional.

## cx_Freeze

cx_Freeze 8.7.4 convierte el programa en ejecutables de Windows. Licencia PSF 2.0 (derivada de la de Python). Solo se usa para compilar; en el juego compilado quedan sus pequeños programas de arranque, con esa misma licencia.

## OpenAL Soft

OpenAL Soft, de Chris Robinson y colaboradores. Audio 3D con HRTF. Licencia GNU LGPL versión 2 (Library General Public License). Se distribuye la biblioteca precompilada soft_oal.dll de OpenAL Soft, sin modificar, que el juego carga en tiempo de ejecución. El texto de la licencia va junto a ella: terceros/openal_soft/LICENCIA_OpenAL_Soft.txt en el código, y LICENCIA_OpenAL_Soft.txt en la carpeta del juego compilado. Su código fuente está en https://github.com/kcat/openal-soft y se puede sustituir la DLL por otra versión compatible.

## HRTF de SADIE II

Cuatro perfiles HRTF medidos de la base SADIE II de la Universidad de York (cabezas artificiales KU100 y KEMAR y las personas H3 y H4), Copyright 2018 University of York, con licencia Apache 2.0. Se han convertido al formato de OpenAL Soft (fase mínima de 64 muestras, oído izquierdo reflejado); los cambios y la referencia del artículo original (DOI 10.3390/app8112029) están en data/hrtf/LICENCIA_SADIE_II.txt, junto con el texto completo de la licencia. Los perfiles «Frente Sonoro cabeza pequeña, mediana y grande» los calcula el proyecto con un modelo de cabeza (herramientas/crear_hrtf.py).

## Sonidos

Los efectos de sonido de serie (data/sonidos/serie) se han creado para Frente Sonoro por síntesis por modelado físico con el Generador de Sonidos Extendidos, de Héctor J. Benítez Corredera (licencia MIT). No contienen grabaciones de terceros. Son obra original del proyecto y se distribuyen con él en las mismas condiciones que el resto del juego.

Las señales de orientación (baliza, radar, avisos de proximidad, tonos de vuelo y similares) las sintetiza el propio juego al arrancar.

El pack de ejemplo (data/sonidos/packs/ejemplo) se hizo con la misma herramienta y tiene licencia CC0: se puede usar y cambiar sin condiciones.

## Pack «Grabaciones reales (CC0)»

El pack data/sonidos/packs/real_cc0 contiene 360 grabaciones reales sacadas de Freesound (freesound.org). Cada una tiene en su página la licencia Creative Commons 0 (CC0 1.0, dedicación al dominio público), y algunas proceden de vídeos del Gobierno de Estados Unidos, que son de dominio público. Se pueden usar, cambiar y repartir sin pedir permiso. Aun así, el archivo CREDITOS.md de esa carpeta da, para cada archivo, el título original, el autor o quien lo subió, la dirección de su página, la licencia y los cambios hechos (recorte, paso a mono, normalización y conversión a OGG).

## Respuestas al impulso (eco grabado en lugares reales)

La carpeta data/sonidos/ir contiene cinco respuestas al impulso que el juego usa para la reverberación por convolución. El archivo CREDITOS.md de esa carpeta da, para cada una, el lugar, los autores, la ficha, la licencia y los cambios hechos (paso a 48 kHz, silencio inicial quitado, cola recortada a 3 segundos como mucho y normalización).

- ir_iglesia.wav, ir_hormigon.wav, ir_tunel.wav e ir_bosque.wav proceden de OpenAIR, la biblioteca abierta de respuestas al impulso (Open Acoustic Impulse Response Library) del Audiolab de la Universidad de York, y tienen la licencia Creative Commons Reconocimiento 4.0 Internacional (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/. Atribución, como piden sus fichas: www.openairlib.net; Audiolab, University of York. Iglesia: St Andrew's Church, por Damian T. Murphy. Hormigón: R1 Nuclear Reactor Hall (KTH, Estocolmo), por Dr. Damian T. Murphy. Túnel: Innocent Railway Tunnel (Edimburgo), por Andrew Chadwick y Simon Shelley. Bosque: Abies Grandis Forest, Wheldrake Wood (York), por Sinuo Feng, Frank Stevens, Andrew Chadwick y Richie Cully. Se han modificado como se indica arriba.
- ir_metal.wav es «Elevator Interior IR», de djericmark en Freesound (https://freesound.org/people/djericmark/sounds/724550/), con licencia Creative Commons 0 (CC0 1.0).

## Música

La música de serie (data/musica y la de los mods):

- Las piezas cuyo nombre termina en `_flow_NN.ogg` están generadas por el autor del proyecto con Google Flow Music (modelos Lyria de Google), a partir de los prompts originales del proyecto (adjuntos/musica/PROMPTS_MUSICA.md), y preparadas para el juego con herramientas/importar_musica.py (recorte, volumen y bucle). Según las condiciones de Google Flow Music, Google no reclama la propiedad del contenido original que crea cada usuario; su uso está sujeto a las Condiciones de Servicio de Google y a la Política de Uso Prohibido de la IA Generativa. Como el resto de contenidos propios del proyecto, se distribuyen con la licencia CC BY-NC-SA 4.0. Pueden llevar la marca de agua inaudible SynthID que Google añade al audio generado.
- Desde la 1.4.2 toda la música del juego y de los mods de ejemplo (data/mods/<mod>/musica) es de este tipo. Las piezas anteriores, compuestas y sintetizadas por procedimiento sin grabaciones ni modelos de inteligencia artificial, se pueden volver a crear con herramientas/generar_musica.py a partir de las partituras del proyecto y de los mods.

Las dos son obra original del proyecto y se distribuyen con él en las mismas condiciones que el resto del juego.

## Voces

Las voces de serie (data/voces) se han generado con el modelo de síntesis de voz Phonon 40m multilingual, de Gradium (https://huggingface.co/gradium/phonon-40m-multilingual), mediante el paquete de Python ptts 0.7.1.

Licencia del modelo y de las voces: Creative Commons Reconocimiento-NoComercial 4.0 Internacional (CC BY-NC 4.0), https://creativecommons.org/licenses/by-nc/4.0/. Hay que citar a Gradium y no se pueden usar con fines comerciales. Frente Sonoro es gratuito; si alguna vez se distribuyera con fines comerciales, habría que sustituir estas voces.

Los archivos se han recortado, normalizado y, en los gritos, comprimido respecto a lo que da el modelo. El modelo no va dentro del juego.

Si alguna voz se generó con las voces SAPI de Windows (la herramienta lo hace cuando Phonon no puede funcionar en el equipo), esas grabaciones están sujetas a las condiciones de uso de su fabricante. El archivo data/voces/<idioma>/generado.json dice qué motor y qué voz se usó en cada juego de voces. Más detalles en data/voces/CREDITOS.md.

## Herramientas de desarrollo

pytest (licencia MIT) se usa para las pruebas y no va en el juego compilado.
