# Changelog

All important changes to Sound Front are recorded here. The format follows the idea of "Keep a Changelog" and versions follow semantic versioning. The news for players, in plain language, is in data/docs/novedades_en.html.

## 1.4.12 (in preparation)

- The 1.4.11 release notes no longer promise smaller updates in that same version: patches start to work from 1.4.11 on.

## 1.4.11, 2026-12-17

### The United States in Vietnam (forum, Def-Leppard: "there are three Vietnamese campaigns and only one American")

- Two new campaigns, researched with the official histories of the USMC History Division and the Army Center of Military History (adjuntos/investigacion_vietnam_1411.md), with recorded narration in Spanish and English and texts in Chinese:
  - "Marines in the North" (vn_marines, 6 missions): a Marine platoon in I Corps from 1965 to 1969: Van Tuong (Starlite), Helicopter Valley (Hastings), the Marketplace near Con Thien (Buffalo), the night at Dong Son (Swift), Dai Do and Route 922 (Dewey Canyon).
  - "The Last Years" (vn_ultimos, 6 missions): from 1970 to 1972, Cambodia's Fishhook, Ripcord, Lam Son 719, Mary Ann and, as the radioman of an advisory team with the South Vietnamese ("aliados"), An Loc and Kontum.
- Eleven new historical battles (89 in all), with flags at real places, weather, date and a hidden historical site each: Van Tuong, the Song Ngan Valley, Con Thien, the Que Son Valley, Dai Do, the Da Krong Valley, the Fishhook, Ripcord, Route 9 to Laos, Mary Ann and Kontum. Without North Vietnamese fighters, which did not fly over those battles ("extra_B": no fighter or bomber; also in the An Loc mission).
- Four new operations (29 in all): "The Marines on the Coast", "The Demilitarised Zone", "Cambodia and the A Shau" and "The Last Battles".
- New army "Marine Corps (Vietnam)" (usmc_vietnam, herramientas/datos_usmc_vietnam.py): its rifle, "m16a1_usmc", is the M14 before 1 April 1967 ("variantes_antes_de", datos.arma_de_fecha); M40 sniper rifle; LVTP-5 amphibian tractor, CH-46 Sea Knight helicopter, UH-1E gunship and A-4 Skyhawk; no Sheridan.
- New sound motor_helicoptero_tandem for the CH-46 (falling back to the Huey's), synthetic and with a real CC0 recording of a Chinook in the real pack.

### The M16's 30-round magazine (Def-Leppard)

- Researched: the 30-round magazine existed from late 1967-1969, but in Vietnam it was carried almost only by special forces (SOG, SEAL) and did not replace the 20-round one until the mid-seventies. The rifleman's M16 keeps 20 throughout the war; the commando class's XM177 carbine carries the 30-rounder in battles from 1970 on ("xm177_30", "variantes_por_fecha").
- The simulation knows the battle's date (sim.fecha: the "fecha" option or the map's "fecha" or "aniversario") and entidades.ranuras_de_clase gives each weapon's period variant.

### Construction (forum, Def-Leppard: "I press it and it sends me somewhere else")

- Control+K always picked the pending site nearest to where you were at that moment: with several close together, as you approached one, another became closer and your destination changed. Now the site it named stays yours (logistica._obra_de) until it is built; if you are next to another pending one, you build that; when choosing, it prefers one on your side of the front and one without a bot engineer, and bots don't take the one a person chose. The message puts the beacon on the site ("Your work site is…, the beacon guides you there").

### Languages (GitHub, issue 17 by ebram212131)

- The key help (F1) said the key names in Spanish ("flecha izquierda", "tabulador", "coma", "re pág"...) even with the game in English or Chinese. They now come out in the game's language, also in Options when changing keys.

### Tutorials (GitHub, issue 17 by ebram212131)

- "Your First Conquest" jumped from step 1 to step 3: with navigation assistance at its highest, the automatic beacon to the nearest flag already counted as "choose a flag with B". The step now asks you to choose the destination yourself, and so does the beach step in "Landings and ships".
- "Landings and ships" didn't put you in the landing craft with the game in English or Chinese: it looked for the word "lancha" in the name, and in English it is called LCVP "Higgins boat", so you spawned on the aircraft carrier. It now looks for it by its type. Step 1 also says what the landing craft is called in the spawn list.

### Automatic landing (GitHub, issue 17 by ebram212131: "the autopilot never lands")

- With a new test bench (herramientas/banco_aterrizaje.py: 80 approaches on 8 maps, from any position and heading), the flight assistant with the beacon on a runway landed 52 times, crashed 18 and didn't arrive 10. It now lands 73, crashes 1 and doesn't arrive 6 (within 10 minutes of flight).
- It no longer keeps circling around the entry point: if the point is inside its turning circle, it flies straight, gains distance and comes back lined up.
- On the way to the entry point it flies above the terrain below and ahead (on Iwo Jima it flew into the mountain).
- On final it corrects the offset it will have a few seconds later: before, it crossed the centreline from side to side and arrived 20 or 30 metres off, touched down outside the runway and crashed. It only touches down well lined up and once over the runway; otherwise it says "Missed approach", applies full throttle, climbs and tries again.
- Before the runway it doesn't descend below 6 metres above the ground ahead, it throttles back to idle before touching down and brakes as soon as it touches.
- It lands in the runway's direction whenever the approach fits inside the map (it brings the entry point in to 400 metres): before, at the slightest problem, it landed the other way and rolled into the planes parked at the threshold.
- Maps now have, at both ends of every runway, a 300-metre approach corridor with no trees and no hills sticking out above a gentle slope (Héctor: "move them"). Runways against the edge of the map can only be approached from the inside, and there were banks there, like the 13 metres at the North Vietnam runway at Khe Sanh, and groves of trees.
- The aircraft carrier has arresting wires: a plane touching down on the deck stops in a few metres, also when you land yourself, instead of rolling into the parked planes and the guns.
- If it is far off to one side on final (more than 18 metres) and already low, it aborts earlier and tries again: an F-4 on the North Vietnamese runway at Khe Sanh touched down off the runway and crashed. Overall, in the bench's 80 approaches it lands 72 times and crashes none (before, 69 and 2); the training ground and the carrier land in every case.
- The assistant can still take more than 10 minutes on some long approaches.

### Updates (GitHub, issue 17 by ebram212131: "it downloads about 600 MB every time I open the game")

