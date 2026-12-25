"""Eleven original winter pieces, written for this project (2026). Same dict format as TUNES in compose.py.

Everything here is newly written: no melody, arrangement, sample or loop was taken from anywhere. The harmony uses
stock devices of the idiom (ii-V-I, minor plagal cadence, backdoor, falling-fifth sequence), which nobody owns.

compose.py loads this file by itself (library()), chord qualities in EXTRA_Q included.
To check: python music/tunes_originals.py        # exits 1 if anything fails

Every letter in `form` is a section key, as compose.py expects. Lower case is a variant ending of an earlier A, so
'AaBc' is an AABA; `structure` gives the plain name. The last two bars of each chart are a cadence and one tonic
chord, because the engine builds introductions, tags and endings out of them. swing=.5 means straight quavers.
key, structure, motif and why_not_known are notes that compose.py ignores."""

# quality -> (rootless voicing, chord tones for lines, scale), as Q in compose.py
EXTRA_Q = {
 '7sus':  ([5, 7, 10, 14], [0, 5, 7, 10], [0, 2, 4, 5, 7, 9, 10]),
 '7#11':  ([4, 6, 10, 14], [0, 4, 7, 10], [0, 2, 4, 6, 7, 9, 10]),
 'mmaj7': ([3, 7, 11, 14], [0, 3, 7, 11], [0, 2, 3, 5, 7, 9, 11]),
}
ME = 'original, written for this project, 2026'

