# Where the sounds come from

Fetched by `python music/get_sounds.py` (fixed versions, SHA-256 of every archive in that file) into `build/assets/sounds`. Only sets whose licence allows a monetised video are used.

| Voice | Set | Author | Licence | Fetched from |
|---|---|---|---|---|
| piano (5 of its 16 layers: 3, 5, 6, 8, 10) and damper noises | Salamander Grand Piano V3 (Yamaha C5) | Alexander Holm | CC BY 3.0 | npm `@audio-samples/piano-velocity3/5/6/8/10`, `@audio-samples/piano-release`, all 1.0.5; original: https://archive.org/details/SalamanderGrandPianoV3 |
| felt (upright piano, soft layer, top taken off) | VSCO 2 Community Edition, Upright Piano | Sam Gossner / Versilian Studios | CC0 1.0 | npm `@minicut/music-samples-1`, `-2` 1.0.0; original: https://versilian-studios.com/vsco-community/ |
| strings (violin and cello section, soft, vibrato) | VSCO 2 Community Edition | Sam Gossner / Versilian Studios | CC0 1.0 | npm `@minicut/music-samples-2` 1.0.0 |
| guitar (electric, clean), acoustic (steel strings), clarinet, horn | tonejs-instruments | collected and edited by Nicholaus P. Brosowsky | samples CC BY 3.0 (code MIT) | npm `tonejs-instrument-guitar-electric-wav`, `-guitar-acoustic-wav`, `-clarinet-wav`, `-french-horn-wav`, all 1.1.0; original: https://github.com/nbrosowsky/tonejs-instruments |
| bass (upright), celesta, brush strokes, foot hi-hat, soft bass drum | FluidR3 GM | Frank Wen and contributors | MIT | Ubuntu package `fluid-soundfont-gm` 3.1-5.3 |
| vibes | computed in `sampler.py` (three tones per bar), no recording | this project | - | - |
| brushes circling on the snare | computed in `sampler.py`: random wires with the measured colour of FluidR3's brush stroke | this project, FluidR3 | MIT | - |
| rooms | computed in `compose.py` | this project | - | - |

## Lines for the video description (the CC BY sets require them)

    Piano samples: Salamander Grand Piano V3 by Alexander Holm, CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/), edited.
    Guitar, clarinet and horn samples: tonejs-instruments by Nicholaus P. Brosowsky, CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/), edited.
    Upright piano and strings: VSCO 2 Community Edition by Versilian Studios, CC0. Bass and brushes: FluidR3 GM by Frank Wen, MIT licence.

"Edited" is part of the licence: changes have to be mentioned. The samples are cut, tuned, evened out and filtered.

## Open point

The README of the tonejs-instruments packages says the samples come from "public domain sources" and are released under CC BY 3.0; the list of the original recordings
(`sample-source-info.txt`) is in the GitHub repository and could not be read from here. Whoever wants certainty should read that file before publishing. Doing without the set is
possible: `band=` line-ups of piano, felt, vibes, celesta, strings, bass and brushes use none of it.

## The tone curve (`WANT` in compose.py)

Energy per band against the whole, in dB: 30-60 Hz -15, 60-150 -7, 150-400 -9, 400-1000 -3.5, 1-2.5 kHz -11, 2.5-5 kHz -18.5, 5-8 kHz -26, 8-12 kHz -33, 12-16 kHz -42.
It is derived, not measured from jazz records (none were at hand). Its two bases:

- P. D. Pestana, Z. Ma, J. D. Reiss, A. Barbosa, D. A. A. Black, "Spectral Characteristics of Popular Commercial Recordings 1950-2010", AES 135th Convention, 2013: the average record falls by about 5 dB per octave between 100 Hz and 4 kHz and faster above.
  The figure is quoted from memory; the paper itself could not be opened from here.
- A. Elowsson, A. Friberg, "Long-term Average Spectrum in Popular Music and its Relation to the Level of the Percussion", AES 142nd Convention, 2017: the less percussion, the less bass and treble. A trio with brushes therefore lies below the average record at both ends.

Each tune is moved 70 % of the way towards the curve, at most 3 dB up and 4 dB down.

## Looked at and left out

Muted trumpet, vibraphone and jazz guitar of FluidR3 (0.1 to 2.6 s of recording, then short loops; uneven keys), trumpet, contrabass (bowed) and nylon guitar of tonejs-instruments (noise in the tails, notes cut off, one key half a semitone off),
plucked basses of VSCO 2 (die away too fast), MuseScore General (same recordings as FluidR3 for these voices), GeneralUser GS and MusyngKite (origin of the samples not clear enough).
