# MaKack

Synthétiseur polyphonique à deux timbres pour MPC, par Blackchief. Pensé pour les grandes nappes : lofi, musique de film, orchestral.
Création originale, inspirée des petits synthés analogiques virtuels classiques ; aucun code, son ou preset n'en provient.

## Ce qui marche (version d'essai, étape 1)

- 2 timbres, chacun avec 4 oscillateurs (Sine, Tri, Saw, Square), bruit, drive, filtre stéréo (LP24, LP12, BP, HP), 2 enveloppes et 2 LFO par note.
- **Timbres** (page MAIN) : `T1` ou `T2` seul, `Layer` (les deux superposés), `Split` (T1 sous le Split Point, T2 à partir de lui).
- 64 oscillateurs au maximum : 16 notes avec T1, T2 ou Split, 8 notes avec Layer. Au-delà, la plus ancienne note relâchée est reprise en premier.
- Pitch bend, molette de modulation (vibrato par LFO 1), pédale de sustain, glide.
- 6 sons de départ : Brume, Cinema Strings, Lofi Keys, Orgue Lointain, Basse et Nappe, Vent du Large.

## Pas encore fait

Arpégiateur, matrice de modulation, réverb à ressort, interface illustrée avec le fou de bassan, banque de sons complète.
Pas de MPE. Des paramètres peuvent encore changer avant la version finale : ne pas garder de projet important sur cette version.

## Pages

| Touche | Contenu |
|---|---|
| MAIN | Volume, mode des timbres, Split Point, Glide ; niveau, pan, octave et largeur de T1 et T2 ; Bend Range, Velocity |
| OSC | Par oscillateur : onde, demi-tons, accord fin, niveau |
| FILT | Cutoff, Reso, type, Drive ; Env Amt, Key Track, Vel>Cutoff ; enveloppes du filtre et du volume |
| MOD | LFO 1 (hauteur, cutoff), LFO 2 (Pulse W, pan) ; Detune, Pulse W, Noise, Drift |

Sur OSC, FILT et MOD, appuyer une fois donne le timbre 1, une deuxième fois le timbre 2.

## Processeur

Pire cas mesuré (64 oscillateurs, toutes les formes d'onde, bruit et drive) : 1,6 % du temps réel sur l'ordinateur de compilation.
La charge réelle sur une MPC reste à mesurer sur l'appareil.

## Construire

```
python3 tools/build.py plugins/MaKack --target native
python3 plugins/MaKack/make_skin.py        # après un changement de ui.json ou des paramètres
python3 tools/build.py plugins/MaKack
```

Licence : MIT.