TUNES_ORIGINALS = [
 dict(name='Lamplight on Lincoln Avenue', short=True, bpm=60, beats=4, form='AaBc', lead=['piano', 'piano'], solo=['vibes'],
  key='Eb', swing=.57, structure='AABA', by=ME,
  motif='After a beat of silence: a step up, then a reach of a fourth to a colour tone, sighing back down (Bb C F | Eb D Bb). Repeated a tone lower at once.',
  why_not_known='The rest-step-fourth reach landing on the ninth, answered a tone lower with the same rhythm, was built from the lamp-to-lamp picture; I know of no song that opens this way.',
  A=("r:1 Bb4:.5 C5:.5 F5:2 | Eb5:1.5 D5:.5 Bb4:2 | r:1 Ab4:.5 Bb4:.5 Eb5:2 | D5:1.5 C5:.5 Ab4:2 | r:1 G4:.5 Bb4:.5 Db5:1 C5:1 | Ab4:1 C5:1 Eb5:1 C5:1 | F5:1.5 Eb5:.5 B4:2 | Bb4:3 r:1",
     "Ebmaj7 | Cm7 | Fm7 | Bb7 | Gm7 C7b9 | Fm7 | Abm6 | Eb6 Bb7sus"),
  a=("r:1 Bb4:.5 C5:.5 F5:2 | Eb5:1.5 D5:.5 Bb4:2 | r:1 Ab4:.5 Bb4:.5 Eb5:2 | D5:1.5 C5:.5 Ab4:2 | r:1 G4:.5 Bb4:.5 Db5:1 C5:1 | Ab4:1 C5:1 Eb5:1 G5:1 | F5:1.5 Eb5:.5 D5:1 C5:1 | Eb5:3 r:1",
     "Ebmaj7 | Cm7 | Fm7 | Bb7 | Gm7 C7b9 | Fm7 | Bb7 | Eb6"),
  B=("F5:1.5 Db5:.5 Bb4:1 G4:1 | C5:3 r:1 | Eb5:1.5 B4:.5 Ab4:1 F4:1 | Bb4:3 r:1 | r:1 C5:.5 Eb5:.5 G5:2 | G5:1 Eb5:1 C5:1 Eb5:1 | D5:2 Db5:1 Bb4:1 | C5:2 r:2",
     "Bbm7 Eb7 | Abmaj7 | Abm7 Db7 | Gm7 C7 | Fm7 | Am7b5 D7b9 | Gm7 C7b9 | Fm7 Bb7sus"),
  c=("r:1 Bb4:.5 C5:.5 F5:2 | Eb5:1.5 D5:.5 Bb4:2 | r:1 Ab4:.5 Bb4:.5 Eb5:2 | D5:1.5 C5:.5 Ab4:2 | r:1 G4:.5 Bb4:.5 Db5:1 C5:1 | Ab4:1 C5:1 D5:1 F5:1 | Eb5:3 r:1 | r:1 Bb4:.5 C5:.5 Eb5:2",
     "Ebmaj7 | Cm7 | Fm7 | Bb7 | Gm7 C7b9 | Fm7 Bb7 | Abm6 | Eb6")),

 dict(name='The Ridge at Dusk', bpm=84, beats=3, form='ABAC', lead=['guitar', 'piano'], solo=['piano'],
  key='D minor', structure='ABAC', by=ME,
  motif='Long-short waltz pairs: a fall of a fifth, then a slow climb by step (A D | E F | G Bb | A), like a ridge line. C turns the pairs into rising arpeggios.',
  why_not_known='A falling fifth refilled by step is a common gesture; this particular eight-bar line, its half-plus-quarter gait and its mirrored answer on F are mine. It is not Greensleeves, Scarborough Fair or any minor waltz I know.',
  A=("A4:2 D4:1 | E4:2 F4:1 | G4:2 Bb4:1 | A4:2 r:1 | C5:2 F4:1 | G4:2 A4:1 | Bb4:2 A4:1 | C#5:2 r:1",
     "Dm6 | Dmmaj7 | Gm7 | C7 | F6 | Bbmaj7 | Em7b5 | A7b9"),
  B=("D5:2 A4:1 | C5:1.5 Bb4:.5 A4:1 | Bb4:2 F4:1 | A4:1.5 G4:.5 E4:1 | A4:2 r:1 | F#4:1 A4:1 C5:1 | Bb4:2 D5:1 | Bb4:2 C#5:1",
     "Dm7 | Bbmaj7 | Gm7 | C7 | Fmaj7 | D7b9 | Gm7 | Em7b5 A7b9"),
  C=("Bb4:1 D5:1 F5:1 | E5:2 C5:1 | A4:1 C5:1 E5:1 | D5:2 A4:1 | G4:1 Bb4:1 D5:1 | C#5:2 A4:1 | Bb4:2 E4:1 | D4:3",
     "Gm7 | C7 | Fmaj7 | Bbmaj7 | Em7b5 | A7b9 | Gm6 | Dm6")),

 dict(name='Chimney Smoke, No Wind', bpm=96, beats=4, form='AaBc', lead=['vibes', 'guitar'], solo=['piano'],
  key='Bb', structure='AABA', by=ME,
  motif='One note, a breath, then a dip to the lower neighbour and a small off-beat lift (D . C D F), settling two notes lower. Repeated a tone down over the ii chord.',
  why_not_known='A brushed riff made from a neighbour note and a third. Its rhythm (crotchet, quaver rest, three off-beat notes) with the diminished-chord answer is my own; the neighbour figure alone is common to countless tunes.',
  A=("D5:1 r:.5 C5:.5 D5:.5 F5:1.5 | D5:1 B4:1 r:2 | C5:1 r:.5 Bb4:.5 C5:.5 Eb5:1.5 | C5:1 A4:1 r:2 | F5:1.5 D5:.5 B4:1 D5:1 | Eb5:1.5 C5:.5 A4:1 C5:1 | D5:1 C5:.5 Bb4:1.5 r:1 | r:2 F4:.5 G4:.5 A4:1",
     "Bb6 | Bdim7 | Cm7 | F7 | Dm7 G7 | Cm7 F7 | Bb6 Gm7 | Cm7 F7"),
  a=("D5:1 r:.5 C5:.5 D5:.5 F5:1.5 | D5:1 B4:1 r:2 | C5:1 r:.5 Bb4:.5 C5:.5 Eb5:1.5 | C5:1 A4:1 r:2 | F5:1.5 D5:.5 B4:1 D5:1 | Eb5:1.5 C5:.5 A4:1 C5:1 | D5:1 C5:.5 Bb4:2.5 | r:2.5 Bb4:.5 D5:1",
     "Bb6 | Bdim7 | Cm7 | F7 | Dm7 G7 | Cm7 F7 | Bb6 | Bb6 Bb7"),
  B=("G5:2 F5:1 D5:1 | Gb5:2 Eb5:1 C5:1 | F5:2 D5:1 A4:1 | B4:3 r:1 | r:.5 C5:.5 D5:.5 E5:1.5 G5:1 | E5:2 D5:1 Bb4:1 | Eb5:2 D5:1 Bb4:1 | A4:2 r:2",
     "Ebmaj7 | Ebm6 | Dm7 | G7 | C7 | C7 | Cm7 | F7"),
  c=("D5:1 r:.5 C5:.5 D5:.5 F5:1.5 | D5:1 B4:1 r:2 | C5:1 r:.5 Bb4:.5 C5:.5 Eb5:1.5 | C5:1 A4:1 r:2 | F5:1.5 D5:.5 B4:1 D5:1 | E5:1.5 D5:.5 Bb4:1 D5:1 | Eb5:1.5 C5:.5 A4:1 C5:1 | Bb4:3 r:1",
     "Bb6 | Bdim7 | Cm7 | F7 | Dm7 G7 | C7 | Cm7 F7 | Bb6")),

 dict(name='First Flakes on Soda Creek', bpm=92, beats=4, form='ABAC', lead=['guitar', 'vibes'], solo=['piano'],
  key='A minor', swing=.5, structure='ABAC', by=ME,
  motif='Three drifting notes in a 3+3+2 rhythm that settle on a long one (C B G | A). B and C tip the same rhythm upwards into arpeggios.',
  why_not_known='The 3+3+2 grouping is a general Latin rhythm; the notes laid on it are mine. It has no repeated-note chant and no octave opening, so it does not lean on the familiar bossa standards.',
  A=("C5:1.5 B4:1.5 G4:1 | A4:3 r:1 | E5:1.5 D5:1.5 A4:1 | B4:3 r:1 | D5:1.5 B4:1.5 G4:1 | A4:2 E4:2 | F4:1.5 A4:1.5 B4:1 | G#4:3 r:1",
     "Am7 | Am7 | Dm7 | G7 | Cmaj7 | Fmaj7 | Bm7b5 | E7b9"),
  B=("A4:1.5 D5:1.5 F5:1 | E5:2 D5:2 | G4:1.5 B4:1.5 E5:1 | C5:3 r:1 | A4:1.5 C5:1.5 E5:1 | D5:2 E5:2 | D5:1 B4:1 A4:2 | G#4:3 r:1",
     "Dm7 | G7 | Cmaj7 | Am7 | Fmaj7 | Bb7#11 | Bm7b5 | E7b9"),
  C=("A4:1.5 D5:1.5 F5:1 | E5:2 D5:2 | E5:1.5 D5:1.5 B4:1 | C5:3 r:1 | D5:1.5 C5:1.5 A4:1 | B4:2 G#4:2 | A4:4 | C5:1.5 B4:2.5",
     "Dm7 | G7 | Cmaj7 | Fmaj7 | Dm7 | E7b9 | Dm6 | Am6")),

 dict(name='Hot Springs at Midnight', short=True, bpm=56, beats=4, form='AaBc', lead=['vibes', 'vibes'], solo=['piano'],
  key='Db', swing=.57, intro='pedal', structure='AABA', by=ME,
  motif='A long high note that drops a sixth, then floats back up (F . . Ab | Db C). The bridge breathes in, then spills slowly down a chord, three times, each a step lower; the last bar turns the drop into a rise.',
  why_not_known='The opening is a held third falling a major sixth, then up a fourth and down a semitone, then up a tritone to restart. That wide, slow outline matches no ballad I know.',
  A=("F5:3 Ab4:1 | Db5:1 C5:2 r:1 | Gb5:3 Bb4:1 | F5:2 Eb5:1 r:1 | Ab4:1 C5:1 D5:1 F5:1 | Gb5:2 F5:1 Db5:1 | Eb5:3 Db5:1 | Ab4:3 r:1",
     "Dbmaj7 | Gbmaj7 | Ebm7 | Ab7 | Fm7 Bb7b9 | Ebm7 | Gbm6 | Db6 Ab7sus"),
  a=("F5:3 Ab4:1 | Db5:1 C5:2 r:1 | Gb5:3 Bb4:1 | F5:2 Eb5:1 r:1 | Ab4:1 C5:1 D5:1 F5:1 | Gb5:2 F5:1 Db5:1 | C5:2 Eb5:2 | Db5:3 r:1",
     "Dbmaj7 | Gbmaj7 | Ebm7 | Ab7 | Fm7 Bb7b9 | Ebm7 | Ab7 | Db6"),
  B=("r:1 F5:1 Db5:1 Bb4:1 | A4:2 Db5:2 | r:1 Eb5:1 C5:1 Ab4:1 | B4:2 D5:2 | r:1 Db5:1 Bb4:1 Gb4:1 | A4:2 Db5:2 | C5:1 Ab4:1 Db5:2 | Eb5:2 r:2",
     "Gbmaj7 | B7#11 | Fm7 | Bb7b9 | Ebm7 | Gbm6 | Dbmaj7 Bbm7 | Ebm7 Ab7sus"),
  c=("F5:3 Ab4:1 | Db5:1 C5:2 r:1 | Gb5:3 Bb4:1 | F5:2 Eb5:1 r:1 | Ab4:1 C5:1 D5:1 F5:1 | Gb5:2 C5:1 Eb5:1 | Db5:4 | r:1 Ab4:1 F5:2",
     "Dbmaj7 | Gbmaj7 | Ebm7 | Ab7 | Fm7 Bb7b9 | Ebm7 Ab7 | Gbm6 | Db6")),

 dict(name='Tracks Across the Meadow', bpm=92, beats=3, form='AaBc', lead=['piano', 'vibes'], solo=['guitar'],
  key='G', structure='AABA', by=ME,
  motif='Footprints: two quick steps, a longer one and a hop of a third (B C D F#), then a rest on the way down (E . B). Each pair starts lower, across the meadow.',
  why_not_known='The two-quaver scale start with a hop to the major seventh, walked down through ii and iii, is my own sequence. It avoids the falling lines and sixth leaps of the well-known jazz waltzes.',
  A=("B4:.5 C5:.5 D5:1 F#5:1 | E5:2 B4:1 | A4:.5 B4:.5 C5:1 E5:1 | D5:2 A4:1 | F#4:.5 G4:.5 A4:1 D5:1 | B4:2 G4:1 | C5:1.5 B4:.5 A4:1 | F#4:2 r:1",
     "Gmaj7 | Em7 | Am7 | D7 | Bm7 | Em7 | Am7 | D7"),
  a=("B4:.5 C5:.5 D5:1 F#5:1 | E5:2 B4:1 | A4:.5 B4:.5 C5:1 E5:1 | D5:2 A4:1 | F#4:.5 G4:.5 A4:1 D5:1 | B4:2 G4:1 | C5:1 A4:1 F#4:1 | G4:2 r:1",
     "Gmaj7 | Em7 | Am7 | D7 | Bm7 | Em7 | Am7 D7 | G6"),
  B=("G5:2 E5:1 | C#5:2 A#4:1 | D5:3 | r:1 D5:1 F#5:1 | F5:2 D5:1 | B4:2 G#4:1 | C5:3 | r:1 A4:1 C5:1",
     "C#m7b5 | F#7b9 | Bm7 | Bm7 | Bm7b5 | E7b9 | Am7 | D7"),
  c=("B4:.5 C5:.5 D5:1 F#5:1 | E5:2 B4:1 | A4:.5 B4:.5 C5:1 E5:1 | D5:2 A4:1 | F#4:.5 G4:.5 A4:1 D5:1 | B4:2 G#4:1 | C5:1 A4:1 F#4:1 | G4:3",
     "Gmaj7 | Em7 | Am7 | D7 | Bm7 | E7b9 | Am7 D7 | G6")),

 dict(name='Last Chair, Blue Light', bpm=88, beats=4, form='ABAC', lead=['guitar', 'piano'], solo=['vibes'],
  key='C minor', structure='ABAC', by=ME,
  motif='A lazy off-beat hook, up a third, back a step and down to a long note (C Eb D G), handed up through i, iv and ii with two beats of air before each reply.',
  why_not_known='The syncopated quaver-crotchet-quaver hook and its three-step sequence were made here; the harmony is ordinary minor-key movement. I know of no minor standard with this hook.',
  A=("C5:.5 Eb5:1 D5:.5 G4:2 | r:2 G4:.5 Bb4:.5 C5:1 | F4:.5 Ab4:1 G4:.5 C5:2 | r:2 C5:.5 Bb4:.5 Ab4:1 | D5:.5 F5:1 Eb5:.5 Ab4:2 | r:1 G4:1 B4:1 D5:1 | Eb5:1.5 D5:.5 C5:2 | r:4",
     "Cm7 | Cm7 | Fm7 | Fm7 | Dm7b5 | G7b9 | Cm7 | Dm7b5 G7b9"),
  B=("C5:2 Eb5:1 G5:1 | F5:3 r:1 | Bb4:2 D5:1 F5:1 | E5:3 r:1 | Ab4:1 C5:1 Eb5:1 C5:1 | D5:2 F5:2 | F5:1.5 Eb5:.5 D5:1 C5:1 | B4:3 r:1",
     "Abmaj7 | Db7#11 | Ebmaj7 | C7b9 | Fm7 | Bb7 | Dm7b5 | G7b9"),
  C=("C5:2 Eb5:1 G5:1 | F5:3 r:1 | Eb5:1 D5:1 C5:1 G4:1 | A4:2 C5:2 | Bb4:2 G4:2 | F4:1 Ab4:1 B4:1 D5:1 | D5:2 Ab4:2 | G4:1 C5:3",
     "Abmaj7 | Db7#11 | Cm7 | Am7b5 | Abmaj7 | G7b9 | Fm6 | Cm6")),

 dict(name='Cocoa at the Depot', bpm=104, beats=4, form='AaBc', lead=['piano', 'guitar'], solo=['vibes', 'piano'], pickup=True,
  key='F', structure='AABA', by=ME,
  motif='A two-quaver pickup into a low note and a held leap of a fifth (F A | G D), nudged up a step each time. Starts on the ii chord. The bridge falls through chord tones from the same pickup.',
  why_not_known='The pickup-plus-fifth cell climbing G-D, A-E over ii-V is my own. Starting on ii is common; no carol or swing tune I know pairs it with these notes.',
  A=("r:3 F4:.5 A4:.5 | G4:1 D5:2 G4:.5 Bb4:.5 | A4:1 E5:2 r:1 | C5:1.5 A4:.5 G4:1 E4:1 | F#4:2 r:1 F#4:.5 A4:.5 | Bb4:1 F5:2 D5:.5 C5:.5 | E5:1 C5:1 Bb4:1 G4:1 | C5:1.5 A4:.5 F#4:1 A4:1 | G4:2 r:2",
     "C7 | Gm7 | C7 | Fmaj7 | D7b9 | Gm7 | C7 | Am7 D7b9 | Gm7 C7"),
  a=("r:3 F4:.5 A4:.5 | G4:1 D5:2 G4:.5 Bb4:.5 | A4:1 E5:2 r:1 | C5:1.5 A4:.5 G4:1 E4:1 | F#4:2 r:1 F#4:.5 A4:.5 | Bb4:1 F5:2 D5:.5 C5:.5 | E5:1 C5:1 Bb4:1 G4:1 | A4:.5 G4:.5 F4:2 r:1 | r:4",
     "C7 | Gm7 | C7 | Fmaj7 | D7b9 | Gm7 | C7 | F6 | Cm7 F7"),
  B=("r:3 C5:.5 D5:.5 | F5:2 D5:1 A4:1 | G4:2 r:1 Bb4:.5 C5:.5 | E5:2 C5:1 G4:1 | F#4:2 r:1 A4:.5 B4:.5 | D5:2 B4:1 F4:1 | A4:2 r:1 G4:.5 A4:.5 | Bb4:2 D5:1 F5:1 | E5:2 r:2",
     "F7 | Bbmaj7 | Eb7#11 | Am7 | D7b9 | G7 | G7 | Gm7 | C7"),
  c=("r:3 F4:.5 A4:.5 | G4:1 D5:2 G4:.5 Bb4:.5 | A4:1 E5:2 r:1 | C5:1.5 A4:.5 G4:1 E4:1 | F#4:2 r:1 F#4:.5 A4:.5 | Bb4:1 F5:2 D5:.5 C5:.5 | E5:1 C5:1 A4:1 F#4:1 | G4:1 Bb4:1 E4:1 G4:1 | F4:3 r:1",
     "C7 | Gm7 | C7 | Fmaj7 | D7b9 | Gm7 | Am7 D7b9 | Gm7 C7 | F6")),

 dict(name='Yampa Under Ice', bpm=72, beats=3, form='ABAC', lead=['vibes', 'guitar'], solo=['piano'],
  key='E minor', swing=.55, structure='ABAC', by=ME,
  motif='A whole bar held still, then three slow notes that slip under it and rise (G | F# G B | B | A B D | C). Narrow range, like water moving below ice.',
  why_not_known='Alternating frozen bars with a below-back-up turn is my own idea. It has no repeated leap of a fifth, which is what marks the famous E minor show waltz, and no bell-like four-note ostinato.',
  A=("G4:3 | F#4:1 G4:1 B4:1 | B4:3 | A4:1 B4:1 D5:1 | C5:3 | A4:1 B4:1 C5:1 | B4:2 A4:1 | F#4:2 r:1",
     "Em7 | Em6 | Cmaj7 | Cmaj7 | Am7 | F#m7b5 | B7b9 | B7b9"),
  B=("C5:1.5 B4:.5 A4:1 | F#4:3 | B4:1.5 C5:.5 D5:1 | B4:2 r:1 | A4:1.5 G4:.5 F#4:1 | D#4:2 r:1 | E4:1 G4:1 B4:1 | A4:2 r:1",
     "Am7 | D7 | Gmaj7 | Cmaj7 | F#m7b5 | B7b9 | Em7 | B7sus"),
  C=("C5:1.5 B4:.5 A4:1 | D5:3 | B4:1.5 A4:.5 F#4:1 | G4:2 r:1 | C5:1.5 B4:.5 A4:1 | F#4:2 D#4:1 | E4:3 | B4:3",
     "Am7 | D7 | Gmaj7 | Cmaj7 | F#m7b5 | B7b9 | Am6 | Em6")),

 dict(name='Frost on the Window Seat', bpm=66, beats=4, form='ABAC', lead=['guitar', 'guitar'], solo=['piano'],
  key='D', swing=.57, structure='ABAC', by=ME,
  motif='A slow fall from the seventh with a dip and a climb back to the sixth (C# B F# A | B), traced again a tone lower, then higher.',
  why_not_known='The first version opened with a neighbour turn, a leap and a step down; as a precaution it was rewritten because it may resemble an existing film ballad. This falling and refilling line, sequenced through I, ii and iii, matches no song I know.',
  A=("C#5:1.5 B4:.5 F#4:1 A4:1 | B4:3 r:1 | B4:1.5 A4:.5 E4:1 G4:1 | A4:3 r:1 | E5:1.5 D5:.5 A4:1 C#5:1 | D5:2 B4:2 | Bb4:1.5 A4:.5 G4:1 Bb4:1 | A4:3 r:1",
     "Dmaj7 | Bm7 | Em7 | A7sus A7 | F#m7 | Em7 | Gm6 | D6 A7sus"),
  B=("B4:1 D5:1 F#5:1.5 E5:.5 | D5:3 r:1 | A4:1 C#5:1 E5:1.5 D5:.5 | C#5:3 r:1 | G4:1 B4:1 D5:1.5 C#5:.5 | B4:2 G#4:2 | G4:2 B4:2 | C#5:2 r:2",
     "Gmaj7 | Gm6 | F#m7 | Bm7 | Em7 | E7 | Em7 | A7"),
  C=("B4:1 D5:1 F#5:1.5 E5:.5 | D5:3 r:1 | E5:1.5 D5:.5 A4:1 C#5:1 | D#5:2 C5:2 | B4:1.5 A4:.5 E4:1 G4:1 | C#5:1.5 B4:.5 F#4:1 G4:1 | D5:4 | A4:1 F#4:3",
     "Gmaj7 | Gm6 | F#m7 | B7b9 | Em7 | A7 | Gm6 | D6")),

 dict(name='Goodnight, Howelsen Hill', bpm=58, beats=4, form='ABc', lead=['piano', 'vibes'], solo=['guitar'],
  key='Ab', swing=.57, end='hold', structure='ABA (24 bars)', by=ME,
  motif='A held note, a small curl above it and home again (C . Eb Db Bb | C), rocking like a lullaby; the bridge opens into wide, slow leaps.',
  why_not_known='A lullaby curl around the third, moved through ii, iii and the borrowed iv minor. Lullaby shapes are simple by nature, but this curl and its sequence were written here and match no lullaby I know.',
  A=("C5:2 Eb5:.5 Db5:.5 Bb4:1 | C5:3 r:1 | Bb4:2 Db5:.5 C5:.5 Ab4:1 | Bb4:3 r:1 | Eb5:2 Gb5:.5 F5:.5 Eb5:1 | Db5:3 r:1 | Bb4:2 E5:.5 Db5:.5 Bb4:1 | C5:3 r:1",
     "Abmaj7 | Cm7 | Bbm7 | Gb7#11 | Cm7 F7b9 | Bbm7 | Dbm6 | Ab6 Eb7sus"),
  B=("r:1 Ab4:1 F5:2 | E5:1 Db5:1 Bb4:2 | r:1 G4:1 Eb5:2 | C5:1 A4:1 Gb4:2 | r:1 F4:1 Db5:2 | Bb4:1 G4:1 E4:2 | Ab4:1 C5:1 D5:1 F5:1 | Db5:2 r:2",
     "Dbmaj7 | Dbm6 | Cm7 | F7b9 | Bbm7 | C7b9 | Fm7 Bb7 | Bbm7 Eb7"),
  c=("C5:2 Eb5:.5 Db5:.5 Bb4:1 | C5:3 r:1 | Bb4:2 Db5:.5 C5:.5 Ab4:1 | Bb4:3 r:1 | Eb5:2 Gb5:.5 F5:.5 Eb5:1 | Db5:2 G4:1 Bb4:1 | Ab4:4 | r:1 Ab4:1 C5:2",
     "Abmaj7 | Cm7 | Bbm7 | Gb7#11 | Cm7 F7b9 | Bbm7 Eb7 | Dbm6 | Ab6")),
]

