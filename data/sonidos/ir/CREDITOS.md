# Créditos de las respuestas al impulso (eco grabado en lugares reales)

Estos archivos son respuestas al impulso: grabaciones de cómo responde un lugar real a un sonido muy corto. El juego las usa con la reverberación por convolución de OpenAL Soft (opción «Eco grabado en lugares reales (convolución)» del menú de sonido) para que el eco de dentro de una iglesia, un búnker, un túnel o un blindado, y el del bosque, suene como en un sitio de verdad. Si falta un archivo, ese sitio sigue con el eco calculado.

Cuatro proceden de OpenAIR, la biblioteca abierta de respuestas al impulso de la Universidad de York (Audiolab), y tienen la licencia Creative Commons Reconocimiento 4.0 Internacional (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/): se pueden usar, cambiar y repartir, también en un juego gratuito, siempre que se cite la obra como pide su ficha. Una procede de Freesound y tiene la licencia Creative Commons 0 (CC0 1.0, dedicación al dominio público, https://creativecommons.org/publicdomain/zero/1.0/).

La licencia de cada grabación se ha comprobado en su ficha. Las fichas de OpenAIR (www.openairlib.net, hoy en www.openair.hosted.york.ac.uk) se leyeron en las copias del Internet Archive de 2026, porque el certificado de seguridad de esa web estaba caducado el día de la descarga (13 de diciembre de 2026); los archivos se bajaron de la copia oficial de la universidad, https://webfiles.york.ac.uk/OPENAIR/IRs/.

Cambios comunes a todos: pasados a 48 kHz y WAV de 24 bits; quitado el silencio del principio (el tiempo que tarda el sonido en llegar del altavoz al micrófono), dejando 1 ms antes del sonido directo; cola recortada a 3 segundos como mucho o donde la cola se hunde en el ruido de fondo, con un fundido de salida de 150 ms; volumen ajustado para que el pico quede a -1 dBFS. Los archivos conservan el sonido directo de la grabación; es el juego el que, al cargarlos, lo quita (todo hasta 3 ms después del pico más fuerte, porque el sonido seco ya suena aparte) e iguala la energía de la cola que queda.

## ir_iglesia.wav

- Tipo: iglesia (interiores de iglesias, capillas, catedrales, templos y pagodas).
- Lugar: St Andrew's Church (iglesia de San Andrés, siglo XIV, Inglaterra), con sus vasijas acústicas medievales en el coro; altavoz en los escalones del altar y micrófono en el centro de la nave, a 11,5 m.
- Autor: Damian T. Murphy, Audiolab, Universidad de York (medida del 16/12/2004).
- Ficha: https://www.openair.hosted.york.ac.uk/?page_id=683 (antes www.openairlib.net/auralizationdb/content/st-andrews-church)
- Archivo original: https://webfiles.york.ac.uk/OPENAIR/IRs/st-andrews-church/stereo/lyd3_000_ortf_48k.wav (estéreo ORTF, 48 kHz).
- Licencia: Creative Commons Reconocimiento 4.0 Internacional (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/
- Atribución pedida por la ficha: www.openairlib.net; Audiolab, University of York; Damian T. Murphy.
- Cambios: estéreo; quitados 39,8 ms de silencio inicial; se conserva toda la cola (1,96 s); fundido de salida de 150 ms; volumen +4,5 dB.

## ir_hormigon.wav

- Tipo: hormigón (interiores de búnkeres).
- Lugar: sala del reactor nuclear R1, a 25 m bajo tierra en el Real Instituto de Tecnología KTH (Estocolmo, Suecia); construido en 1954 y sin uso desde 1970. Altavoz y micrófono a cada lado del foso, a 14,9 m.
- Autor: Damian T. Murphy, Audiolab, Universidad de York (medida del 07/11/2006).
- Ficha: https://www.openair.hosted.york.ac.uk/?page_id=626 (antes www.openairlib.net/auralizationdb/content/r1-nuclear-reactor-hall)
- Archivo original: https://webfiles.york.ac.uk/OPENAIR/IRs/r1-nuclear-reactor-hall/stereo/r1_ortf-48k.wav (estéreo ORTF, 48 kHz, 20,3 s).
- Licencia: Creative Commons Reconocimiento 4.0 Internacional (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/
- Atribución pedida por la ficha: www.openairlib.net; Audiolab, University of York; Dr. Damian T. Murphy.
- Cambios: estéreo; quitados 44,2 ms de silencio inicial; cola recortada a 3,00 s con fundido de salida de 150 ms (la sala suena más tiempo); volumen +3,5 dB.

## ir_tunel.wav

- Tipo: túnel (interiores de túneles).
- Lugar: Innocent Railway Tunnel (túnel de St Leonards, Edimburgo, Escocia), túnel de ferrocarril de 1831, de 517 m, hoy camino peatonal y carril bici. Medida «middle», hacia la mitad del túnel, con 10 m entre altavoz y micrófono y un solo altavoz direccional.
- Autores: Andrew Chadwick y Simon Shelley, Audiolab, Universidad de York (medida del 28/08/2013).
- Ficha: https://www.openair.hosted.york.ac.uk/?page_id=525 (antes www.openairlib.net/auralizationdb/content/innocent-railway-tunnel)
- Archivo original: https://webfiles.york.ac.uk/OPENAIR/IRs/innocent-railway-tunnel/mono/middle_tunnel_1way_mono.wav (mono, 96 kHz).
- Licencia: Creative Commons Reconocimiento 4.0 Internacional (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/ (en 2018 la ficha antigua indicaba CC BY-SA 3.0; la ficha actual indica CC BY 4.0).
- Atribución pedida por la ficha: www.openairlib.net.
- Cambios: mono; pasado de 96 kHz a 48 kHz (filtro paso bajo a 22 kHz y diezmado); quitados 27,5 ms de silencio inicial; cola recortada a 3,00 s con fundido de salida de 150 ms; volumen -1,0 dB.

## ir_bosque.wav

- Tipo: bosque (fuera, en bosques y selvas).
- Lugar: bosque de abetos gigantes (Abies grandis) de Wheldrake Wood, York (Inglaterra). Fuente 1 y receptor 1, con vista directa entre ambos.
- Autores: Sinuo Feng, Frank Stevens, Andrew Chadwick y Richie Cully, Audiolab, Universidad de York (medida del 22/06/2023).
- Ficha: https://www.openair.hosted.york.ac.uk/?page_id=1293
- Archivo original: https://webfiles.york.ac.uk/OPENAIR/IRs/wheldrake-wood/IR_M30/S1R1_M30.wav (mono, micrófono de medida Earthworks M30, 48 kHz).
- Licencia: Creative Commons Reconocimiento 4.0 Internacional (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/
- Atribución pedida por la ficha: www.openairlib.net.
- Cambios: mono; quitados 29,3 ms de silencio inicial; cola recortada a 0,94 s, donde se hunde en el ruido de fondo, con fundido de salida de 150 ms; volumen -1,0 dB.

## ir_metal.wav

- Tipo: interior metálico (la cabina de los blindados y los interiores de metal).
- Original: «Elevator Interior IR», respuesta al impulso del interior de un ascensor de un edificio de viviendas, medida con un barrido de 50 segundos.
- Autor: djericmark (Freesound), publicada el 23/02/2024.
- Página: https://freesound.org/people/djericmark/sounds/724550/
- Licencia: Creative Commons 0 (CC0 1.0), https://creativecommons.org/publicdomain/zero/1.0/
- Cambios: se partió de la vista previa en MP3 de alta calidad que ofrece la página (el original WAV solo se puede bajar con cuenta); estéreo, 48 kHz; quitado 0,9 ms del principio; 0,85 s de duración con fundido de salida de 150 ms; volumen -0,7 dB.