- If the new version doesn't get installed, the package already downloaded and checked is kept and the next attempt uses it instead of downloading the 640 megabytes again. It is deleted when the new version starts correctly, or when going back to the previous one.
- Before downloading, the game checks that it can write to its folder. If it can't (Program Files, a folder protected by the antivirus, or OneDrive), it says so and explains what to do, instead of downloading a package it could not install.
- Version-to-version patches (ebram212131 asked for this too): the signed manifest can carry, for each of the three previous versions, a patch with only the files that change (and the executable). From 1.4.11 on (1.4.11 itself is downloaded in full, because the previous version's updater, which does not know about patches, downloads it), the game downloads the one for its version and installs it just like the full one; if it fails (missing, damaged or cannot be extracted), it downloads the full version. herramientas/crear_parche.py creates them after compiling and signs them with the manifest; publicar.py uploads them and checks their hashes. pruebas/test_1411_parches.py.

### Forum (messages 97 to 124)

- "The 303" and the other interception missions: no plane took off, on either side; the bots walked towards the flags and there were no enemies to find (Def-Leppard). Now, at the start, each side's pilots are already in the cockpit, and those who respawn go to the free planes on their runway. Bot pilots fly at cruising speed and turn before leaving the map.
- Ground control (Def-Leppard's idea, the Dowding system): while you fly a plane, every 30 seconds you hear where the nearest group of enemy aircraft is, if it is more than 600 metres away: how many, which way, how far and how high.
- Tutorial 3, "Weapons": the last step never ended if you pressed R with a full magazine or with the grenade in hand (jere25). Pressing it is now enough; the same in the reload step of the combat tutorial.
- "I'm hit!" is no longer shouted when you fall off a roof or with the shot that kills you (tyrion-lannister).
- On foot towards a vehicle or a teammate, the beacon takes you to about 3.5 metres, where you can already get in with E, and for the last metres it plays from the destination itself. Before, it went silent at 6 metres and you had to find the vehicle by hand (tyrion-lannister).
- The dangerous-edge warning checks the way you are walking, also sideways or backwards, not only where you are looking (tyrion-lannister, who fell off a church roof).

### Shots that said "eh" (forum, tyrion-lannister, Jonathan_Morgenstern and miguelo)

- The Browning M1919 (and the Polish ckm wz. 30 machine gun, which uses its sound), the Chauchat in the Great War mod and the Lahti-Saloranta in the Winter War mod used takes from an old effects library with a voice in them. They are now real recordings with no voices: for the Browning, an M240 recorded by the US Army (public domain) and a light machine gun recorded at a range; for the Chauchat, a US Army machine gun 8 % slower and deeper; and for the Lahti-Saloranta, the first shot of those bursts. There is no freely licensed recording of any of those three weapons. Credits and recipes updated.

### Vehicles and air combat (forum, Def-Leppard and miguelo; Héctor: "do it all")

- The BMW R75 sidecar motorcycle in the German army, from 1941: driver, a gunner with an MG 34 in the sidecar and a third man behind. It appears at their bases, next to the Kübelwagens. With its boxer engine: synthetic and, in the real sound pack, a CC0 recording of a two-cylinder BMW.
- Light anti-aircraft guns at the bases: the MG 42 on its anti-aircraft tripod, with the 50-round drum, at German bases from mid-1942, and the M45 quadruple mount, four .50-calibre machine guns, at American bases from 1943. Bots man them when enemy aircraft are near.
- Vehicles can carry the date from which they exist: they don't appear in earlier battles.
- The Battle of Britain map is now 2.6 kilometres instead of 1.8: with a fighter you kept leaving the battlefield.
- More combat between vehicles: bot fighters go for enemy aircraft first, and tanks for enemy tanks.

### Submarines (forum, tyrion-lannister)

- Submarines on sea maps, for the armies that had them and from their date: the German Type VIIC U-boat, the American Gato class, the Japanese I-19, the British HMS Upholder, the Polish ORP Orzeł in 1940 and the ORP Sokół from 1941 (herramientas/datos_1411_submarinos.py, optional role "submarino"). River battles (Stalingrad, Changsha and Changde) do not have them ("submarinos": false on the map).
- Down arrow dives and up arrow rises, down to 60 metres or two above the seabed; the dive, every ten metres, periscope depth and surfacing are announced, and I tells you the depth and the seabed. Submerged it goes at half speed and, deeper than 3 metres, the enemy cannot see it and only torpedoes and depth charges can reach it. The commander fires torpedoes at periscope depth (12 metres or less): they run straight just below the surface for about 450 metres. The deck gun only fires on the surface. Bots do not use them (juego/simulacion/submarinos.py).
- Destroyers carry depth charges in the captain's seat and sonar: with someone aboard it locates submarines within 600 metres, says where and how deep, and the submarine hears "Enemy sonar!". A bot captain drops them on its own.
- New sounds, with their CC0 recording in the real pack and their synthetic version: torpedo (compressed air, reg7783, Freesound 131302), sonar (SamsterBirdies, 539957: there are no free recordings of a naval sonar, it is a recreation of the tone), dive (bubbles, ristooooo1, 539823) and underwater explosion (cubix, 124544).
- pruebas/test_1411_submarinos.py.

### Prisoners of war (forum, tyrion-lannister)

- A bot whose morale is shattered, wounded or alone, with an enemy nearby who can see them, may surrender: they drop their rifle (new sound "rendicion": in the real pack, a rifle falling to the ground, serøutōnin--deprivəd, Freesound 675009, CC0; and its synthetic version), no longer move or shoot, nobody fires at them and the aim assist does not pick them. Using (E) next to them takes them prisoner: it counts as a loss for their side, gives points and you hear "Prisoner" and their name. The beacon and the radar find them, bots on your team who reach them also capture them and, if nobody does within three minutes, they fight again. Armies with banzai charges never surrender. Option "Prisoners of war" (on by default) and server rule "prisioneros" (Simulacion.rendirse and capturar, bots._rendirse).
- pruebas/test_1411_prisioneros.py.

### Your rank changes how much they go for you (forum, tyrion-lannister)

- New option, off by default, in Options, Orientation and combat (and server rule "buscan_mandos"): the enemy aims first at squad leaders (the first of each bot squad and people, who always lead theirs), a 30-metre preference, and at people by their experience rank, 8 metres more per rank: a captain draws fire almost as if 90 metres closer (bots.Comandante.prioridad_mando). Without the option, rank still gives neither advantages nor disadvantages.
- pruebas/test_1411_buscan_mandos.py.

### Realistic repairs (forum, tyrion-lannister)

- New option, off by default, in Options, Orientation and combat (and server rule "reparacion_realista"): when you start repairing the toolbox opens, with its new sound (caja_herramientas: in the real pack, a toolbox opening, elliotlp, Freesound 277311, CC0; and its synthetic version), and each broken part takes its own work holding the wrench: the tracks 8 seconds, the wheels 5, the engine 10 and the turret 7. Each one sounds different (hammer on the tracks and wheels, the wrench on the engine and a deeper wrench on the turret) and you hear "Repairing the engine: 40 percent" and "The engine: fixed". The hull is repaired at a third of the speed. Without the option, everything stays as before (armas_sim._reparar_por_fases).
- pruebas/test_1411_reparacion_realista.py.

### An observer for the mortar (forum, Def-Leppard)

- Whoever marks enemies with binoculars leaves that spot to their team's mortars for a minute; it also works if you mark it yourself and then take out the mortar. If the mortar faces roughly that way (35 degrees either side), it fires at that spot in range and direction, and you hear "Mortar at 180 metres, on the spot Kowalski marked". After each impact the observer corrects as seen from the mortar ("long, 20 metres; 5 to the left", "short, 12 metres" or "on target"), and each shot at the same spot lands closer (armas_sim.observacion, _corregir_observador).
- Bots carrying binoculars mark the enemy they see beyond 100 metres, at most every 40 seconds, and act as observers (bots._observar).
- pruebas/test_1411_observador_mortero.py.

### You can hear the fallen soldiers' kits (GitHub, issue 19, MichalBrajer123)

- The kit a soldier drops on falling made no sound, did not appear on the radar or the beacon and vanished after 45 seconds: automatic pickup was handy, but without sight it was almost impossible to find. Now, within 25 metres, a soft sound of webbing and metal plays every 3 seconds from the two nearest; the radar says where the nearest one is ("Fallen soldier's kit at 3 o'clock, 10 metres"); the beacon can take you to one of the three nearest; and it stays on the ground for two and a half minutes. Online too: the server sends kits up to 60 metres away.
- It has its own sound, equipo_caido: in the real recordings pack, a canvas bag with metal buckles moved over dirt (vckhaze, Freesound, CC0), and in the generated sounds pack, its synthetic version, with the jingle of the buckles, the rustle of the canvas and the gun metal.
- It can be turned off in Options, Gameplay and aids, «Sound of the fallen soldiers' kits» (on by default); the radar and the beacon still find them.
- pruebas/test_1411_equipo_caidos.py.

### More Poland (GitHub, issue 4, MichalBrajer123)

Research in adjuntos/investigacion_polonia_1411.md (IPN, the British official history of Narvik, the local history of Mirosławiec).

- Five new historical battles: Jordanów and Wysoka (September 1939, Maczek's Black Brigade against the 2nd Panzer Division, in fog), Montbard (June 1940, at night), Lagarde (June 1940, General Duch's grenadiers), Narvik (May 1940, the Podhale Brigade under the midnight sun) and the Pomeranian Wall (February 1945, at dusk, in snow). Each with its hidden historical place.
- Three new campaign missions, with recorded narration in Spanish and English and texts in Chinese: «The Fog of Wysoka» in «September», «Montbard» at the start of «The Mace» and «The Causeway at Mirosławiec» in «From Lenino to Berlin». A new character, Corporal Tadeusz Mazur, a Black Brigade motorcyclist, links Wysoka and Montbard. The missions that came after move up one place; if you had the campaign under way you may have to replay one.
- A new army, «Poland (1940)», with the French equipment: MAS 36 rifle, FM 24/29 light machine gun, Model 1914 Hotchkiss machine gun, Renault R35 tank and the destroyer ORP Grom.
- Operations: «From Narvik to the Desert» (formerly «From the Skies of London to the Desert») now starts at Narvik and Montbard, and a new one, «The Forgotten Fronts»: Wysoka, Lagarde and the Pomeranian Wall. There are now 30.

### Private soldier missions (GitHub, issue 18, MichalBrajer123)

- In some campaign missions you are not in command: a named comrade leads, goes towards each objective, gives you the order over the radio when it starts and waits for you if you fall behind. The beacon goes to their side while you have to follow them; your squad follows them and the orders menu reminds you who is in command. If they fall, another takes over. Objectives are completed just the same if the leader falls or gets stuck.
- The first two, in the «Sixty-Three Days» campaign of the «La resistencia» mod: Gęsiówka, following «Felek», and the sewers, following Irena «Kropka».
- For campaign makers: in the script, «soldado_raso» with the leader's name and, per objective, «ordenes_jefe» with what they say and whether to follow them.

### Gamepad (forum, Def-Leppard)

- When you change weapon the game always says which one you draw, also with RB on the gamepad and with the next-weapon key.
- When you let go of the right stick after turning on foot, the game says which way you are facing, as when you let go of the arrows.

### Tests

- pruebas/test_1411_obras_m16.py, test_1411_nombres_teclas.py, test_1411_actualizador_reintento.py, test_1411_tutoriales_issue17.py, test_1411_aterrizaje_automatico.py, test_1411_foro_97_124.py, test_1411_vehiculos_nuevos.py and test_1411_soldado_raso.py (and the existing map, operation and campaign tests, which already cover the 89 maps and 30 operations).

## 1.4.10, 2026-12-14

### Your squad and vehicles (forum: tyrion-lannister, Def-Leppard and miguelo)

- "Get in my vehicle" did not work: the bot walked to the vehicle, but the order branch set the task and left the decision before reaching the part that issues "use", so it stood next to it without getting in. And "use" boards the nearest vehicle, which could be another one in the way (tyrion-lannister). Now the bot boards THAT vehicle and that seat with the new "subir_a" action (juego/ia/bots.py, juego/simulacion/simulacion.py), only passenger or gunner seats.
- The soldier who got in and out endlessly (miguelo): when the player moved to the passenger seat, a bot took the wheel, reached the flag, got out, and the "Get in" order put it back in. Now, with the player on board, bots don't get out or take the wheel on their own; if the player gets out, they get out and follow ("Follow me"); and whoever leaves a vehicle doesn't board it again for 10 seconds.
- New "You drive" order (orden_conducir, with recorded voice in the three voice sets of each side and HQ): a soldier of the squad takes the wheel or the controls and takes the player to the objective, to their beacon's destination ("p<x>,<y>"), to a flag ("b<i>"), "alto" (stop) or "yo" to drive again; the player moves to another seat and, if a comrade is already on board, they swap. With the player on board, the driver doesn't get out on arrival: it stops and waits. It also works with planes and helicopters (in flight, only with a comrade on board).
- "Regroup", "Follow me", "Get in" and "You drive" are carried out before falling back from low morale, the bot moves even with the enemy closer than 60 metres (before, it stood still firing) and those in another vehicle drive it to the leader or get out. Orders are still for the player's squad.
- Driving proximity sensor: it also warns of vehicles in the way (before, only walls and obstacles) and says which one the first time. New "camino" action (<kbd>Alt</kbd> + <kbd>Q</kbd> in a vehicle): the ground, what blocks the way and how far, the vehicles ahead, the sides clear to turn and the nearest track (juego/interfaz/ayudas.py).

### Combat

- Rifle butt strike (miguelo), "culata" action, <kbd>Alt</kbd> + <kbd>F</kbd>: with a long gun, at 1.9 metres; from the front 40 damage, knocks down and stuns for 1.6 seconds (no firing); from behind or unseen, 90. Data in data/datos/armas.json ("culata"). Bots use it in close combat, above all without ammunition. New sounds culata_golpe and culata_aire: synthetic in data/sonidos/serie and real CC0 Freesound recordings in the real pack (credited in its CREDITOS.md).
- Runways that can be put out of action (tyrion-lannister and Def-Leppard), juego/simulacion/pistas.py: bombs, artillery, charges and naval guns on a ground runway open craters (two for large radius); with two, the runway closes: that side's planes can't exceed taxi speed on it, destroyed ones don't respawn on it and bots don't take them. One crater is filled every 75 seconds. Events pista_cerrada and pista_abierta, announced to both sides. Settings in data/datos/logistica.json, "pistas" section.

### The update, complete and clean, from any version

- The version's list (data/datos/recursos.json) now covers every file of the game, not just six folders: the loose files of the game folder, lib, lib_antiguo, share and the twelve resource folders of data, with paths from the game folder and never anything of the player's (recursos.en_alcance). The 1.4.9 list is still understood.
- The first time the new version opens, if anything is missing or not from this version, it downloads by itself as soon as the main menu is in front (before, you had to choose "Complete the update"), and when it finishes the game restarts by itself ("--tras-completar=PID": the new one waits for the old one to close to place what it had open). What is already downloaded and waiting to be placed is not requested again. Escape leaves it for later: it is retried at every start until nothing is missing.
- Partial (range) download and whole-package download now work for any file on the list, program files included (juego/servicios/descarga_parcial.py, recursos.py).
- Retired files: herramientas/retirados.py looks at every file of every published ZIP (1.1.0 to 1.4.9), also outside data; what is outside goes with the "raiz:" prefix and the game deletes it too (juego/nucleo/retirados.py). Today nothing is left over outside data; the 219 inside data are still listed.
- herramientas/compilar.py checks at the end that the build is exactly the one on its list (no file changed, none extra or missing in what it covers) before making the ZIP.

### More fixes

- Soldiers have surnames from their own army (miguelo): "Private Smith" with the United States, "Sergeant Müller" with Germany, "Corporal Sato" with Japan. Until now only the Polish and Chinese armies had their own surnames and the rest were always Spanish. herramientas/datos_apellidos.py puts them in data/datos/naciones.json and in the mods' armies (the Ash Archipelago ones, an invented world, stay as they were); ranks stay in the game's language. datos_segunda_guerra.py rewrites naciones.json: afterwards run datos_polonia.py, datos_china.py and this one.
- The bots' ballistic aim (1.4.8) did not converge with a target beyond the range of their bullet and produced points 10^160 metres away, which overflowed their calculations: the bot stopped acting (robot, mission 12 of the US Vietnam campaign). Now, if the computed point is not reasonable, it aims at the target.
- "Hit the dirt!" was said once for every shell of a salvo; now only once.

### Tests

- pruebas/test_1410_ordenes_vehiculo.py, test_1410_culata_pistas_camino.py and test_1410_actualizacion_total.py.

## 1.4.9, 2026-12-14

### The war in China, complete (issue 10, by gxmygm-stack)

- The "Eight Years" campaign appeared in the list as "China (1937-1942)", the army's name, although the war lasted until 1945. Campaigns can now carry their own label for the list ("etiqueta" field, per language; without it, the army's name as before), and the Chinese one says "China (1937-1945)". Proposed and coded by gxmygm-stack in PR 11.
- "Eight Years" now reaches 1945, with eight missions: "Forty-Seven Days" (Hengyang, 1944, with the nurse Su Wenying and Ma Shouyi) and "The Xuefeng Mountains" (western Hunan, 1945, with Tan Fuqing and the New Sixth Army flown in to Zhijiang, the last great battle of the war in China). Recorded narration in Spanish and English, and texts in Chinese.
- Six new historical battles, researched with the US Army's official history (CMH) and the Chinese and English histories: Wanjialing (1938), Kunlun Pass (1939-1940, with the Fifth Army's T-26s), Changde (1943), Hengyang (1944), Songshan (1944) and Western Hunan (1945). Each has its flags in real places, its weather and a hidden historical spot. They carry only the vehicles recorded in the sources. There are now 73 historical battles. And two new operations: "The Chinese Counterattacks" (Wanjialing and Kunlun) and "The Defence of Hunan" (Changde, Hengyang and Western Hunan); Songshan is the fourth phase of "The Burma Road". There are now 25.
- The "China (1937-1942)" army is renamed "China (1937-1945)": it is the same army without American equipment that defended Changde and Hengyang.
- The hidden spot of the Sihang Warehouse pointed to a flag that does not exist ("El muro oeste") and appeared next to any flag. Now it is next to "The Sihang Warehouse", and a test checks that every spot on every map has its flag.

### Fixes