# ---------------------------------------------------------------- self-check
# Notes that may stand on a strong beat or be held for a beat and a half, in semitones above the root: chord tones plus the usual colours.
FITS = {'maj7': {2, 4, 6, 7, 9, 11}, '6': {0, 2, 4, 7, 9, 11}, 'm7': {0, 2, 3, 5, 7, 10}, 'm6': {0, 2, 3, 5, 7, 9, 11}, 'mmaj7': {0, 2, 3, 5, 7, 9, 11},
        '7': {0, 2, 4, 7, 9, 10}, '7sus': {0, 2, 5, 7, 9, 10}, '7#11': {0, 2, 4, 6, 7, 9, 10}, '7b9': {0, 1, 3, 4, 7, 8, 10}, 'm7b5': {0, 3, 5, 6, 8, 10}, 'dim7': {0, 2, 3, 5, 6, 8, 9, 11}}
# Interval openings (semitones) of familiar tunes, recalled from memory. A coarse tripwire only, not a clearance search.
KNOWN = {'Autumn Leaves': [2, 1, 5, 0], 'Fly Me to the Moon': [-1, -2, -2, -2, 2, 2, 3], 'Over the Rainbow': [12, -1, -4, 2, 2, 1], 'Moon River': [7, -2, -1, -2, -2], 'My Funny Valentine': [2, 1, -1, 1, -1],
         'The Girl from Ipanema': [-3, 0, -2, 5, -3], 'Let It Snow': [0, 12, 0, -2, -1, -2], 'White Christmas': [1, -1, -1, 1, 1, 1], 'Have Yourself a Merry Little Christmas': [4, 3, 5, -5, -2, -1], 'My Favorite Things': [7, 0, -5, -2, 0],
         'Round Midnight': [5, 2, 5, -4], 'In a Sentimental Mood': [3, 2, 2, 3, 2], 'What a Wonderful World': [4, 1, 4, 0], 'Edelweiss': [3, 7, -2, -5], 'Corcovado': [-2, 2, -2, 2, -2], 'Frosty the Snowman': [-3, 1, 2, 5],
         'Rudolph': [2, -2, -3, 8, -3], 'Santa Claus Is Comin to Town': [-3, 1, 2, 0, 0], 'Carol of the Bells': [-1, 1, -3], 'As Time Goes By': [1, -1, -2, -2, 2], 'Blue Bossa': [12, -2, -2, -1, -2], 'Happy Birthday': [0, 2, -2, 5, -1]}

