# Créditos de las voces de Frente Sonoro

## De dónde salen las voces

Las voces de esta carpeta (radio de equipo, órdenes de escuadra, gritos de combate y el narrador del mando) no son grabaciones de actores. Se han generado con un ordenador, frase a frase, usando el motor de síntesis de voz Phonon.

- Modelo: Phonon 40m multilingual, de Gradium (gradium/phonon-40m-multilingual, en Hugging Face).
- Dirección del modelo: https://huggingface.co/gradium/phonon-40m-multilingual
- Programa usado para generarlas: el paquete de Python ptts, versión 0.7.1.
- Licencia del modelo: Creative Commons Reconocimiento-NoComercial 4.0 Internacional (CC BY-NC 4.0). Texto de la licencia: https://creativecommons.org/licenses/by-nc/4.0/

Qué significa esto en la práctica:

- Hay que citar a Gradium como autor del modelo con el que se hicieron las voces. Este archivo lo hace.
- Solo se pueden usar para fines no comerciales. Frente Sonoro es un juego gratuito: si algún día se vendiera, habría que sustituir estas voces por otras (grabaciones propias o un motor con otra licencia).
- Los archivos se han modificado respecto a lo que da el motor: se les ha quitado el silencio del principio y del final, se ha igualado su volumen y, en los gritos, se ha comprimido un poco el sonido para que suenen con más fuerza.

Las voces del modelo son las mismas que usa el juego Puerto Bravo. El modelo en sí no va dentro de Frente Sonoro: solo hace falta para volver a generar las voces.

## Si se han generado con SAPI

Si el ordenador donde se generaron no podía usar Phonon (necesita un procesador con AVX2, FMA y F16C), la herramienta usa las voces SAPI que tenga instaladas Windows. En ese caso las voces son de sus respectivos fabricantes (Microsoft u otros) y valen sus condiciones de uso. El archivo generado.json de cada carpeta de idioma dice qué motor y qué voz se usó para cada juego de voces.

## Juegos de voces

En frases.json, en el apartado «voces», está qué voz del motor dice cada juego de voces del juego, en cada idioma. Son siete: aliado_1, aliado_2 y aliado_3 para el bando Aliado; eje_1, eje_2 y eje_3 para el bando del Eje, con voces más graves; y mando, el narrador del cuartel general.

Además, el narrador de las campañas (prólogos, epílogos y narración al empezar y acabar cada misión) tiene su propia voz, grave y pausada, indicada en el apartado «narrador» de frases.json. Sus textos salen de los archivos de data/campanas y también se han generado con Phonon, frase a frase.