- Menus that moved by themselves and hung the game (forum: draco_malfoy, elgamer26 and phenrir): in Campaigns, every key press read and decrypted all 28 campaigns three times (150 ms on a fast computer; seconds on a slow one or with the antivirus scanning each file), and in Historical battles and Quick match the maps were looked up on disk twelve times per key (65 ms). With an arrow held down, the repeats piled up: the menu kept moving after you let go, the screen reader could not speak, Escape did not respond and the game ended up hanging. Now each menu reads once when it opens (0 to 9 ms per key in every menu), and if the game stalls for any other reason, a key's accumulated repeats are discarded (App._limitar_repeticiones). It did not happen on fast computers, which is why not everyone saw it.
- The sound engine walked its list of sounds while another thread (loading a pack, the voice) changed it, and the game could crash ("dictionary changed size during iteration"); it now walks a copy.
- Destroyer tutorial (reported by tyrion-lannister on the forum): the ship started facing the coast, 140 metres away, and ran aground when you accelerated as step 2 asks. Now a ship that starts a tutorial stopped faces the direction with the most water of its draught ahead (on Storm Cape, about 670 metres to the west).
- Step 3 of the same tutorial ("turn right round") said "brake and turn", and a stopped ship turns at less than 2 degrees per second: the turn took a minute and a half with nothing to hear. Now it asks you to turn without stopping, tells you every 45 degrees how far you have turned and, if you are stopped with the helm over, tells you to give it some engine.
- The commander's supply crate (asked about by alexelobo on the forum): it was only announced once when it landed and then made no sound and appeared nowhere, so it was hard to reach. Now it stays on the ground for the rest of the round ("duracion" 0 in data/datos/comandante.json and in the mods, whose descriptions change in all three languages), with at most 4 per side (the oldest is removed). It appears in the beacon list (B) and sounds every 3 seconds during its first minute and a half and, later, while the beacon is taking you to it; when it lands, the announcement says how to mark it. It works the same online: the client records it from the landing event.
- The "eh" instead of the machine-gun shot (forum, tyrion-lannister and Erlking, also in 1.4.8): the Browning M1919 take that was an announcer's voice was removed in 1.4.8, but the automatic update never deletes files and the sound bank looks in the folder for every take of each sound, so anyone who updated from 1.4.7 still heard it. The same happened with the PTRD take that was its author speaking Finnish and the Molotov cocktail take in the "La resistencia" mod. They were not the only ones: 219 takes and music tracks that some version removed kept playing for anyone who had been updating. Now herramientas/retirados.py records in data/datos/retirados.json everything a published version carried and the current one no longer does, and the built game deletes it at startup, before the sounds load (juego/nucleo/retirados.py; only those exact paths, never from the source code). The build stops if something is not recorded or if the list contains something the version carries.
- The automatic update did not refresh campaigns, operations, mods, music, voices or head profiles: anyone who updated from inside the game did not get the new campaigns (forum, Def-Leppard) or the mod fixes (such as the MiG-15 cannons with a man talking). Now the updater refreshes all those folders. For anyone coming from 1.4.8, who still updates with the old updater, the built version carries in data/datos the list of those files with their size: at startup they are compared with the disk and, if anything is missing, the main menu offers "Complete the update", which fetches from the package of the same version only the pieces of the missing files (GitHub and the game server allow requesting pieces of a file; juego/servicios/descarga_parcial.py), about 70 megabytes instead of 640 when coming from 1.4.8, and checks each one against its CRC and fingerprint; if the server does not serve pieces or something does not match, it downloads the whole package (signature, size and SHA-256 checked) and copies only what is missing (juego/servicios/recursos.py, herramientas/compilar.py). The list carries the SHA-256 fingerprint of each file, because a changed file can have the same size, and it is compared in the background once per version. The build's self-test reports how many are missing and requires zero. Tested for real: a 1.4.7 updated to 1.4.8 and then to 1.4.9 with the 1.4.8 updater ends up, after "Complete the update", identical file by file to a freshly unzipped 1.4.9, except for the player's data.
- Paratroopers mod (forum, Def-Leppard): at Eben-Emael (1940) and on Crete (1941) the FG 42 and the Panzerfaust appeared, though they arrived in 1943. Those maps, their mission and the four Crete missions of the campaign now use the "German paratroopers (1940-1941)", with the MP 38, the MG 34, the PzB 39 and the Flammenwerfer 35. Pegasus and Varsity keep the usual ones.
- The first-time welcome was in Spanish in every language: herramientas/i18n.py did not read main.py. Now it does, and it is translated.

### Chinese translation (PR 8, by gxmygm-stack)

- Review of the 1.4.8 Chinese: mod titles and descriptions with numbers written the Chinese way, "Repeat, please" translated, the Bersaglieri as light infantry (not snipers) and "the Maczuga" as "狼牙棒", the mace.
- PR 9: "El muro oeste" (西墙) and the Maczuga as "狼牙棒" also in the title and description of the Falaise map.
- herramientas/i18n.py: when extracting, each language keeps its own "_info", the era names of mods are collected as translatable texts, and texts that a mod translates are no longer moved to "_obsoletos".

### Tests

- pruebas/test_149_tutorial_destructor.py, test_149_caja_suministros.py, test_149_actualizacion_completa.py, test_149_paracaidistas_1941.py, test_149_china.py, test_149_menus_rapidos.py and test_149_descarga_parcial.py.
- Each test uses its own factory options in a temporary folder (FRENTE_CONFIG variable): a network test saved the last port in the player's data/config/opciones.json, and some tests inherited options changed by others.

## 1.4.8, 2026-12-13

### Poland at war (issue 4)

- Four new armies, with weapons, vehicles, ranks and names of their period (herramientas/datos_polonia.py, which only adds its own data and can be run as many times as needed):
  - Poland (1939): Karabinek wz. 29 rifle, wz. 98 carbine, the Mors wz. 39 as a rarity, the rkm wz. 28 automatic rifle, the wz. 35 "Ur" anti-tank rifle, the Vis pistol, the ckm wz. 30 machine gun, the wz. 36 grenade launcher; the 7TP tank, the TKS tankette, the Łazik, the PZL P.11c fighter, the PZL.37 Łoś bomber, the 40 mm Bofors, the 75 mm wz. 97 gun and the destroyer ORP Błyskawica. It had no standard-issue submachine guns or sniper rifle: the game does not invent them.
  - Poland in the West (Polish Armed Forces, with British equipment): Sherman V, Sherman Firefly, the Hurricane Mk I of No. 303 Squadron and the Boys anti-tank rifle of Tobruk. No Churchill, which II Corps did not use.
  - Poland, 1st Polish Army in the East (with Soviet equipment): Mosin and its M44 carbine, PPSh, DP-28, T-34-85, IS-2, Yak-9 and Il-2.
  - Germany (1939-1940): MP 38, MG 34, PzB 39 anti-tank rifle, Flammenwerfer 35, Panzer II, Panzer 38(t), Sd.Kfz. 231, Stoewer Kfz. 1, Bf 109 E, He 111, Do 17, Flak 30 and the training battleship Schleswig-Holstein. No Panzerfaust, MP 40, Panther or anything later.
