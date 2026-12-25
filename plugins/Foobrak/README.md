# Foobrak

Synthétiseur polyphonique à deux timbres pour MPC, par Blackchief. Pensé pour les grandes nappes : lofi, musique de film, orchestral.
Création originale, inspirée des petits synthés analogiques virtuels classiques ; aucun code, son ou preset n'en provient.

## Ce qui marche (version 1.0.0)

- 2 timbres, chacun avec 4 oscillateurs (Sine, Tri, Saw, Square), bruit, drive, filtre stéréo (LP24, LP12, BP, HP), 2 enveloppes et 2 LFO par note.
- **Timbres** (page MAIN) : `T1` ou `T2` seul, `Layer` (les deux superposés), `Split` (T1 sous le Split Point, T2 à partir de lui).
- 64 oscillateurs au maximum : 16 notes avec T1, T2 ou Split, 8 notes avec Layer. Au-delà, la plus ancienne note relâchée est reprise en premier.
- Pitch bend, molette de modulation (vibrato par LFO 1), pédale de sustain, glide.
- Compteur **VOICES** en temps réel sur la page MAIN. Une note en Layer compte pour 2 voix ; les notes qui s'éteignent comptent encore.
- Arpégiateur calé sur le tempo de la MPC : 16 séquences de 1 à 16 pas, toutes modifiables. Elles partent de 16 patterns d'usine, se choisissent en touchant un bouton, et tout changement prend effet au pas suivant, sans couper le son.
- Chaque pas a un rythme (Accent, Note, Chord, Hold, Rest), une note (Auto suit le mode de l'arpège ; 1 à 6 = note de l'accord tenu, 1 étant la plus grave) et une octave (-1 à +2). Les 16 séquences sont enregistrées avec le projet. `Factory pattern` rétablit le pattern d'usine, `Clear all steps` vide la séquence.
- Modes Up, Down, Up/Down, Random, Played ; 1 à 4 octaves, gate, swing, Latch ; sur T1, T2 ou les deux.
- Matrice de modulation : 8 liaisons source, destination, quantité, timbre. La source **Wander** est un mouvement lent et aléatoire, différent pour chaque note.
- Réverb à ressort : 4 ressorts, avec Mix, Decay, Tone, Spring (force du rebond), Low Cut et un envoi par timbre.
- 350 sons d'usine dans 11 dossiers de style : Lofi, Cinema, Orchestral, Ambient, Retro 80, Funk Disco 70, Hip Hop, Soul RnB, Techno House, Pop, Sequences. La liste est dans [SONS.md](SONS.md). Ils sont réglés à la même force sonore. Sur presque tous, la molette de modulation ouvre le filtre.
- Choisir un son d'usine ne touche pas aux séquences que vous avez modifiées. Un son que vous enregistrez vous-même après avoir modifié des séquences les contient.

## Versions

Le plugin est en vente depuis la version 1.0.0. Les identifiants et l'ordre des paramètres, l'`uid`, le nom et le fabricant ne doivent plus changer : les projets des acheteurs en dépendent. Un nouveau paramètre s'ajoute à la fin. Jusqu'à la version 0.4.1, le plugin s'appelait MaKack.

Pas de MPE.

## Pages

| Touche | Contenu |
|---|---|
| MAIN | Volume, mode des timbres, Split Point, Glide ; niveau, pan, octave et largeur de T1 et T2 ; le fou de bassan, qui chante plus fort quand il y a plus de voix, et le compteur |
| OSC | Par oscillateur : onde, demi-tons, accord fin, niveau |
| FILT | Cutoff, Reso, type, Drive ; Env Amt, Key Track, Vel>Cutoff ; enveloppes du filtre et du volume |
| MOD | LFO 1 (hauteur, cutoff), LFO 2 (Pulse W, pan) ; Detune, Pulse W, Noise, Drift |
| ARP | Arp, Latch, mode, timbre, vitesse, octaves, gate, swing ; les 16 séquences. Pressions suivantes : STEPS (rythme, longueur), NOTES, OCTAVE |
| FX | Réverb à ressort ; Bend Range, Velocity |

Sur OSC, FILT et MOD, appuyer une fois donne le timbre 1, une deuxième fois le timbre 2. Sur MOD, les deux pressions suivantes ouvrent la matrice (MTX 1-4, MTX 5-8).

Sur STEPS, NOTES et OCTAVE, les Q-Link modifient les 16 pas, quatre par quatre.

Images : fonds de page, mascotte (`gannet.py`), vignette Sounds et icône Track Edit, toutes dessinées par `art.py`, avec le logo de `logo/`.

## Processeur

Pire cas mesuré (64 oscillateurs, bruit, drive, matrice pleine et réverb) : environ 2 % du temps réel sur l'ordinateur de compilation.
La charge réelle sur une MPC reste à mesurer sur l'appareil.

## Construire

```
python3 tools/build.py plugins/Foobrak --target native
python3 plugins/Foobrak/art.py              # après un changement des patterns d'usine ou des images
python3 plugins/Foobrak/make_skin.py        # après un changement de ui.json ou des paramètres
python3 tools/build.py plugins/Foobrak
```

Les sons se modifient dans `presets/patches.txt` (les timbres de base) et `presets/sounds.txt` (les sons, un par ligne) :

```
python3 plugins/Foobrak/presets/check_sounds.py --levels   # joue et mesure chaque son, règle son volume
python3 plugins/Foobrak/presets/make_presets.py            # écrit presets.json et SONS.md, puis refaire build.py
```

Le zip à remettre aux acheteurs (dossier du plugin, notice PDF, installation en français et en anglais, licences) :

```
python3 plugins/Foobrak/client/make_client_zip.py         # après build.py et preview_ui.py ; écrit dist/Foobrak-<version>.zip
```

Licence : tous droits réservés, Blackchief. Le framework du SDK compilé dans le plugin est sous licence MIT (`client/LICENCES.txt`).