def runs(seq, n): return {tuple(seq[i:i + n]) for i in range(len(seq) - n + 1)}
def steps(mel): return [y[2] - x[2] for x, y in zip(mel, mel[1:])], [round(y[0] - x[0], 2) for x, y in zip(mel, mel[1:])]

def check(show=True):
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import compose as C
    C.Q.update(EXTRA_Q); bad, info, rows = [], [], []; say = lambda T, m: bad.append(f"{T['name']}: {m}")
    for T in TUNES_ORIGINALS:
        bt = T['beats']
        try: mel, chs, _ = C.chorus(T); band = C.Band(T)  # parse() asserts that bars add up, bar counts agree and chords exist
        except AssertionError as e: say(T, f'does not parse: {e}'); continue
        want = 24 if '24' in T['structure'] else 32; n = len(chs); at = lambda b, x: [c for y, c in chs[b] if y <= x + 1e-6][-1]
        if n != want: say(T, f'{n} bars, expected {want}')
        if not 54 <= T['bpm'] <= 104: say(T, 'tempo outside 54-104')
        if len(chs[-1]) > 1 or chs[-1][0][1][1] not in ('6', 'm6') or C.tonic(mel, chs, bt) != chs[-1][0][1]: say(T, 'last bar must be one tonic chord')
        for s in T['form']:                               # written lengths must not run into the next section's pickup
            m, _ = C.parse(T[s], bt)
            if any(y[0] < x[0] + x[1] - 1e-6 for x, y in zip(m, m[1:])): say(T, f'section {s}: overlapping notes')
            if T.get('pickup') and m[-1][0] + m[-1][1] > len(T[s][0].split('|')) * bt - 1 + 1e-6: say(T, f'section {s} runs into the next pickup')
        top, low = max(p for *_, p in mel), min(p for *_, p in mel); col = res = strong = 0
        for w, (lo, hi, _) in C.RANGE.items():            # the engine may give any of the three players a share of the tune
            o = band.fit(w, mel)
            if low + o < lo - 2 or top + o > hi + 2: say(T, f'{w} would play {low + o}-{top + o}, well outside {lo}-{hi}')
        for i, (a, d, p) in enumerate(mel):
            if a < 0: continue
            b, x = int(a // bt), a % bt; r, q = at(b, x); k = (p - r) % 12; nxt = mel[i + 1] if i + 1 < len(mel) else None; joined = nxt and nxt[0] - a - d < .01; where = f'bar {b + 1} beat {x + 1:g}'
            if x == 0 or (bt == 4 and x == 2) or d >= 1.5 or any(abs(y - x) < 1e-6 for y, _ in chs[b]):
                strong += 1; col += k not in C.Q[q][1]
                if k not in FITS[q]:
                    if joined and 0 < abs(nxt[2] - p) <= 2 and d <= 2: res += 1
                    else: say(T, f'{where}: note {p} does not fit {q} on {r} and does not resolve by step')
            if q == 'maj7' and k in (0, 5) and d >= 1: say(T, f'{where}: {"root" if k == 0 else "fourth"} held against a maj7')
            for y, (r2, q2) in chs[b]:                    # a note held across a chord change
                if x < y < x + d - 1e-6 and (p - r2) % 12 not in FITS[q2]: say(T, f'{where}: held note {p} clashes with {q2} on {r2}')
            if nxt and abs(nxt[2] - p) > 12: say(T, f'{where}: leap wider than an octave')
            if joined and abs(nxt[2] - p) in (10, 11): say(T, f'{where}: awkward seventh leap')
        iv, ln = steps(mel); rhythm = lambda b: [(round(a % bt, 2), d) for a, d, p in mel if a // bt == b]; back = sum(rhythm(b) == rhythm(0) for b in range(n)); rows.append((T, iv, ln))
        if back < 4: say(T, f'opening rhythm returns only {back} times')
        info.append(f"{T['name']:28s} {T['key']:8s} {bt}/4 {T['bpm']:3d}  {T['structure']:14s} notes {len(mel):3d}  range {low}-{top}  strong {strong:2d} (colour {col:2d}, resolving {res})  steps {sum(abs(v) <= 2 for v in iv) / len(iv):.0%}  silence {1 - sum(d for _, d, _ in mel) / (n * bt):.0%}  opening rhythm x{back}  chorus {n * bt * 60 / T['bpm']:.0f} s, as arranged {band.end:.0f} s")
        opens = [steps(C.parse(T[s], bt)[0])[0] for s in T['form']]
        for name, k in KNOWN.items():                     # long outlines are looked for anywhere, short ones where a section starts
            if any(o[:len(k)] == k for o in opens) or (len(k) >= 5 and tuple(k) in runs(iv, len(k))): say(T, f'same interval outline as {name}')
    near = []; own = {T['name'] for T in TUNES_ORIGINALS}; others = [(T, *steps(C.chorus(T)[0])) for T in C.library() if T['name'] not in own]
    for i, (T, iv, ln) in enumerate(rows):                # originals against each other and against every other tune in the programme
        for U, iv2, ln2 in rows[i + 1:] + others:
            a, b = runs(list(zip(iv, ln)), 4), runs(list(zip(iv2, ln2)), 4); near.append((len(a & b) / min(len(a), len(b)), T['name'], U['name']))
            if runs(list(zip(iv, ln)), 6) & runs(list(zip(iv2, ln2)), 6): say(T, f"shares a run of seven notes, same rhythm, with {U['name']}")
            if runs(iv, 7) & runs(iv2, 7): say(T, f"shares a run of eight notes with {U['name']}")
            if iv[:4] == iv2[:4]: say(T, f"opens like {U['name']}")
    if len({T['key'] for T in TUNES_ORIGINALS}) < len(TUNES_ORIGINALS): bad.append('two pieces share a key')
    if show:
        print(*info, sep='\n'); print(f'\nCompared with {len(others)} other tunes. Closest pairs (share of 5-note cells with the same intervals and rhythm):'); [print(f'  {s:.0%}  {a} / {b}') for s, a, b in sorted(near, reverse=True)[:4]]
        print('\n' + ('\n'.join('FAIL ' + b for b in bad) if bad else f'OK: {len(TUNES_ORIGINALS)} pieces, no failures'))
    return bad

if __name__ == '__main__': raise SystemExit(1 if check() else 0)