- Eighteen new historical maps: Westerplatte, Mokra, Wizna, Warsaw 1939, the Bzura, Kampinos, the Battle of Britain, Gazala, Piedimonte San Germano, Ancona, Bologna, Falaise and Hill 262, Driel, Breda, Lenino, Kołobrzeg, Siekierki and Charlottenburg in Berlin.
- Five new campaigns, written with the research in adjuntos/investigacion_polonia (Polish and English sources: IPN, Wikipedia, museums): "September" (1939), "The 303" (the Battle of Britain in a Hurricane), "Anders' Road" (from Tobruk to Bologna, with Monte Cassino), "The Mace" (Maczek at Falaise, Driel with Sosabowski's paratroopers, and Breda) and "From Lenino to Berlin" (the 1st Polish Army). Each one in Spanish, English and Chinese.
- The "Resistance" mod, version 1.2: the campaign "Sixty-Three Days" about the Warsaw Uprising (from W-hour to the escape through the sewers of Mokotów) and five new Warsaw maps: Wola, the city centre, Krakowskie Przedmieście, Czerniaków and Mokotów.
- Polish squads where they really were: with the British at Tobruk in October 1941 (the Carpathian Brigade) and with the Soviets in Berlin's Tiergarten on 30 April 1945 (the 1st "Kościuszko" Division).
- Six new operations (September 1939, the Bzura, the Poles in 1940 and 1941, II Corps in Italy, Maczek in 1944 and from Lenino to Berlin): there are now twenty-one.
- Wojtek the bear, of the 22nd Artillery Supply Company, is a Monte Cassino secret that you find by ear: he growls and snorts when you are near.
- New sounds, real CC0 recordings from Freesound: the bear, an airfield alarm bell and the roar of Polish soldiers. Credits in data/sonidos/packs/real_cc0/CREDITOS.md.

### The Chinese army (issue 5, idea by piano777wzy)

- Three new armies (herramientas/datos_china.py, with the same rules as datos_polonia.py: it only adds its own data and can be run as many times as needed). The research notes are in adjuntos/investigacion_china/china.md.
  - China (1937-1942), the National Revolutionary Army: Type 24 "Zhongzheng" and Hanyang 88 rifles, the ZB-26 light machine gun, the Type 24 machine gun, the Mauser C96 (pistol and, firing bursts with its stock, the "submachine gun"), the Shanxi Thompson, the bundle of grenades against tanks and the 82 mm mortar; the CV-35 tankette, the Vickers six-ton tank, the T-26, the Curtiss Hawk III fighter, the Martin 139 bomber, the cruiser Ning Hai, the 37 mm Flak 18 and the 75 mm Bofors mountain gun. No standard-issue carbine or scoped rifle (the marksman carries a hand-picked Type 24) and no light vehicle.
  - China (X Force, Burma), trained and armed by the United States at Ramgarh: M1917 Enfield, M1 carbine, Thompson, Bren, bazooka, M3A3 Stuart, M4A4 Sherman and P-40.
  - Japan (1937-1938), because the built-in "japon" is the one of 1941-1945: Arisaka Type 38, Type 11 and Type 96 machine guns, the naval infantry's Bergmann submachine gun, the Type 94 tankette, the Type 89 tank, the A5M, the G3M and the cruiser Izumo.
- The dadao sword is China's melee weapon. Each army can now have its own (the "cuchillo" slot in its weapon list in naciones.json); those that do not bring one use the usual knife.
- Six historical maps: h_shanghai_sihang (the Sihang Warehouse, 1937), h_taierzhuang (1938), h_changsha (1941-1942, with snow), h_yenangyaung (1942), h_hukawng (the Hukawng Valley, 1944) and h_myitkyina (1944). There are now 54 Second World War battles and 67 in total.
- Two operations: "Eight Years of Resistance" (Sihang, Taierzhuang and Changsha) and "The Burma Road" (Yenangyaung, Hukawng and Myitkyina). There are now twenty-three.
- The campaign "Eight Years" (data/campanas/cn_resistencia.json, script in herramientas/historia/campanas_china.json): six missions from 1937 to 1944 with five Chinese characters, in Spanish, English and Chinese. There are now twelve Second World War campaigns.
- The nation's sounds, among the 46 new ones: the roar of Chinese soldiers and the charge bugle, real CC0 recordings.

### Realistic physics

- Our own physics, with no external engine, deterministic and identical in the offline game and on the dedicated server. Data in data/datos/armas.json and vehiculos.json, written by herramientas/datos_fisica.py (idempotent; it has to be run again after the armies' datos_*.py tools).
- Real bullets (juego/simulacion/balistica.py and armas_sim.py): they are no longer instant rays. They fly at their weapon's real muzzle velocity, drop, slow down in the air following the G1 model and drift with the wind. Damage goes down with the energy they have left.
- The crack of a passing bullet sounds at its real point: its closest approach to your head. A crack if the bullet is supersonic; a whistle if it is subsonic.
- Material penetration: hedges, vegetation, wood, barbed wire and sheet metal are pierced with a loss of speed and damage; stone, brick, concrete, sandbags, the ground and water stop the bullet.
- Armour by faces (juego/simulacion/blindaje.py): front, side, rear and roof, with their thickness and the slope of the front plate. A very oblique hit, or one that does not reach the thickness, ricochets without damage, so flanking pays off. Penetration goes down with distance (except for shaped charges).
- Subsystems: a hit that gets through can break the tracks or the wheels (immobilised), the engine (less speed) or the turret (it turns more slowly). The engineer repairs it; if nobody does, the crew patches it up on their own in 35 to 60 seconds.
- Grenades bounce according to the ground (more on stone or metal, less on mud or snow) and then roll.
- The blast wave of large explosions knocks you down and pushes you up to 2 metres; grenades do not knock anyone down outside their radius.
- Wind (juego/simulacion/clima.py): one wind per match that depends on the weather, changes slowly and gusts in storms. It moves parachutes, smoke, bullets, mortar, artillery and bomb shells, and planes and helicopters.
- Ground vehicles (juego/simulacion/vehiculos_fisica.py) with real mass and slope: uphill they accelerate less and downhill they speed up. Grip depends on the ground and the mud; fast and turning they skid a little and correct themselves, without rolling over or spinning out. Collisions are shared out by mass (the heavy one pushes the light one) and bumps and craters jolt the suspension.
- Bombs and shells dig craters in soft ground, which serve as cover.
- The aim assist and the bots correct for drop and lead (balistica.punto_de_mira): they aim higher at long range, ahead of a running target and into the wind.

### Realistic 3D sound

- New submenu in Options, Sound and music, "Realistic 3D sound", with each part separately: mix profile (tactical, realistic or war tapes), Doppler effect, high frequencies that fade with distance, hearing that follows the sight and the plane's roll, realistic echo by location (reverb by room, with a crossfade when you go through a door), echoes from nearby walls, echo recorded in real places (convolution), cockpit and armour, large sources and muzzles that point, occlusion by material, ambient sounds anchored in the world, wildlife that falls silent with gunfire, passing bullets, layered explosions, weapon details (exact rate of fire, last rounds, hot barrel, casings by surface) and vehicle details, footsteps in mud, clothing rustle and going prone, concussion and ringing in the ears. Everything is on by default except the ringing.
- Echoes from nearby walls (juego/audio/reflexiones.py): your footsteps, your shots, the click of the cane (Alt+Q) and the voices next to you come back from walls less than 15 metres away, according to their material. An open door is a gap from which nothing comes back.
- Anchored ambiences (juego/audio/ambiente_mundo.py): the surf on the real shore, the leaves in the treetops, the front from where the fighting is and the rain depending on where you are.
- Echo recorded in real places (convolution): the game ships five impulse responses in data/sonidos/ir. Church: St Andrew's Church; bunker: the R1 nuclear reactor hall in Stockholm; tunnel: Innocent Railway Tunnel in Edinburgh; forest: Wheldrake Wood in York (these four from OpenAIR, University of York, CC BY 4.0); armoured vehicle cockpit: the inside of a lift (Freesound, CC0). Authors, changes and licences in data/sonidos/ir/CREDITOS.md and in LICENSES_en.md. Where there is no recording, the calculated echo is still used.
- Head tracking with OpenTrack (juego/audio/seguimiento_cabeza.py), submenu "Head tracking (OpenTrack)": output "UDP over network", address 127.0.0.1 and port 4242, with a webcam or headphones with a gyroscope. Only the hearing turns, never the weapon. Off by default. A ready-made package is a separate download (OpenTrack 2026.1.0 portable, webcam, Android phone or iPhone app, Pause key to center and automatic start with the game): https://xebolax.synology.me/FrenteSonoro/OpenTrack-para-FrenteSonoro.zip
- Listening mode: holding the 7 key while still and crouched or prone lowers the ambience and distant combat and raises nearby footsteps, reloads and rustles. On the controller it has no default button: assign it in Options, Controller, Buttons on foot.
- Options, Controller, "Environmental vibration": the controller vibrates with bullets that graze you (more on their side), ricochets off your armour, the blast wave, your vehicle's bumps and crashes, the plane's buffeting before a stall and a deep rumble when an enemy tank is less than 50 metres away. On by default.
- 46 new sounds with real CC0 recordings from Freesound. The realism ones are added by herramientas/sonidos_realismo.py, each with a fallback sound: bullet crack and whistle, ricochets and penetrations on armour, casings and grenades by surface, falling debris, shrapnel, blast wave, suspension, skids, a coughing engine, ammunition cooking off, wind on the fuselage, wildlife, rain on the roof, the leaves and metal, waves, clothing, going prone, bipod, last rounds in the magazine and a hot barrel. The other three are the Chinese roar and bugle and a crowd on the shore. The built-in catalogue now has 382 sounds. Credits in data/sonidos/packs/real_cc0/CREDITOS.md.

### Instant sound settings (forum)

- On the forum people reported that the game froze for up to 50 seconds when changing the pack or the equalization, sometimes with a horrible sound loop. Now "Sound pack", "Equalization", its strength and the per-ear treble of the stereo engine are applied in the background (Banco.recargar in juego/audio/sonidos.py): worker threads read, decode and equalize, and the main thread puts the keys in little by little, each one with all its takes at once. The menu keeps responding and no key is left without sound.
- The voice tells you when it starts ("Loading the pack...", "Applying the equalization..." or "Applying the per-ear treble adjustment..."), every 25% if loading takes more than a second ("50% loaded.") and when it finishes ("Pack loaded.", "Equalization applied."). When a pack finishes, the accept sound plays. This also applies when changing profile and when going back to the factory options (App._revisar_sonidos).
- Anything that was playing in a loop (engines, ambiences) keeps the previous sound until it starts again: OpenAL doesn't allow deleting a buffer that is playing, so it is deleted when its source releases it.
- Equalization is much faster: it uses a fast-length FFT (factors 2, 3 and 5) and the calculation takes 2 to 7 times less with the same curve (less than 0.5 dB of difference). With the OpenAL engine, the bank keeps the samples without equalization, so changing it no longer reads the disk again; the stereo engine does reread them, but in the background.
- Startup is faster: each sound folder is read only once (os.scandir) and OpenAL no longer keeps a second copy of each sound (about 270 MB less).
- "HRTF binaural", "Sound engine" and "3D sound output" are still applied when you reopen the game.
- New tool for developers: herramientas/medir_opciones_sonido.py times each option in Options, Sound and music (and its submenus) with the real engine and without playing sound: how long it takes on the main thread, what it leaves in the background and the longest frame. It uses temporary options and doesn't touch yours.

### One shot per take (forum)

- On the forum people reported that the MP 40 and the StG 44 sounded like a burst with a single shot, and that on automatic the bursts overlapped. Since 1.4.8 the game plays one take per shot, at the weapon's rate of fire, so each take has to be a single shot.
- 124 recordings of the real pack (data/sonidos/packs/real_cc0) and of the mods' real packs have been trimmed to a single shot, with their echo tail (recipes in herramientas/sonidos_cc0; credits updated in each CREDITOS.md).
- New recordings, also CC0 from Freesound, for the Bren, the M60 and the Type 99.
- 13 machine guns of the "Generated sounds" pack (the default one, data/sonidos/serie) sounded like a retro 8-bit machine gun: fixed.
- Recordings that were voices instead of sounds (forum, tyrion-lannister), found by searching every real recording for stretches of speech: the PTRD shot (also used by the "Ur", the PzB 39 and the Boys) was its author saying the name of the Lahti L-39 in Finnish, and is now a real .50 calibre shot; one of the three takes of the Browning M1919 was an announcer's "eh", and has been removed; in the "La resistencia" mod, one take of the Molotov cocktail was someone saying the word; and in the Korea mod, the MiG-15 cannons were a burst with a man talking underneath, and are now a single shot from a 30 mm automatic cannon. The removed takes are in herramientas/sonidos_cc0/descartados/voces_148.

### Anti-personnel mines (forum)

- The engineer carries anti-personnel mines in slot 4, after the anti-tank mine (data/datos/clases.json). In the Second World War, each army has its own: the German S-mine 35 (the Allies' "Bouncing Betty"), the American M2 bounding mine (also the Marines and the Chinese X Force), the Soviet POMZ-2 (also the Polish 1st Army in the East) and a generic one for the other armies. In Vietnam, the engineer also carries the generic one in that slot.
- They go off when an enemy on foot steps on one or trips the wire; vehicles don't set them off, and neither do teammates. They use the anti-personnel mine logic the game already had (armas_sim._mina_antipersona). They count towards the limit of six mines placed and the mine detector finds them.
- They are added by herramientas/datos_minas.py (idempotent; it runs after datos_segunda_guerra.py, datos_polonia.py and datos_china.py, which rewrite naciones.json).

### Keys

- The 6 key is now "Weapon or slot 6" (arma_6), because classes can have 6 weapons and the engineer does.
- Listening mode moves to the 7 key, held down.
- In the editor, classes accept 6 slots (editor/modelo.py and editor/plantillas.py).
- teclas.html, teclas_en.html and teclas_zh.html, up to date.

### Tab, only in range (forum)

- New option in Options, Gameplay and aids, next to "Aim assist": "Tab only picks enemies within range of your weapon" (juego.tab_solo_a_tiro, off). With it, Tab only goes through the enemies your weapon in hand can reach.
- If none are in range, it says so: "3 enemies in sight, but none within range: your weapon reaches 50 metres".

### Clearer statistics (forum)

- Where it said "kills" and "deaths" it now says "enemies killed" and "fell N times": on the scoreboard (M and Shift + M), in the summary at the end of the match and in the profile.

### Engine

- Squads from another army inside a team: in the map file or in the mission script, equipos.X.aliados = [{"nacion": ..., "proporcion": 0.3}]. Those squads carry their own weapons, names and ranks, battle cry and, if there are any, voices. The player's squad is always from their own army. The soldier keeps their nation (Soldado.nacion, "nac" in the snapshot) and Simulacion.nacion_de returns it.
- New mission template "Air interception": shoot down planes and withstand the attack. Map files accept "escuadrillas" (extra planes next to each team's runway).
- A map's secrets can have a "sonido": it plays from its spot when you are less than 60 metres away, and when you find it.
- An army's voices in its own language, whatever the game's language, in data/voces/nacionales/<nation>_<n>/ (for the Polish voices the community is preparing). A soldier's radio messages use their national voice if it has that phrase.
- A vehicle with an empty value in the map file ("tanque": "") is no longer placed, even if the army has one. A campaign script can change the vehicles and the allies of a single mission ("vehiculos" and "aliados").
- herramientas/crear_campanas.py keeps the translations into other languages already in data/campanas (Chinese) as long as the Spanish text does not change.
- Snow can be chosen as a mission's weather in the editor (editor/modelo.py, CLIMAS).
- The bots' machine-gun nests, jeeps and anti-aircraft guns no longer fire at tanks: their bullets would ricochet (juego/ia/bots.py).

### Languages

- Simplified Chinese, contributed by the community (pull requests 2 and 3 by gxmygm-stack): full catalogue, the campaigns, the mods, the seven manuals, the LEEME files and README_zh.md. A Windows in Chinese starts the game in Chinese.
- Anything missing in a language comes out in English, not Spanish; Spanish is the source and is always complete (i18n.cadena and i18n.de_dict). This applies to texts, campaigns, voice phrases, challenges, the glossary, the manuals and the mods' LEEME files.
- Documentation in English: the seven manuals (manual_en.html, teclas_en.html...), CHANGELOG_en.md, CONTRIBUTING_en.md, the LEEME_en.txt files in each folder and docs/mods_en.md, packs_en.md, traducir_en.md and HELP_en.md. And in Chinese, CONTRIBUTING_zh.md.
- Translated into English the names that came in with pull request 3: ranks, campaign characters, objective zones and "Bot {n}".
- English: "Switch weapon only when out of ammunition" said "only when out of ammunition"; it now says "automatically when you run out of ammunition".
- herramientas/verificar_docs.py does not check the key names in the translated manuals (which write them in their own language), but it does check their links.
- Chinese corrections (pull request 6 by gxmygm-stack): punctuation of the mod information and licence endings.
- Translatable separators (pull request 7 by gxmygm-stack): the mod states, the war-era suffixes and the menu separators go through the catalogue.
- herramientas/i18n.py now collects the GRUPOS and ERAS tables (the eras) and the mod cards (name, description, author and licence of each mod.json, even if the mod is disabled), which used to come out in Spanish in English too.

### GitHub

- Issue templates (bug, improvement, sounds or voices, translation) and a pull request template, with the donation link, as in Puerto Bravo. CONTRIBUTING explains in the three languages that contributions with code are appreciated and that AI-made requests that bring no code will be closed.

### Tests

- test_148_idiomas.py (the English fallback, the complete catalogues and that every manual and LEEME has its translation) and test_148_polonia.py (the armies, the allied squads, the interception and the secrets that make sound).
- test_149_fisica.py (ballistics, penetration, armour, subsystems, grenades, blast wave, wind and vehicles), test_149_audio.py (3D sound realism, the echoes, OpenTrack and listening mode) and test_149_china.py (the three armies, the maps, the operations and the campaign).
- test_149_ajustes_rapidos.py (the fast equalization, the same as before, the background loading with its messages and that no sound is left without a buffer) and test_149_foro.py (the engineer's anti-personnel mines, the Tab option and the statistics).
- compilar.py deletes after the self-tests everything the build never copies (the self-tests left three match replays in data/repeticiones) and stops if any personal or test file is left before creating the ZIP (comprobar_limpio).

## 1.4.7, 2026-12-12

### Bots no longer crash their vehicles (forum)

- Measured with herramientas/jugar_automatico.py (which now counts crashes and scrapes per vehicle and by what they hit, and accepts --semilla): in 8 identical 15-minute matches, land vehicle and boat crashes went from 938 to 7 (from about 1.7 per minute driven to 0.03), and the bots capture more flags.
- Drivers look ahead (further the faster they go): they brake, try to swerve 20, 40, 60 or 90 degrees, brake on tight bends, follow the vehicle in front and give way at crossings. To get unstuck they reverse slowly and only if there is room behind, and then go around (bots._conducir, _hueco).
- Vehicle routes see the trees and go around large obstacles, and do not cut corners (navegacion.paso_campo_recto). Tanks also crush fir trees and bamboo.
- Fixed: a helicopter that brushed a tree or a roof while landing took damage on every tick and was destroyed in less than a second. Now it stops and climbs a little, with no damage.
- Bot helicopters take off vertically, fly above whatever is ahead of them (terrain, roofs and treetops), choose a flat, clear spot to land and descend slowly; the transport helicopter waits for the troops at the base and takes them to the flag, and no longer zigzags next to it.
- Tests in test_147_bots_conducen.py.

### Sunday at Pearl Harbor (forum)

- New standalone mission, "Sunday at Pearl Harbor" (data/misiones/09_domingo_en_pearl_harbor.json): 7 December 1941, with the Marines, on the Bofors guns of Battleship Row. The Japanese planes (Zero, Val and Kate) take off from a runway on an islet in the bay and come out again when shot down; the bot Marines also man the guns. Objectives: reach Battleship Row, protect the battleship Arizona for five minutes, shoot down six planes and hold out two more minutes. Checked in simulation (you win by shooting down planes). Tests in test_147_pearl_harbor.py.
- The objective names of standalone missions ("the battleship Arizona") are translated (modos._nombre_objetivo).

### English, complete (English forum)

- The translation tool did not collect many texts the game says: the names of flags and towns on the maps and in the campaigns, the map secrets and zones, all fifteen operations, the commander's abilities, weapon progression, the dynamic war names, the generator's landscapes, mission objective names and the pieces of error messages ("An error occurred while…"). Now it collects them all (herramientas/i18n.py) and they are translated: the English catalogue goes from 4,216 to 4,803 texts, with none untranslated. Thanks to sandon, from the audiogames.net forum, whose completed catalogue was used to fill in part of it.
- Flag and secret names are translated when the map is generated: in English the game said "The enemy has captured El astillero". Generated operation names are translated piece by piece ("Operation Hammer of Dawn").
- Changing the language in Options takes effect at once (forum: after changing it, menus kept appearing in Spanish until restarting).
- The licences and credits have an English version (LICENSES_en.md), which the game shows when you play in English.
- Checked by going through every screen and two matches in English: out of 2,490 different sentences, none is left in Spanish except proper names and messages from Windows itself.

### Long-range aiming, the Garand and the M60 (forum: Def-Leppard)

- Fixed: the aim assist always aimed 1.2 metres above the ground, the chest height of someone standing. Against a prone enemy (chest at 0.25), T left the sight almost a metre above them, and at long range you never hit them even though the "locked" sound played. Now it aims at the chest according to stance, as the simulation counts it (ALTURA_PECHO).
- The "locked" sound no longer misleads at long range: besides the margin in the options, the sight has to be less than a metre and a half from the target at its distance (at 300 metres, 0.3 degrees). Before, it played with the sight 13 metres from the target.
- Your bullet is heard where it hits even if it lands far away (up to 500 metres), so you know whether you are short or long: before, impacts were only heard within 70 metres of you, and a distant miss made no sound. Option in Sound.
- The "ping" of the M1 Garand clip is heard every time it empties: the automatic reload started at the same instant and covered it, and it was only heard when you used up all your ammunition. Now it is louder and the reload waits for it to finish.
- The M60 in the Huey's door can be heard: when you fire from your vehicle, the engine and the wind duck for a moment (to 60 %) and your shot sounds louder. Between the rotor and the wind you could not tell when you were firing.
- Packs can give a sound to a specific weapon: cerrojo_<arma>, recarga_<arma>, vacio_<arma> or disparo_<arma> (for example cerrojo_mosin_nagant.ogg), with their takes; the game finds them by itself when loading the pack (Banco._claves_por_arma, Banco.de_arma). Explained in the packs guide.

### Campaign progress is no longer lost (forum)

- Fixed: campaign progress, its medals, the profile's completed missions and the last score in the sound lab were erased every time the game was opened again. They were saved correctly when you won each mission, but when the options were read at startup, the profile keys that were not among its factory values were thrown away, and the next save removed them from the file. It was not the update or the way the game was closed. Now the profile keeps everything the game records (config.CONSERVAN_TODO), and "campanas", "medallas" and "misiones_hechas" have a factory value. What was already lost cannot be recovered.

### The language is chosen automatically (as in Puerto Bravo)

- The language option is set to "Automatic" by default: at every startup the game checks the Windows language (GetUserDefaultUILanguage). Any variant of Spanish (es, es_ES, es_MX, es_US, es_419...) starts in Spanish; a language the game has a translation for starts in that language (the exact variant, such as pt_BR, or the one for its language); and if there is none, in English (i18n.elegir).
- Languages are not registered anywhere: they are the folders in data\idiomas (and in the mods) with their textos.json. A new folder is found and chosen automatically, and appears with its name in its own language even if it has no idioma.json (table i18n.NOMBRES_IDIOMAS).
- In Options, General, and in the first-run wizard, the language offers "Automatic, the Windows one" as well as each language. Anyone who had already chosen one keeps it.
- The tests set Spanish with FRENTE_IDIOMA, so they pass the same way on an English Windows.

### Knowing whether the target is in range (forum)

- When you pick a target with Tab, the game says "in range" or "out of range: your weapon reaches…". While aiming, "Target in range" and "Target out of range" when crossing the weapon's range (with a margin so it does not repeat at the edge); out of range the aiming tone sounds lower and the "locked" sound does not play. Option in Alerts, "Say whether your target is in range".

### Who gets into your vehicle (forum)

- When someone gets into or out of your vehicle, the voice says who and to which seat, or that they jumped: before, only the door sounded and you had to change seats to know whether the squad was inside. Option in Alerts, "Say who gets into your vehicle".

### Landing the helicopter (forum)

- Below 30 metres the altitude is said every 5 metres as you descend; below 12, what is underneath and whether you can land (water, too steep, too fast, or "you can land"), with the same rules as the simulation. I also says it in flight.
- Fixed: in the helicopter the aircraft stall alarm sounded non-stop (hovering is slow) and "Ground! Pull up!" on every normal descent. Now there is no stall alarm, and the ground warning only goes off if you descend so fast you would crash.
- When you jump from the helicopter the game says "You jump from the helicopter" instead of "from the plane".

### The menu that moved by itself (forum)

- Fixed: with a controller, a menu could scroll up or down endlessly without letting the screen reader speak. The left stick pushed at the end of a match moved the campaign menu as soon as it opened, and when the main controller was disconnected while another was connected, the wrong one was removed and the stick stayed "pushed" forever. Now, when you come back from a match, the menu waits for the stick to return to the centre; on disconnection the controller that left is removed and what was pressed is forgotten; if the stick stays tilted for more than about five seconds it stops and you are warned; and when you switch windows, the keys and the stick are forgotten and key repeat is cut.

### Tutorials make sense from the very start (forum)

- When a tutorial starts you spawn automatically at the base (in the landing one, in the landing craft) when the introduction ends: before, the spawn menu opened, with its "Spawn at: Allied base, 1 of 8", and beginners did not know they had to go down to "Spawn" and press Enter, so the tutorial did not start (Juego._aparecer_tutorial, the tutorial's "aparecer_en" field).
- The introduction says which tutorial it is and how it works ("I will give you one order at a time…") instead of "Free training".
- The step instruction is no longer lost: if an urgent alert emptied the voice queue before it was said, the tutorial went silent. Now it is requested again until it is heard (Tutorial._vigilar_instruccion).
- Fixed: when spawning in any local match without a commander (training, tutorials), the game requested the commander post on its own and said "The commander's radio is not available in this mode" with an error beep, cutting off what was being said. Now, if the game requests it and there is no commander, it stays silent.
- In a tutorial, the spawn menu (on respawn) explains how to use it, with keyboard or controller, and the day's events are not announced.
- No message is lost (forum): whatever interrupts (the response to a key, an urgent alert) no longer empties the voice queue, and if it cuts off halfway a message that was not a response to a key (an objective, a tutorial step, an alert), that message is said again right afterwards, without being repeated in the history (Voz._rescatar_cortado). Only the silence key removes everything.
- The recorded headquarters radio no longer plays over the screen reader: if the screen reader is speaking, it waits for it to finish; and the match introduction waits for the starting radio to finish (before, they played at the same time).
- While the screen reader is speaking, effects and radio are lowered for the whole message (before, only for the first 4 seconds).
- New tests in pruebas/test_146_mando_tutorial.py.

### No waiting between messages

- The game assumed a slow screen reader (15 characters per second) and waited that long before saying the next message: with a fast screen reader there were silences, and when a tutorial started the first order took about 25 seconds. New option "Pace of your screen reader" (slow, normal, fast or very fast; by default, fast, 30 characters per second). Setting it too low loses nothing: whatever does not interrupt is queued in the screen reader itself. With the Windows voice, its speed is used.
- When a tutorial starts, the introduction is short ("Tutorial 1. Movement and orientation, on foot…"), you spawn as soon as it starts being spoken, and "You spawn at…" comes after it without cutting it off: the first order arrives after 6 or 7 seconds.

- A message you cut off yourself by pressing a key is no longer repeated afterwards: if you pressed Q right after hearing "Press Q", the instruction played again even though you had already done it. Only what is cut off by a game emergency ("Grenade!") is repeated, and at most once: the heading said when turning with the arrows cut off step 1 and queued it again with each arrow. And when you complete a tutorial step, its instruction is removed from the queue if it had not been said yet (Voz.retirar).
- The automatic radar (Options, Alerts; the "First time" profile sets it every 20 seconds) stays silent if there is nobody around (before, it repeated "No contacts" every time), waits its turn without cutting off what is being said, and does not play in tutorials.

- When you complete a tutorial a menu opens: go on to the next one, keep practising there, or go back to the list of tutorials (with the completed ones marked). The last one congratulates you if all are done and offers to go to the main menu (tutoriales.menu_final). In a tutorial's pause menu, "Back to the tutorials" is above "Leave the match". Tests in pruebas/test_147_fin_tutorial.py.

### Grenades like the real thing (forum: Def-Leppard)

Data from the US Army grenade manual (FM 3-23.30) and from the data sheet of each model.

- Real range by stance: standing, each grenade's own range (Mk 2, 30 metres; M26, 40; German stick grenade, 40; F-1, 35; Mills, 27; SRCM 35, 25...); crouching, 80 %, and prone, half. Before, all of them left at 17 m/s and reached about 19 metres.
- With a target chosen, the grenade goes towards it in a 40-degree arc, with a realistic error; if it is out of range, the game says so with the distance and the grenade is not used up. With no target, it lands in front: at three quarters of the range when looking straight ahead, further or closer depending on the sight (armas_sim._lanzar_granada, field "alcance_lanzamiento").
- When you pick a target you can reach, the game says "within grenade range", and when your grenade lands it says how many metres from the target or from you it ended up; its fall can be heard even when it is far away.
- Real fuses and radii: Mk 2 and M26, 4.5 seconds; Mills, 4; F-1, 3.8; the Italian SRCM 35 explodes when it touches the ground ("impact"). The M26 wounds at 12 metres and the Mk 2 and the F-1 at 10.
- The grenade rolls a little when it lands, more downhill; against a wall it stays at the foot of it.
- The parapet of nests and fixed emplacements stops shrapnel from outside (25 %); if the grenade lands inside, it does more damage (130 %).
- The 40 mm grenade of the M79 arms at 14 metres: closer than that it hits without exploding, and you are warned.
- If your own grenade lands very close, the warning says it is yours ("Your grenade has landed very close!").
- Bots throw their grenades towards their enemy with the same calculation.

### Tutorials to handle everything, in order

- Twelve numbered and grouped tutorials (on foot, on land, in the air, at sea and the battle); when you complete one, the game says which is next.
- New: "Your weapons and grenades", "Fixed weapons: the nest and the anti-aircraft gun", "Bombing from the plane", "Helicopters: the Huey and the Cobra" (in the Vietnam War) and "The destroyer" (you start on its bridge). All of them with their text for the controller and checked with the tutorial robot.
- Tutorials can choose the armies ("naciones"), start on board a vehicle ("empieza_en") and replenish grenades ("reponer_granadas"); the steps count from when they start (Tutorial.nuevo).
- Fixed (forum): the step about the grenade that does not reach asked for the 45-metre target, which is to one side of the base and is not offered by Tab (only targets in front are chosen). Now it is the 60-metre one, which is in front, and the step says how to get closer: face it with T, move forward with W and pick it again until you hear "within grenade range".
- Fixed (forum): what the tutorials ask for can be found. All twelve were reviewed, step by step, with what is heard in the B list and with Tab on spawning:
  - The B list had only the six nearest free vehicles; a base has more and the howitzer or the nest were left out. Now all those within 150 metres also appear, plus the nearest of each type.
  - The steps say the name each thing has in the list: "M2A1 105 mm howitzer" (before, "the artillery piece"), "American machine gun nest", "Bofors 40 mm anti-aircraft gun", "Willys MB Jeep", "M4 Sherman" (before, "a tank") and "P-51 Mustang". In the landing, "choose the nearest beach" (there are nine "The Beach").
  - Training and the tutorials put a machine gun nest in your base: the only one on the training ground was at a flag, 365 metres away (Entrenamiento.poner_nido).
  - When spawning at the training base, a point is chosen from which the 15, 30, 60 and 120-metre targets are in front, in sight and more than 10 metres away: from some points of the base ring the 15-metre one was to one side or right next to you and Tab did not offer it (Entrenamiento.aparicion_buena).

### The target that hides (forum)

- If the enemy you have chosen can no longer be seen (almost always because they crouch or go prone when they hear your shots, and at long range they can no longer be seen: standing they can be seen up to 260 metres, crouching up to 170 and prone up to 70), the game says so. Before, the aiming tone silently jumped to another target and it seemed they had been taken down without the kill sound, and then Tab found them again in the same place. Now the tone goes silent, the target is kept and, if they show themselves again, you are told "Your target can be seen again" (PantallaJuego._estado_blanco). New test in pruebas/test_147_blanco_oculto.py.

### The anti-aircraft gun sounds like a real one

- New sound: single shots from a real autocannon, the 30 mm Mk 46 (a US Government recording, public domain), each with its echo. Before, it was an old, dull film recording, and two of its three takes had two and three shots: since the game plays one take per shot, the bursts overlapped.
- Real rate of fire: the 40 mm anti-aircraft gun, like the Bofors, fires 2 rounds per second (about 120 per minute), not 4; each shell does more damage (110 instead of 60; against vehicles, 130 instead of 70), so against aircraft it performs about the same. The M42 Duster has two 40 mm guns and fires 4 per second ("canon_antiaereo_doble").

### Profiles and updates (forum)

- The profiles say what they change in the controls: "Experienced blind player" makes you always run (Shift to walk), and "One hand" and "Tremor" turn on sticky modifiers. People who chose them in the wizard did not know why their soldier always ran or why they heard "Control latched for the next key". The descriptions and the manual explain it, along with where to change it.
- The first time in each session that "… latched for the next key" is heard, the game explains that these are the sticky modifiers and where to turn them off.
- Updater: the new version has 3 minutes to confirm that it starts, instead of 1. The first time it opens, the antivirus may scan its more than 500 MB and take more than a minute; the game then went back to the previous version and asked to update again (ESPERA_SALUD). This applies to updates made from this version onwards.

### Helicopter

- In the last 12 metres the helicopter descends slowly by itself (3 m/s): holding "descend" set it down at 8 m/s and it crashed, and you had to tap the key.

## 1.4.6, 2026-12-12

### Tutorials with a controller (forum: Byron Aguilar)

- Players using a controller hear each tutorial step with their controller's buttons, with their names (Xbox, PlayStation, Nintendo or by position) and with the buttons they have assigned in Options, Controller; the sticks and triggers follow the chosen scheme (left-handed, one hand, D-pad). Actions without their own button are explained with the list of all actions. The controller text is used when the last thing touched was the controller, and the keyboard text when it was the keyboard (App.con_mando, Mando.t_uso); if someone switches halfway, the step is repeated with the right one when they ask for it.
- Every step can be done with the controller: changing weapons with the next weapon button counts for the "take out the pistol" step, and turning and braking the jeep with the stick counts for the driving step.
- When a tutorial starts with a controller, the game says how to repeat the step (View button and D-pad left) and where to find "Ask for a hint".
- The flight assistant obeys the controller: each push of the stick to one side changes the desired heading by 15 degrees, and forward or back changes the altitude by 25 metres, like the arrow keys; before, with the assistant on, the controller did nothing.
- "Leave your body", chosen in the list of all actions, works the first time (choosing it is the confirmation), and the "press F11 again" warning does not name the key to people playing with a controller.
- The button help says that the status is heard with the View button alone.
- New tests in pruebas/test_146_mando_tutorial.py.

## 1.4.5, 2026-12-12

### Weapons with their real rate of fire and name (forum: Def-Leppard and tyrion-lannister)

- The rate of fire of automatic weapons was lower than the real one: the simulation advances in steps of 1/30 of a second and the next shot counted from the step in which the previous one was fired, so the MG 34 (840 per minute, one every 2.1 steps) fired one every 3 steps, 600 per minute, and the MG 42 dropped from 1,200 to 900. Now, with sustained fire, it counts from the exact time the shot was due (armas_sim._siguiente_disparo) and the average rate is the weapon's.
- Rates of fire and magazines checked against the historical ones: MG 42 1,200 per minute (before 1,080), Type 99 light machine gun 810 (450), Type 92 450 (420), M2 carbine 750 (540), Bren 510 (480), DShK 600 (540), Maxim M/32-33 840 (660); 20-round strips for the Breda 37 (40), MAC 50 with 9 rounds and High Standard HDM with 10.
- Each nest has its own machine gun: the Vickers nest mounted a tank Besa, the Maxim one a DT, the American one and the M60 one a .50 calibre M2, and the Italian one a tank Breda 38. Now Browning M1919, Vickers, Maxim 1910, M60 and Breda 37.
- Air-cooled machine guns in nests and emplacements overheat: about 150 shots in a row and the barrel glows red; it does not fire until it cools down (about 15 seconds). You are warned at 80 % ("fire in short bursts"), when it is red hot and when it cools down. Water-cooled ones (Maxim, Vickers, MG 08, Browning M1917) last almost without limit, like the real ones ("refrigeracion" field in armas.json).
- The tutorials gave generic weapons ("Sniper rifle", "Pistol"): the training ground had no armies. Now it is American against German, with real weapons and vehicles (Garand, Thompson, Willys, Sherman, P-51...).

### Aiming and controller (forum: Def-Leppard)

- With a controller, on foot there was no way to face the target: the keyboard's T had no button. Now D-pad up chooses the next enemy in sight and turns you towards them, raising or lowering the sight to their height (option "Face the target when choosing it with the D-pad", mando.encarar_al_elegir, on by default). With no target, the sight goes back to level; the keyboard's T does the same.
- The right stick raises and lowers the sight, but did not say where it ended up: when you release it, it says "aim 12 degrees up" or "aim level", just like the keyboard arrows. In a turret, the gun angle.
- Leaving an enemy badly wounded on the ground sounded like a kill and nothing was said. Now the game says "Enemy badly wounded on the ground: not dead yet"; kills are still announced with the name.

### JAWS (forum: tyrion-lannister)

- With JAWS, the arrow keys did not turn inside the match and the game said the heading non-stop: JAWS captures the arrows with its keyboard hook and resends them, pressed and released, over and over. Now, only when speech goes through JAWS: (1) the game installs its own low-level keyboard hook (WH_KEYBOARD_LL, juego/interfaz/gancho_jaws.py), which Windows calls before JAWS's because it is the last one; it only checks which arrows are really down (it discards the resent ones, marked LLKHF_INJECTED) and lets every key through, so JAWS works as before; (2) as a fallback, if JAWS gets in front, lightning-fast presses are treated as held while they keep arriving (teclado.RetencionLector); (3) the heading and the sight elevation are said when you really stop, not on every repeat. With NVDA, Narrator or the Windows voice nothing is installed. With another screen reader that does the same, it can be turned on in Options, Controls and automation, "Arrow keys resent by the screen reader".

### Combat realism (forum: tyrion-lannister, Geralt de Rivia and Def-Leppard)

- The teammate next to you shouted "Contact!" as soon as anyone on your team saw an enemy, even if they were hundreds of metres away and he saw nothing. Now only someone who has the enemy within 150 metres shouts.
- Several teammates calling for a medic at the same time were all announced one after another (vigilar_voz flagged it in "The Last Trench"): now the screen reader says it once every 5 seconds, and the shout still plays from each one.
- A bot's land vehicle that got stuck (supply trucks above all, on a slope or against a building) left the driver sitting forever; if he was a squad leader, his men waited for him with "follow me" and nobody went for the central flag: the match ended in a stalemate. Now, after 20 seconds stuck (counted with the simulation clock), he gets out and continues on foot (Comandante._atascado). On the training ground, 10 bot matches in a row all finish; before, 2 out of 11 ended in a stalemate.
- In rescue, sabotage, infiltration and other missions, flags were captured and announced even when they had nothing to do with it. Now a mission only has flags if some objective is to take or defend them; if not, the points on the map are places, and O says that K gives the objective.


### Ammunition (forum: "I fire, I reload and the ammunition stays the same")

- The ammunition crates at the base (50 m) and at your own flags (18 m) restored one magazine of each weapon and one grenade every 2 seconds, without saying anything: you threw a grenade or reloaded near the base and moments later everything was back, as if the ammunition never went down. Now they restore one magazine every 4 seconds and one grenade, mine, charge or rocket every 10, start counting when you arrive, and the game says so when it starts ("Base ammo crate: you are getting ammunition back") and when it finishes ("Ammunition full"), with the ammunition sound (Simulacion._reponer_en_caja).
- The grenade limit when restocking was the weapon's (4) and not the class's: the scout, who carries one, ended up with four. Ranura.tope, Ranura.maximo and Ranura.reponer() (juego/simulacion/entidades.py) are now the only way to restock: crates, commander supplies, equipment from the fallen and the medic's box.
- Commander supplies said "You hand out ammo" to whoever received them, and a fallen soldier's equipment said two sentences. Now all of them use the "reabastecido" event with its alert.

### Sound

- The BAR (and mod weapons that use its sound) sounded like a voice saying "five": it was a film recording from the 1930s to 1960s (craigsmith, "R12-04-Browning Machine Gun"). Now it uses the .308 recording (Christian.Combrinck, CC0), 5 % lower and 0.9 seconds long. Credits updated.
- Bombs: when releasing one, the pilot heard the bomb's whistle inside their head and those on the ground heard it up above, in the plane; the whistle that follows the bomb as it falls only reached the enemies. Now the pilot hears the release hook opening, and the whistle travels with the bomb for everyone underneath, on both sides. The explosion of bombs (and of artillery) is heard from much further away: from the plane it sounded like a weak thud, a few seconds later, when releasing the next one.
- The engine and wind of your own vehicle drop by half while the screen reader is speaking, and your own plane's engine sounds a little quieter: on take-off it covered the screen reader.
- The beacon always sounds at 18 metres at most, in the direction of the next point (the rhythm gives the distance): in a landing craft or a plane, with the point hundreds of metres away, your own engine covered it.

### Wounded

- A bot that pressed "use" for something else (getting into a vehicle) next to a badly wounded soldier grabbed him, and the next "use" let him go, over and over: "You are dragged to cover", "They let go of you"... up to 17 times in a row. Now a bot only grabs the wounded soldier it has decided to rescue (Soldado.agarrar_a, set by the doctrine). It was found by herramientas/vigilar_voz.py, which no longer counts falling and spawning again as a flood.

### Controller

- New option "Invert the plane stick" (mando.invertir_avion), separate from the one for the keyboard arrows. Anyone who already had the plane inverted keeps it inverted.

### Update notices (as in Puerto Bravo)

- "All set. The game closes..." was not heard: the game sent it to the screen reader and closed in the same frame. Now a waiting screen (EsperaCierre, juego/interfaz/pantallas.py) lets the screen reader finish, for at least 3 seconds and at most 12, without any key cutting it off, and only then launches the installer and closes. The notice also says which version it is updating to and that the options, profile and maps are not touched.
- When it reopened after updating, the game said nothing. Now it says "Game updated to version x. What's new is in the main menu, under Manual and help, What's new in this version." (actualizador.mensaje_tras_actualizar, with the --tras-actualizar flag that the installer sets). The installer's "correcta" result was no use: it is written after the new version confirms that it starts and would be read at the next startup.
- Tests in pruebas/test_145.py.

## 1.4.4, 2026-12-11

### Binaural sound with any device (report adjuntos/informe_steelseries_sonido_3d.md, proposal 4)

- Sound computed by the game: with ALC_SOFT_loopback, OpenAL Soft computes the binaural stereo and the game hands it to an SDL audio output opened with ctypes, which converts it to the device format (in 7.1, to the front channels). Option "3D sound output" (audio.salida_3d): automatic (direct, and if Windows gives no stereo with HRTF, computed by the game), direct or through the game. This way it works with SteelSeries Sonar and other headphones that Windows only opens in 7.1.
- No freezes or dropouts: pausing and closing the output is done through ctypes, which releases the interpreter (with pygame._sdl2 it froze on closing); changing the head is protected with a lock. Measured with 64 bots simulating at ten times the speed and 48 head changes: 492 deliveries on time (21.3 ms), none late.

### Downloading updates (as in Puerto Bravo)

- While a new version downloads, any key says how it is going: "42 percent: 180 of 430 megabytes.", and in the following phases whether it is checking, unpacking or preparing the installation. It still announces 25, 50 and 75 % on its own.
- Escape really cancels the download and waits for it to stop (before, it closed the waiting screen but the download went on and was never installed). Next time it resumes where it left off.
- Tests in pruebas/test_144.py with a simulated download.

### Route beacon (forum: jeep and aircraft tutorials)

- With a beacon towards something that moves (a vehicle, a teammate), "You've reached" was repeated every frame, about sixty times a second, interrupting itself: the screen reader "went crazy" and the tutorial could not be followed without removing the beacon with Shift+B. Now it announces once, stays quiet while you are next to the destination and guides you again if you move away (juego/interfaz/juego.py, _baliza; test in pruebas/test_144.py).
- Command and logistics orders from a fallen soldier (also before spawning) were carried out twice: when the input was received and again in the simulation step. "You are your side's commander" sounded twice. Now the input removes the ones it has already done (juego/simulacion/simulacion.py).
- herramientas/vigilar_voz.py: plays the 7 tutorials, the first mission of the 22 campaigns, the 35 standalone missions, historical battles and one map from each mod; tests the beacon towards every destination in the menu (arriving, staying, moving away, coming back, getting in and out of vehicles) and lets combat run, recording what is sent to the screen reader. It flags the same sentence 4 times in 5 s or more than 14 sentences in 2 s. Result: 79 matches, 931 destinations and 8,375 sentences, with no repetition at all.

### Volume (report adjuntos/informe_volumen_bajo.md)

- The master volume is applied at the end, on the OpenAL listener, after the mix limiter, which used to cancel out any increase; the final limit is set by the output limiter. Output level +6 dB and +3 dB of compensation for the binaural panning (OpenAL Soft volume-adjust).
- Master volume up to 400 % (also with F7 and F8, in steps of 25 above 100 %); by default, master and effects volume at 100 % and effects are lowered by 25 % while the voice speaks (before, 90 %, 90 % and 50 %). Anyone who had the old default values gets them raised once (audio.volumen_revisado_144); what the player chose is respected.
- Sound range (audio.alcance): realistic (the previous falloff), normal (default: twice the reference distance and a gentler falloff) or far, for shots, explosions and vehicles. A shot at 60 m sounds about 10 dB louder than before.
- Dynamic range is also in the first-time assistant.
- herramientas/medir_volumen.py: integrated loudness (ITU-R BS.1770, validated with the calibration signal) of a match or of a repeatable fixed scene, computed with OpenAL without playing. The scene goes from -27.4 LUFS (1.4.3) to -18.4 LUFS, with 0.001 % of samples at the ceiling; a test checks that it stays between -24 and -14.

## 1.4.3, 2026-12-11

### Old processors: the two numpy builds (as in Puerto Bravo)

- The official numpy requires a processor with the x86-64-v2 instructions (SSE4.2, SSSE3, POPCNT...); on an older one Windows closed the game with code 0xC000001D. The compiled game now includes two: lib\numpy, the official one, and lib_antiguo\numpy, the same version compiled without requirements (-Dcpu-baseline=none, without BLAS), which still uses the modern instructions when they are available.
- juego/nucleo/procesador.py asks Windows which instructions are available (IsProcessorFeaturePresent) before loading numpy and chooses; if the chosen one does not load, it tries the other, and if neither loads it says so aloud and in a dialog box and closes normally. The game, the server and the editor use it. FRENTESONORO_NUMPY=antigua or oficial forces one for testing.
- The wheel is in terceros/numpy_antiguo (the same as Puerto Bravo's, numpy 2.5.4 for Python 3.15); the build puts it in place with herramientas/poner_numpy_antiguo.py and also starts the compiled game with it forced. It only needs to be rebuilt if numpy or Python changes: herramientas/compilar_numpy_antiguo.bat (needs Visual Studio with C++).

### 3D sound (following what the first players reported on the La Sala de Juegos forum)

- With "HRTF binaural" turned on, the game asks OpenAL Soft for stereo headphone output (channels = stereo, stereo-mode = headphones in data/config/alsoft_frente.ini). With "7.1" USB headphones or Windows set to surround sound, OpenAL produced surround sound without HRTF: front and back sounded almost the same and the head type could not be changed.
- Behind cue (audio.realce_detras, medium by default): what sounds behind you arrives with less treble and a little quieter, as with a real ear.
- Up and down cue (audio.realce_altura, gentle by default): a small variation in pitch according to the height of each sound.
- "Head type (HRTF)" is also in Options, Sound and music, and the game says why there is no binaural sound when there is none (ALC_HRTF_STATUS_SOFT status).

## 1.4.2, 2026-12-10

### Music

- All the music of the game and the mods (83 pieces) generated with Google Flow Music (Lyria) from the project's prompts, one piece per prompt: the 14 built-in situations (with two or three pieces in menu, calm, tension, intense and air), Vietnam (the 8 situations and a new one, mar_vietnam, for the patrol boats), Korea, First World War and Ash (briefing, calm, tension, intense, stealth, air, victory and defeat, and sea in Ash) and the 29 pieces of the Second World War mods. It replaces the synthetic pieces, which are set aside without being deleted (herramientas/musica/retirada, outside the repository; they are recreated with generar_musica.py).
- Tool herramientas/importar_musica.py: trims silence, matches the volume to that of each situation, stitches the loop with an equal-power crossfade and saves to OGG; with --sustituir it sets aside the synthetic pieces in the folder.
- adjuntos/musica/PROMPTS_MUSICA: 77 tracks (34 before), with the situations that were missing in the mod eras (tension, stealth, air, sea and defeat) and a prompt for each piece of the Second World War mods.

## 1.4.1, 2026-12-10

### Fixes

- Escape after the key help (F1) no longer opens the pause menu: the auto-repeat of a key that has just opened or closed a screen does not count until it is released (juego/interfaz/app.py). This applies to all screens and menus.
- Each weapon always sounds the same: a weapon's variants came from different recordings and each shot seemed to come from a different weapon. Now the main take always plays with a pitch variation of ±1.5 % (juego/audio/sonidos.py `es_arma`, juego/interfaz/audio_mundo.py). New option "Different takes on each shot" (audio.tomas_variadas_armas), off by default.
- Tool herramientas/sonidos_cc0/una_toma_por_arma.py: for weapons, sets aside the variants that do not come from the same recording as the main one (109 in the game's pack and the mods).

### Documentation

- README.md and README_en.md rewritten: what the player finds and a complete section for programmers. Project published on GitHub.

## 1.4.0, 2026-12-10

All the proposals in the report adjuntos/investigacion_mejoras.md (except the Discord presence, which was dropped).

### Licence

- The code changes from GPL-3.0 to PolyForm Noncommercial 1.0.0 (LICENSE) and the project's own content to CC BY-NC-SA 4.0 (LICENCIA_CONTENIDOS.txt): use, modification and distribution for non-commercial purposes and crediting the project; it cannot be sold. Decision D26 in docs/decisiones.md.

### Orientation and combat (juego/interfaz/orientacion.py)

- "Where am I" with the nearest flag and front; status with posture, bleeding, tickets and squad; zones with descriptions (Shift+L) written in the map cards (`zonas` field, also in the editor).
- Radar with categories, range and number of contacts; enemy radar (Control+N) and object radar (Alt+N); turn to the next cardinal point (Control+C); directional scanner aimed without turning (Control+Q); cane with a chime for each type of obstacle (Alt+Q); scraping sound at dangerous edges and "you can do this here" alerts.
- Alerts when you have been seen and when you are being aimed at (juego/simulacion/avisos_jugador.py), "Take cover!" if artillery is about to land nearby, a sound when you lose the lock, a distance-to-target tone and moving to the next target.
- Death narration: who, with what, at what distance and from where (Control+M repeats it).
- Wounds (juego/simulacion/heridas.py): bleeding, bandaging (Control+F), seriously wounded soldiers calling for a medic, dragging with use, and medics who revive; bots bandage themselves, go to the wounded and do not shoot a wounded soldier on the ground.
- Brief, normal or detailed verbosity per channel (radio, objectives, combat, orientation) with an example when you change it; repeating a menu option after a while without touching anything.

### Sound and mixing (juego/audio/mezcla.py, propagacion.py)

- Priority bus with ducking, a voice limit per bus and a peak limiter (also OpenAL Soft's output limiter); "Reset accessible volumes" button.
- HRTF selector in the lab: the built-in one, three computed by the project and four measured ones from the SADIE II database of the University of York (Apache 2.0 licence; herramientas/convertir_sofa.py).
- Treble and volume adjustment per ear; sound propagation through doors, breaches and corners; suppression felt by the player (low-pass, breathing and heartbeat), configurable.
- 37 new sounds with a synthetic version and a real CC0 recording; no sound in the catalogue is missing any more. Real recording tools in herramientas/sonidos_cc0.

### Learning (juego/interfaz/pantallas_aprender.py, guia_partida.py)

- First-time assistant in eight steps, with F1 help on each option, which can be opened again from Options; F1 help on every option of every menu (a test checks it).
- Shooting range and listening challenges (where the shot comes from, what weapon it is, how far away, what vehicle) with medals; military glossary; repeat instruction (Shift+K) and hints (Shift+O); optional adaptive difficulty; aids that fade out on their own; anonymous log for testers and a guide for test sessions.

### Command, logistics and metagame (juego/simulacion/frente.py and its systems)

- Commander by radio with five abilities (artillery, smoke, reconnaissance, supplies, reinforcements), also the commander bot; rally points; supply trucks and forward outposts; field works at fixed points; predictable destruction of walls and parapets; changing weather with a weather report; chained operations over the historical battles (15) with continuity and audible reinforcements; round champion, secrets and anniversaries; flare and mine detector. Bots drive the trucks and set rally points.

### Network and community (juego/red, juego/comunidad)

- Positional voice chat and squad radio (Opus from pygame-ce or IMA-ADPCM), tested with the dedicated server and four clients; text chat with voice per channel; server browser (local network and optional public list); per-server rules, map voting and administration; cooperative play against bots (waves, missions, campaigns and operations); leaderboards, clans, ranks per army and era variants; replays and spectator mode; persistent war; events and a "Beginners" tag; "Everyone blind" rule.

### Mods

- The ten example mods include described zones, operations, a commander for their era, their own weather, ranks, events, secrets and glossary; the new systems read from the mods (docs/mods_en.md, "What is new in 1.4.0 for mods").

### Fixes

- The end-of-match screen used the application before it had it.

## 1.3.1, 2026-12-10

### Fixed

- The compiled game took about 40 seconds to open: it prepared the "radio" version of the 1183 voices all at once and read all the sounds one by one. Now the radio version is prepared the first time it is heard, and sounds and voices are read in parallel (`leer_en_paralelo` in `juego/audio/motor.py`): loading goes from about 38 to about 4 seconds.
- The Historical battles, Quick match and Missions menus took almost a second per key in the compiled game (they reread and decrypted all the maps or missions several times per key press), and when an arrow key was held the menu kept moving on its own. Maps and missions are read once and only reread if a file, the language or the mods change (`catalogo.fichas`, `generador_misiones.listar`).
- The compiled game could not check the signature of updates: `cryptography` loads `python3t.dll`, and the build copied the one from the GIL-free Python, which forwards to a DLL the game does not include. Now the one from `abi3t-compat` is copied, which forwards to the normal Python (`arreglar_abi3t` in `herramientas/compilar.py`), and the self-test checks the signature and that startup takes less than 20 seconds.

- In stealth missions, neither the guards nor their posts appear within 200 metres of where the player starts (in "Barro" you were discovered after 7 seconds).
- The combat and aviation tutorials are completed with the weapons and vehicles of each army.

### Sound

- The ten example mods include real recordings (Freesound, CC0) of all their sounds in `packs/real_cc0/`, with their credits: 254 files. With the real pack, which is the default one, the recordings play; with "Generated sounds", the mod's synthetic ones.
- Search order: a mod can bring its own version of a pack (`packs/<id>/` with its keys), which takes priority over its synthetic sounds when that pack is chosen.
- The game's real pack was revised: more accurate or cleaner recordings for about 50 keys (real MP 40, real M134 minigun, Japanese rifles, bullet impacts on metal and water, depth charges, artillery explosions, bombers in formation, period tanks, distant battle) and new recordings for the PPSh, the Type 100, the Stuka siren and the charge shouts of seven armies. 584 files, all CC0 and credited.

## 1.3.0, 2026-12-09


### Armies and arsenal

- Real armies with their arsenal (data/datos/naciones.json): Second World War (United States, Marine Corps, United Kingdom and Commonwealth, Soviet Union, Germany, Japan and Italy) and Vietnam War (United States, South Vietnam, Australia and New Zealand, North Vietnam, Viet Cong and the French Union of 1954). About 180 historical weapons and 140 historical vehicles, each with its own sound, created by herramientas/datos_segunda_guerra.py and herramientas/datos_vietnam.py.
- Each historical weapon or vehicle starts from a generic one ("base"); each army turns the generic items of the classes and maps into its own, and an empty list or null removes what that army did not have.
- New Support class: belt-fed machine gun ("emplazada", accurate only when crouching or prone) and a light mortar that finds the range of the nearest enemy in front of you by itself (from 40 to 320 metres).
- New weapons: pellet shotgun, flamethrower (a cone of fire that gets into bunkers), mortar, grenade launcher, directional mine, stake trap (silent) and anti-tank rifles. Empty clip sound (the "ping" of the M1 Garand). Classes choose their army's weapons as their primary weapon.
- Arsenal in Learn and help: weapons and vehicles by war and army, with stats and sound.

### Vietnam

- Transport helicopters (spawn point, two door gunners, four passengers, they land in any flat clearing) and attack helicopters (rockets and rotary machine gun), with helipads in the bases if any army has them.
- Jets and napalm: the fire sets an area of about 24 metres ablaze for about 18 seconds and burns anyone inside, except in closed armoured vehicles.
- Viet Cong tunnels (5) and North Vietnam tunnels (2): hidden spawn entrances that collapse when an enemy explosion goes off on top of them.
- Stake traps, home-made directional mines, river patrol boats and sampans.

### Maps, battles and campaigns

- Generator landscapes, separate from the biome: snow, ruins, jungle, volcano, bocage, steppe, mountain and tropics, with their own vegetation, ground types (snow, mud, rubble, volcanic sand), ambience and reverb.
- 43 historical battles (data/mapas/h_*.json and v_*.json, herramientas/crear_mapas_historicos.py) with real places in order and the armies of each side. Play menu, "Historical battles".
- Quick match: "War" and "Army" for each side.
- Ten new campaigns from both sides (six from the Second World War and four from Vietnam, 103 missions), written in herramientas/historia/campanas_*.json and built with crear_campanas.py. The campaign menu is grouped by war; the three earlier ones move to "Original stories".
- Recorded campaign narration in Spanish and English (generar_voces.py --narrador).
- New mission templates: emboscada (ambush), helitransporte (helicopter assault), evacuacion (evacuation) and tuneles (tunnel clearing).
- In-game map generator: Landscape, First side's army, Second side's army and Helipads; size up to 4,000 metres.
- New map card fields: "ambiente" (plays amb_<ambiente>), "pasos" (ground -> footstep sound) and "portaaviones": false.

### Enemy intelligence

- New AI configurable in data/datos/ia.json (juego/ia/tactica.py): field of view, gradual detection, hearing, memory of the last position, aim that gets sharper, cover, suppression with machine guns, morale, retreat and banzai charge.
- Levels recruit, regular, veteran, elite and custom, available in every difficulty menu (quick match, historical battles, mission generator, network match and Options) as easy (recruit), normal (regular), hard (veteran), elite and custom. A doctrine per army is added to the level; from it the game uses aggressiveness, caution, grenades, morale, retreat, banzai charge, machine gun weight, flanking, ambush (with distancia_disparo_emboscada_m: if they have not been seen, they do not open fire until the enemy is close) and ataque_nocturno (more aggressive at night). The other doctrine keys in ia.json are not used by the code yet.
- Fair rules for playing by ear: a grace period when respawning, a first warning shot and a limited number of shooters at a time.
- Options, "The enemy": reaction speed, aim, aggressiveness and flanking (offline only).

### Platoon

- Switch soldier: Shift + U (controller: View + Y) takes over the body of another bot in your platoon; when you fall, also from the spawn menu ("Take control of a squadmate").
- Squadmates follow the player in a wedge formation.

### Profiles and options

- Player profiles (data/datos/perfiles.json, herramientas/crear_perfiles.py): 12 profiles and 7 add-ons, chosen the first time and in Options, "Player profile".
- All the options the profiles suggest are implemented (crear_perfiles.py no longer leaves any out), each with its setting in Options:
  - Sound and music: effect ducking under the voice, balance, equalization and treble boost, dynamic range (full, normal, reduced or night), side of threats with mono sound (tone or voice), distance delay, simplified mix in combat and alert volume (juego/audio/motor.py, juego/interfaz/audio_mundo.py).
  - Gameplay and aids: contact radar, navigation assistance from 0 to 3 (with an automatic beacon to the objective), automatic fire, aim cone and strength, and automatic pause with menus and with new objectives.
  - Alerts: minimum interval, key hints, plain language, periodic radar, distances in metres or steps, exact or approximate, direction format (clock, sides, degrees or cardinal) and braille display (everything, brief or important) (juego/interfaz/voz.py, juego/mundo/geometria.py, ayudas.py).
  - Controls and automation: acceptance delay, key repeat, sticky modifiers, keyboard layouts (full, right hand with the numeric keypad, left hand around WASD, and simple with the grave accent for the action list), confirm respawn with a question, fall protection and automatic ammunition pickup, as well as auto-advance, toggle run and fire, debounce, and automatic reload and weapon switching.
  - Display: visual sound indicator, simple high-contrast map without flashes, as well as font, contrast, full screen, subtitles and signal pitch.
  - Controller: left-handed, left-hand-only, right-hand-only and digital layouts, stick curve, menu repeat and trigger dead zone.
- When you change a single option, the active profile becomes "Custom" (juego/nucleo/perfiles.py).
- New key: Control + V turns toward the next leg of the beacon route (action encarar_tramo).
- The Mods menu reads LEEME_en.txt when the game is in English.
- Options, Controller: vibration as an alert (damage, from the side it comes from; a grenade nearby; passing bullets; low health; a flag captured by your team), directional vibration, vibration strength, walking and turning with the D-pad, swapping sticks, how far to press the triggers, sticky modifier and several controllers at once.
- Shift + Q: next weapon.

### Mods

- Layered mod system (juego/nucleo/mods.py): data merged by identifier, maps, missions, campaigns, sounds, packs, music, voices and languages. Mods menu in the main menu; which mods are on is saved in data/config/mods.json and applied on restart.
- Ten finished example mods in data/mods, each with LEEME.txt and LEEME_en.txt: guerra_de_corea, guerra_de_invierno, gran_guerra, resistencia, paracaidistas, filipinas, comandos, ultima_trinchera (off by default), archipielago_de_ceniza and sonido_de_epoca.
- Mod data: army "copia" also in mods; new classes from mods can be chosen, limited to some armies with "naciones"; "nombres_objetivos" in the campaign script; crear_campanas.py --mod works even if the mod is turned off.
- Player guide data/docs/mods_en.html (also in Manual and help) and development guides docs/mods_en.md and docs/guia_guion_campanas.md.

### Sound, music and voices

- The "Grabaciones reales (CC0)" (real recordings) pack is the factory default (it is switched only once for anyone who had the built-in one).
- Sounds with a "respaldo" (fallback): a pack uses the fallback from its own folder before the built-in sound. "Optional" sounds that do not play if the file is missing. Packs inside mods.
- Catalogue of 282 sounds; 20 fixed orientation signals.
- Music by era (folders <circunstancia>_<época>, such as _vietnam) and the sigilo (stealth) situation. Second World War music (_segunda_guerra) is added to the built-in music; music for other eras replaces it. JSON scores in generar_musica.py and the --mod option; music prompts in adjuntos/musica/PROMPTS_MUSICA.html with a copy button (herramientas/prompts_musica_html.py).
- generar_voces.py --mod and --narrador; generar_sonidos.py --catalogo and --salida; coser_bucle.py to stitch loops.

## 1.2.0, 2026-12-09

### Campaigns

- Story campaigns in Play, "Campaigns": Tide of Steel, Sand and Thirst and Islands of Smoke, with seven missions each (data/campanas, created by herramientas/crear_campanas.py from the script herramientas/historia/campanas.json).
- Narrated prologue, introduction and ending of each mission, and epilogue: with recordings in data/voces/<idioma>/narrador if they exist and, if not, with the game's voice. Characters, missions that unlock in order, progress in the profile, "Next campaign mission" and "Retry the mission".
- Medals: Medal of Valour, Ghost Medal, Untouchable Cross, Marksman Badge and Campaign Star (juego/simulacion/campanas.py, MEDALLAS).

### Stealth and snipers

- Time of day (day, dusk, night) and weather (clear, fog, rain, storm, wind) change what is seen and heard. Noise depends on posture and weapon.
- Stealth missions with guards and an alarm (failure or reinforcements). Knife (Shift + F; with a controller, press the right stick) that kills silently from behind or anyone who has not seen you, silenced pistol, light carbine and explosive charges with a 10-second fuse and beeps.
- New class: Commando.
- New objectives: sigilo, eliminar_oficial, rescatar (the prisoner follows you), recoger (documents with E), puesto_tirador, contener and contrafrancotirador.
- Churches have four floors: bell towers as sniper posts. The beacon leads to the building's door.
- New mission generator templates: sigilo, rescate, golpe_de_mano, francotirador, contrafrancotirador, vigia and duelo.

### Matches

- Primary weapon to choose per class in the spawn menu.
- Quick match: map size ×1.5, ×2 or ×3 (up to 4,000 metres), up to 64 soldiers per team, platoon from 0 to 12, time of day, weather, allowed vehicles and respawn time. Map cards accept up to 4,000 metres.
- Suppressive fire: nearby bullets worsen aim and bots go prone. New orders: flank, regroup and cease fire. Squadmates call out the enemies they see.
- Bots: they leave buildings through the doors and get unstuck at corners.

### Accessibility and controller

- Options, Gameplay and aids, "Game speed": half, three quarters or normal (offline only).
- Shift + T: turn toward whoever last shot you. Shift + H: review recent important sounds, each one from where it played. Shift + F1: list of all actions.
- Controller with every keyboard action: buttons, a second layer with View, list of all actions with View and L3, text entry with the D-pad and map explorer with the controller.

### Sound and voices

- Rain, night with crickets, thunder, enemy alarm, knife, silenced shot, carbine, charges and documents, in the built-in sounds and in the real_cc0 pack. Catalogue of 174 sounds, 154 replaceable. New voice lines.

### Updates and publishing

- Options, Updates, "Look for updates on": the game server (https://xebolax.synology.me/FrenteSonoro/version.json, by default), GitHub, both (the newest version wins and, if one fails, the other is used) or a custom address.
- publicar.bat (herramientas/publicar.py) checks the signature and copies the ZIP and version.json to the folder in publicar_destino.txt.

## 1.1.0, 2026-12-08

### Menus and handling

- Main menu in groups: Play (quick match, missions, training and tutorials, multiplayer), Create (mission generator, map generator and "Open the content editor", which launches FrenteSonoroEditor.exe or editor.py), Learn and help (learn the sounds, 3D sound lab, manual and help), Options, Your profile, About and updates (where "Check for updates" moves) and Exit.
- Every menu ends with the "Back" option, except the main menu, yes or no questions, the pause menu, the spawn menu, the results and the update notice, which have their own way out.
- New options in General: "Say the position in menus" and "Wrapping menus" (from the last option to the first, with the edge alert). In Sound and music, the volumes move to a submenu.
- Leaving the match (from the pause menu, the spawn menu or the results) goes straight back to the main menu.
- Xbox, PlayStation, Nintendo or compatible controller (SDL game controller API): menus with the D-pad or stick, sticks and triggers in the match depending on the context, remappable buttons on foot, in a vehicle and when flying, a second layer while holding View or Share, View alone for the status, button names by manufacturer or by position, dead zone, sensitivity, inverted vertical axis, test screen, and vibration with damage and nearby explosions.
- Key to silence the voice instantly (left or right Control).
- Stuck-on-foot alert: "You're not moving forward..." after two and a half seconds of trying to move forward without moving.
- Automatic landing with the flight assistant when the beacon points to a runway or the aircraft carrier deck: approach, touchdown and braking, with the landing direction that keeps the approach inside the map.
- Interface fully translated into English.

### Sound

- Realism sounds: shell casings, bolt, ricochets, shrapnel after nearby explosions, engine start, aircraft flyby, an air raid siren at the base when enemy aircraft approach, and heavy breathing after about seven seconds of running.
- Light weapon shots more than 350 metres away sound like distant shots, and very distant explosions like a rumble.
- Sound travels at 343 metres per second: shots and explosions more than 60 metres away arrive late, so the crack of a bullet passing close by is heard before the distant boom.
- Catalogue of 162 sounds, 142 replaceable with packs.
- "Grabaciones reales (CC0)" (real recordings) pack (data/sonidos/packs/real_cc0): the 142 replaceable sounds with 325 real recordings in the public domain or under CC0, with 3 to 5 takes for frequent sounds, and the credits of each file in its CREDITOS.md.

### Data and editor

- In the compiled game all data files use the .fsd extension (compressed, encrypted and signed), including the player's options (data/config/opciones.fsd). The source code keeps readable .json files, the game reads both forms, and the build fails if any .json is left in data.
- Content editor rewritten: create from templates weapons, classes, vehicles, maps, missions, flags, objectives, map vehicles, catalogue sounds, voice lines, translated texts, new languages, sound packs and mods; open and save .fsd and .json; undo and redo; managing a pack's sounds; listening to sounds; validation with the game's rules; testing maps and missions.
- Data mods in data/mods/<nombre>/datos, which are applied on top of the built-in data.
- The mission time limit (tiempo_limite) is applied: when it runs out, the mission fails.
- Coast and island maps are at least 1,000 metres on each side.

### Tools and tests

- Windowless checking tools: jugar_automatico.py (accelerated campaign and maps), recorrer_pantallas.py (every screen in Spanish and English), resolver_tutoriales.py, probar_generadores.py and probar_red.py.
- Documentation tools: generar_teclas.py (the list of keys and controller buttons from the code) and verificar_docs.py (links, anchors and keys).
- More than 118 automated tests with pytest, 43 of them for the editor, and controller tests with a simulated controller.

## 1.0.0, 2026-12-08

First published version.

### Matches and content

- Conquest modes (flags, tickets and ticket bleed), Team battle, Free training with targets that pop up by themselves, and Mission with objectives in order.
- Quick match against bots: map, mode, team, from 2 to 32 soldiers per team, difficulty, tickets and time limit.
- Campaign of eight missions generated with fixed seeds (herramientas/crear_campana.py).
- Six built-in maps generated from map cards: Wheat Valley, Kasbah Sands, Cape Storm, Port Hope, Coral Archipelago and Training Ground. Five biomes: countryside, desert, coast, islands and port.
- 3D maps with terrain relief, water, rivers, multi-storey buildings with doors, stairs and roofs, obstacles, vegetation, platforms (docks and the aircraft carrier deck), runways, zones with ambience and ten surfaces with different footsteps.
- Five classes and ten equipment archetypes (rifle, submachine gun, machine gun, precision rifle, pistol, grenade, anti-tank, mine, repair and first aid kit), plus binoculars and an ammunition box.
- Vehicles: jeep, armoured transport, tank, fighter, bomber, landing craft, destroyer and aircraft carrier; machine gun nest, anti-aircraft gun and indirect fire artillery emplacements. Seats with their own weapons, turrets, vehicle respawn, and repair and rearming at the base.
- The game's own physics: flight with lift from speed, stall, roll, and take-off and landing with conditions; ships with draught and running aground; land vehicles with slopes, water and obstacles; parachutes.
- Bots with limited perception (line of sight, distance and posture), tasks by class, use of vehicles, squad orders and three difficulty levels.

### Accessibility

- Speech through the active screen reader or SAPI, with priorities, interruption, alert expiry, history and three levels of detail.
- Spoken menus with position, F1 help, jump letters, settings with left and right, and interface sounds.
- Orientation: where am I, compass, pitch, eight-direction scanner, radar with 3D signals, nearby vehicles, a route beacon along a walkable path with recalculation, next leg and direct direction, a map explorer with a grid, automatic signals for walls, water, drops, doors and stairs, and announcements of zone, building, floor and capture.
- Four-level aiming aid based only on enemies detected by the team.
- Flight aids: variometer, sound horizon, ground warning, stall alarm, altitude every 100 metres, runway speed, altitude and heading assistant, and runway guidance. Proximity sensor in land vehicles and a depth probe in ships.
- Seven guided tutorials with steps checked in the real match.
- 3D sound lab (eight directions and three heights, direction and distance test) and the "Learn the sounds" library with a search box.
- Remappable match keys, with conflict detection; the key help comes from the same action registry.
- Options for verbal direction support, mono sound, occlusion, reduced damage taken and running by default.

### Audio

- OpenAL Soft engine with HRTF through ctypes, a fallback stereo engine with pygame, and a null engine for tests and the server.
- Buses with their own volume (effects, vehicles, ambience, orientation and interface), sources reserved for orientation signals, and effect ducking while the voice speaks.
- Catalogue of 154 sounds with descriptions; 20 orientation signals synthesized by the game that do not change with packs.
- Sound packs with multiple takes and fallback to the built-in sounds.
- Music by situation (13 folders) with fades and grouping of changes in combat; procedural built-in music.
- Recorded voices for radio, orders, 3D shouts and headquarters, with a radio effect applied by the game and the screen reader as a fallback.

### Network

- Authoritative dedicated server with no window or sound, and a server inside the game.
- JSON lines protocol over TCP, version 1, with a maximum message size, limits on inputs and chat per second, and no pickle.
- Snapshots filtered per player: positions of hidden enemies are not sent.
- Joining in the middle of a match, filling with bots and reconnection with a token for two minutes.
- Map rotation at the end of each match.

### Tools and maintenance

- Persistent settings with atomic writing, backup and recovery of corrupted files.
- Session log in data/logs.
- Protected data JSON (compressed, encrypted and signed) in the compiled game, readable in the source code.
- Accessible data editor in wxPython (FrenteSonoroEditor.exe).
- Map and mission generators in the game and in the editor.
- Updater with a manifest signed with Ed25519, SHA-256, protection against older versions, backup and rollback.
- Translation tool (extract and check) and English catalogue ready.
- Build with cx_Freeze into a portable folder and a ZIP, with a test of the compiled server.
- Tools for generating sounds, music and voices.
- Automated tests with pytest (simulation, world, missions, network, core, interface, content and editor).
