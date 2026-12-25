"""Eleven more original winter pieces, mostly slow and tender, written for this project (2026). Same dict format as TUNES in compose.py.

Everything here is newly written: no melody, arrangement, sample or loop was taken from anywhere. The harmony uses stock devices of the
idiom (ii-V-I, line cliche, tritone substitute, minor plagal cadence, modal vamp), which nobody owns.

compose.py loads this file by itself (library()), chord qualities in EXTRA_Q included.
To check: python music/tunes_more_originals_a.py        # exits 1 if anything fails; compares with every other tune in the programme

Lower case section letters are variant endings of an earlier section, as in tunes_originals.py. The last bar of every chart is one tonic chord
and carries the last melody note, because the engine builds introductions, tags and endings out of the last four bars.
key, structure, motif and nearest are notes that compose.py ignores; 'nearest' names the known music that came closest, from memory."""

# quality -> (rootless voicing, chord tones for lines, scale), as Q in compose.py. The first three are the same as in tunes_originals.py.
EXTRA_Q = {
 '7sus':  ([5, 7, 10, 14], [0, 5, 7, 10], [0, 2, 4, 5, 7, 9, 10]),
 '7#11':  ([4, 6, 10, 14], [0, 4, 7, 10], [0, 2, 4, 6, 7, 9, 10]),
 'mmaj7': ([3, 7, 11, 14], [0, 3, 7, 11], [0, 2, 3, 5, 7, 9, 11]),
 'aug':   ([4, 8, 12, 14], [0, 4, 8], [0, 2, 4, 6, 8, 11]),
}
ME = 'original, written for this project, 2026'

TUNES = [
 dict(name='Rooftops Under Snow', short=True, bpm=63, beats=4, form='AaBc', lead=['piano', 'guitar'], solo=['vibes'],
  key='C', swing=.57, intro='turn', end='tag', structure='AABA', by=ME,
  motif='A ladder against a snowy roof: up a third, half a step back, up again and ease down (A C B E | D), then once more a tone lower, starting away from home on the IV chord. The third time it does not stop: it runs on up to F and walks all the way down. The bridge opens the ladder into wide arpeggios in E major.',
  nearest='Autumn Leaves also climbs and is answered a tone lower, but in straight steps from a pickup. The Summer Knows shares the rise-and-ease shape (5 1 b3 2 against 6 1 7 3 2 here), with other intervals.',
  A=("A4:1 C5:1.5 B4:.5 E5:1 | D5:3 r:1 | G4:1 B4:1.5 A4:.5 D5:1 | C#5:3 r:1 | F4:.5 A4:.5 C5:1 F5:2 | E5:1.5 D5:.5 B4:1 A4:1 | G4:1 B4:1 E5:2 | r:1 Bb4:1 D5:2",
     "Fmaj7 | Bb7#11 | Em7 | A7b9 | Dm7 | G7 | Cmaj7 | Gm7 C7"),
  a=("A4:1 C5:1.5 B4:.5 E5:1 | D5:3 r:1 | G4:1 B4:1.5 A4:.5 D5:1 | C#5:3 r:1 | F4:.5 A4:.5 C5:1 F5:2 | E5:1.5 D5:.5 B4:1 D5:1 | C5:3 r:1 | r:2 F#4:1 A4:1",
     "Fmaj7 | Bb7#11 | Em7 | A7b9 | Dm7 | G7 | C6 | F#m7 B7"),
  B=("G#4:1 B4:1 D#5:2 | F#5:1.5 E5:.5 C#5:2 | A4:1 C#5:1 E5:2 | G#5:1.5 F#5:.5 D#5:1 r:1 | G5:2.5 F#5:.5 D5:1 | C#5:1 E5:1 Bb4:2 | F5:1.5 E5:.5 D5:1 B4:1 | Bb4:2 r:2",
     "Emaj7 | C#m7 | F#m7 | B7 | Em7 | A7b9 | Dm7 G7 | Gm7 C7"),
  c=("A4:1 C5:1.5 B4:.5 E5:1 | D5:3 r:1 | G4:1 B4:1.5 A4:.5 D5:1 | C#5:3 r:1 | F4:.5 A4:.5 C5:1 F5:2 | E5:1.5 D5:.5 B4:1 E5:1 | D5:1.5 C5:.5 Ab4:2 | G4:4",
     "Fmaj7 | Bb7#11 | Em7 | A7b9 | Dm7 | G7 | Fm6 | C6")),

 dict(name='Hush, Says the Snow', bpm=66, beats=3, form='AB', lead=['vibes', 'guitar'], solo=['piano'],
  key='E', swing=.55, intro='quote', end='hold', structure='AB (16 bars)', by=ME,
  motif='A cradle: a long note, two quick steps up, and back down again (B . C# D# | B . G#), rocked a step higher and then darkened by the minor iv.',
  nearest='Brahms\' Cradle Song shares the mood and the key-note world, not the line: it opens with a repeated third and a leap of a third.',
  A=("B4:2 C#5:.5 D#5:.5 | B4:2 G#4:1 | C#5:2 D#5:.5 E5:.5 | C5:2 r:1 | D#5:2 E5:.5 F#5:.5 | F5:2 D5:1 | C#5:2 A4:1 | F#4:2 r:1",
     "Emaj7 | C#m7 | Amaj7 | Am6 | G#m7 | C#7b9 | F#m7 | B7sus B7"),
  B=("B4:2 C#5:.5 D#5:.5 | G#5:2 D5:1 | C#5:2 E5:1 | F#5:1 E5:1 C5:1 | D#5:1.5 B4:.5 F#4:1 | A4:1 C#5:1 D#5:1 | C5:1.5 B4:.5 A4:1 | G#4:3",
     "Emaj7 | E7 | Amaj7 | Am6 | G#m7 | F#m7 B7 | Am6 | E6")),

 dict(name='Twelve Below', bpm=72, beats=4, form='A', lead=['guitar', 'piano'], solo=['piano', 'vibes'],
  key='F minor', swing=.62, intro='bass', end='vamp', structure='12-bar minor blues', by=ME,
  motif='One hushed call that never changes (C Ab Bb G) while the chords change under it: i, iv, bVI. The answers between climb a little higher each time, to a Gb over the slipped ii-V.',
  nearest='Slow minor blues heads in general; the call hangs on the ninth instead of circling root and third, which sets it apart from Equinox or Birks\' Works as I remember them.',
  A=("r:.5 C5:.5 Ab4:.5 Bb4:.5 G4:2 | r:1 Ab4:.5 C5:.5 Eb5:2 | r:.5 C5:.5 Ab4:.5 Bb4:.5 G4:2 | r:1 A4:.5 C5:.5 Eb5:2 | r:.5 C5:.5 Ab4:.5 Bb4:.5 G4:2 | r:1 Bb4:.5 Db5:.5 F5:2 | r:.5 Eb5:.5 C5:.5 Db5:.5 Bb4:2 | r:1 B4:.5 Eb5:.5 Gb5:1 F5:1 | r:.5 C5:.5 Ab4:.5 Bb4:.5 G4:2 | r:1 Bb4:.5 Db5:.5 E5:1.5 Db5:.5 | C5:1 Ab4:.5 Bb4:.5 G4:2 | F4:3 r:1",
     "Fm7 | Bbm7 | Fm7 | F7b9 | Bbm6 | Eb7 | Abmaj7 | Abm7 Db7 | Dbmaj7 | Gm7b5 C7b9 | Bbm6 | Fm6")),

 dict(name='Falling, Still Falling', bpm=80, beats=4, form='AaBc', lead=['vibes', 'piano'], solo=['guitar'],
  key='B minor (dorian)', swing=.5, intro='pedal', end='vamp', structure='AABA', by=ME,
  motif='A flake sinks four notes in a lilting short-long gait and is caught by the air a third higher (C# B A E | G#); another falls from higher (F# E D A | B). A lift through the chord carries it back and the first fall closes the phrase. In the bridge the wind turns the fall into a rise, a minor third higher; the last time the lift goes on to the top note of the tune.',
  nearest='So What and Impressions share the plan (dorian AABA, a shifted bridge) and nothing else. A sinking dorian phrase is common folk stock; this gait, from the second degree down to a held sixth, matches no song I can recall. The first version was a chain of wide leaps, hard to hum; the second had the opening notes of We Three Kings. Both were replaced.',
  A=("C#5:1 B4:.5 A4:1.5 E4:1 | G#4:3 r:1 | F#5:1 E5:.5 D5:1.5 A4:1 | B4:3 r:1 | B4:1 D5:.5 F#5:1.5 E5:1 | D5:2 B4:2 | C#5:1 B4:.5 A4:1.5 F#4:1 | B4:3 r:1",
     "Bm7 | E7 | Bm7 | E7 | Gmaj7 | Em7 | F#m7 | Bm7"),
  a=("C#5:1 B4:.5 A4:1.5 E4:1 | G#4:3 r:1 | F#5:1 E5:.5 D5:1.5 A4:1 | B4:3 r:1 | B4:1 D5:.5 F#5:1.5 E5:1 | D5:2 B4:2 | E5:1 D5:.5 B4:1.5 G4:1 | A4:3 r:1",
     "Bm7 | E7 | Bm7 | E7 | Gmaj7 | Gmaj7 | Em7 | A7sus"),
  B=("A4:1 C5:.5 D5:1.5 F5:1 | E5:3 r:1 | C5:1 D5:.5 F5:1.5 G5:1 | F5:3 r:1 | G5:2 E5:1 D5:1 | C5:3 r:1 | B4:1 D5:.5 E5:1.5 G5:1 | C#5:2 E5:1 r:1",
     "Dm7 | G7 | Dm7 | Ebmaj7 | Cmaj7 | Am7 | Em7 | F#7sus"),
  c=("C#5:1 B4:.5 A4:1.5 E4:1 | G#4:3 r:1 | F#5:1 E5:.5 D5:1.5 A4:1 | B4:3 r:1 | B4:1 D5:.5 F#5:1.5 A5:1 | G5:2 E5:2 | C#5:1 B4:.5 A4:1.5 F#4:1 | B4:4",
     "Bm7 | E7 | Bm7 | E7 | Gmaj7 | Em7 | F#m7 | Bm6")),

 dict(name='One Far Bell', bpm=56, beats=4, form='ABC', lead=['vibes', 'piano'], solo=['guitar'],
  key='G minor', swing=.57, intro='pedal', end='hold', structure='ABC (24 bars)', by=ME,
  motif='A bell tolls the same D at the head of every bar while the chord beneath it changes: fifth, seventh, ninth, sixth, third, raised fourth. Between strokes a small tune walks by step below it (Bb A | G A | Bb C | A). At the end the lower voice sinks by semitones (G F# F E) and the bell has the last note.',
  nearest='The sinking inner voice is the old minor line cliche (My Funny Valentine, Chim Chim Cher-ee among many); the tolled common tone and the notes around it are mine. No Westminster figure, no Carol of the Bells figure. The first version of the middle part rose 3-5-7-8 like Beauty and the Beast and was rewritten.',
  A=("D5:1.5 r:.5 Bb4:1 A4:1 | D5:1.5 r:.5 G4:1 A4:1 | D5:1.5 r:.5 Bb4:1 C5:1 | D5:1.5 r:.5 A4:2 | D5:1.5 r:.5 C5:1 F4:1 | D5:1.5 r:.5 G4:1 Bb4:1 | Eb5:1.5 D5:.5 C5:2 | F#4:3 r:1",
     "Gm7 | Ebmaj7 | Cm7 | F7 | Bbmaj7 | Abmaj7 | Am7b5 | D7b9"),
  B=("r:.5 B4:.5 D5:1 F#5:2 | E5:2.5 D5:.5 B4:1 | r:.5 G4:.5 Bb4:1 D5:2 | C5:2.5 A4:.5 C5:1 | D5:2 F5:1 A5:1 | G5:2 D5:1 Bb4:1 | C5:1.5 D5:.5 Eb5:2 | C5:1 A4:1 F#4:1 r:1",
     "Gmaj7 | Em7 | Cm7 | F7 | Bbmaj7 | Ebmaj7 | Am7b5 | D7b9"),
  C=("D5:1.5 r:.5 Bb4:1 G4:1 | D5:1.5 r:.5 Bb4:1 F#4:1 | D5:1.5 r:.5 Bb4:1 F4:1 | D5:1.5 r:.5 Bb4:1 E4:.5 r:.5 | D5:1.5 r:.5 G4:1 Bb4:1 | C5:1 A4:1 F#4:2 | G4:1 A4:1 C5:1 Eb5:1 | D5:4",
     "Gm6 | Gmmaj7 | Gm7 | C7 | Ebmaj7 | D7b9 | Cm6 | Gm6")),

 dict(name='Skaters Gone Home', bpm=92, beats=3, form='ABAC', lead=['guitar', 'vibes'], solo=['piano'],
  key='A', intro='quote', end='tag', structure='ABAC', by=ME,
  motif='Two long equal strokes across the three beats, one high, one low, then a small glide upward (E G# | A). Traced a tone lower, then opened out. The very last stroke has a minor shadow in it (F B | C#).',
  nearest='Nothing specific for the notes; two against three is a common waltz device. An earlier version walked E B C# like the bass of Pachelbel\'s canon and was rewritten. Not Waldteufel\'s Skaters.',
  A=("E5:1.5 G#4:1.5 | A4:3 | D5:1.5 F#4:1.5 | G#4:2 r:1 | E5:1.5 G#5:1.5 | F#5:1 E5:1 A#4:1 | B4:1.5 D5:1.5 | C#5:2 r:1",
     "Amaj7 | Dmaj7 | G#m7b5 | C#7b9 | F#m7 | F#7b9 | Bm7 | E7"),
  B=("F#5:1.5 A4:1.5 | B4:3 | E5:1.5 G#4:1.5 | A#4:2 r:1 | B4:1 D5:1 F#5:1 | A5:2 F#5:1 | E5:1.5 D5:1.5 | B4:2 r:1",
     "Dmaj7 | Dm6 | C#m7 | F#7b9 | Bm7 | E7sus | Bm7 | E7"),
  C=("F#5:1.5 A4:1.5 | B4:3 | E5:1.5 G#4:1.5 | Bb4:1 D5:1 F#5:1 | D5:1.5 A4:1.5 | C#5:1.5 G#4:1.5 | F5:1.5 B4:1.5 | C#5:3",
     "Dmaj7 | Dm6 | C#m7 | C7#11 | Bm7 | E7 | Dm6 | A6")),

 dict(name='The Quiet After the Plow', bpm=60, beats=4, form='ABa', lead=['guitar', 'piano'], solo=['vibes'],
  key='C# minor', swing=.57, intro='bass', end='tag', structure='ABA (24 bars)', by=ME,
  motif='Plain and even as a hymn, nearly all steps and thirds: a long second degree, one step up, a drop and home (D# . E B | C#). The second time the drop goes on lower and climbs back by step to a long F#, which walks down to the leading note. The middle opens in E major, turns through G and holds the one high A.',
  nearest='Minor hymns and laments in general. The first theme sank like the Adagio in G minor known as Albinoni\'s (Giazotto, 1958); the second (5 . 4 b7 | 6, then the same higher) had the outline and rhythm of Stella by Starlight. Both were thrown out; this third one starts on the second degree and shares neither.',
  A=("D#5:2 E5:1 B4:1 | C#5:3 r:1 | E5:1 C#5:1 A4:1 B4:1 | G#4:3 r:1 | D#5:2 E5:1 B4:1 | A4:1 B4:1 C#5:1.5 D#5:.5 | F#5:2 E5:1 D#5:1 | C5:3 r:1",
     "C#m7 | Amaj7 | F#m7 | Emaj7 | C#m7 | A7#11 | D#m7b5 G#7b9 | G#7b9"),
  B=("G#5:2 F#5:1 D#5:1 | B4:3 r:1 | E5:2 C#5:1 G#4:1 | F#4:3 r:1 | B4:1 D5:1 F#5:2 | E5:2 D5:1 B4:1 | C#5:1 F#5:1 A5:2 | F#5:1.5 E5:.5 D#5:1 C5:1",
     "Emaj7 | C#m7 | Amaj7 | Am6 | Gmaj7 | Cmaj7 | D#m7b5 | G#7b9"),
  a=("D#5:2 E5:1 B4:1 | C#5:3 r:1 | E5:1 C#5:1 A4:1 B4:1 | G#4:3 r:1 | D#5:2 E5:1 B4:1 | A4:1 B4:1 C#5:1.5 D#5:.5 | F#5:2 D#5:1 C5:1 | C#5:4",
     "C#m7 | Amaj7 | F#m7 | Emaj7 | C#m7 | A7#11 | D#m7b5 G#7b9 | C#m6")),

 dict(name='Quilt and Candle', bpm=68, beats=4, form='AaBc', lead=['piano', 'vibes'], solo=['guitar'],
  key='Gb', swing=.58, intro='quote', end='tag', structure='AABA', by=ME,
  motif='The same warm sigh again and again (Bb F Eb Bb) while one inner voice climbs under it (Db D Eb E). The odd note of that climb, D, then becomes the home of the bridge.',
  nearest='The climbing fifth is an old cliche (many ballads use it); the sigh over it opens with a leap from third to seventh, unlike any of those I can recall.',
  A=("r:.5 Bb4:.5 F5:1.5 Eb5:.5 Bb4:1 | D5:3 r:1 | r:.5 Bb4:.5 F5:1.5 Db5:.5 Bb4:1 | E5:3 r:1 | r:.5 Eb5:.5 Gb5:1.5 F5:.5 Db5:1 | D5:3 r:1 | Db5:1.5 B4:.5 Gb4:2 | Ab4:3 r:1",
     "Gb6 | Gbaug | Gb6 | Gb7 | Bmaj7 | Bm6 | Abm7 | Db7sus Db7"),
  a=("r:.5 Bb4:.5 F5:1.5 Eb5:.5 Bb4:1 | D5:3 r:1 | r:.5 Bb4:.5 F5:1.5 Db5:.5 Bb4:1 | E5:3 r:1 | r:.5 Eb5:.5 Gb5:1.5 F5:.5 Db5:1 | D5:3 r:1 | Db5:1 B4:1 F4:1 Ab4:1 | Gb4:3 r:1",
     "Gb6 | Gbaug | Gb6 | Gb7 | Bmaj7 | Bm6 | Abm7 Db7 | Gb6"),
  B=("F#5:2 E5:1 C#5:1 | D5:1.5 C#5:.5 A4:1 r:1 | G5:2 F#5:1 D5:1 | E5:1.5 C#5:.5 B4:1 r:1 | F#5:1 A5:2 F#5:1 | Ab5:2 D5:1 B4:1 | Bb4:1 Db5:1 C5:2 | B4:1 Eb5:2 r:1",
     "Dmaj7 | Bm7 | Em7 | A7 | Dmaj7 | Fm7b5 Bb7b9 | Ebm7 Ab7 | Abm7 Db7"),
  c=("r:.5 Bb4:.5 F5:1.5 Eb5:.5 Bb4:1 | D5:3 r:1 | r:.5 Bb4:.5 F5:1.5 Db5:.5 Bb4:1 | E5:3 r:1 | r:.5 Eb5:.5 Bb5:1.5 Ab5:.5 F5:1 | D5:3 r:1 | Db5:1 B4:1 F4:1 Ab4:1 | Gb4:4",
     "Gb6 | Gbaug | Gb6 | Gb7 | Bmaj7 | Bm6 | Abm7 Db7 | Gb6")),

 dict(name='White Between the Pines', bpm=100, beats=4, form='ABAC', lead=['guitar', 'piano'], solo=['vibes', 'piano'], feel='bossa',
  key='G# minor', intro='bass', end='vamp', structure='ABAC', by=ME,
  motif='An off-beat leap up a fifth that spills back through the chord to the ninth (B F# D# A#), seen between the trunks, then a tone lower; the third time it is turned over and climbs (G# B D# F#).',
  nearest='The straight, quiet sway is the general bossa manner; the hook leaps up first and then falls, where the well-known ones hover on one or two notes.',
  A=("r:.5 B4:.5 F#5:1 D#5:.5 A#4:1.5 | r:.5 B4:1 C#5:2.5 | r:.5 A4:.5 E5:1 C#5:.5 G#4:1.5 | r:.5 A4:1 B4:2.5 | r:.5 G#4:.5 B4:.5 D#5:1 F#5:1.5 | E5:2.5 D#5:.5 r:1 | C#5:1.5 E5:1.5 G#5:1 | G5:2.5 r:1.5",
     "G#m7 | C#7 | F#m7 | B7 | Emaj7 | C#m7 | A#m7b5 | D#7b9"),
  B=("G#5:1.5 E5:.5 C#5:2 | D#5:1.5 C#5:.5 B4:1 r:1 | E5:1.5 C#5:.5 G#4:2 | B4:1.5 A#4:.5 F#4:1 r:1 | r:.5 E5:.5 B5:1 G#5:.5 D#5:1.5 | r:.5 C#5:1 E5:2.5 | D#5:1.5 C#5:.5 A#4:2 | G#4:2 G4:1 r:1",
     "Amaj7 | G#m7 | Amaj7 | G#m7 | C#m7 | F#7 | Bmaj7 | A#m7b5 D#7b9"),
  C=("G#5:1.5 E5:.5 C#5:2 | D#5:1.5 C#5:.5 B4:1 r:1 | r:.5 E5:.5 B5:1 G#5:.5 D#5:1.5 | r:.5 C#5:1 E5:2.5 | D#5:1.5 B4:.5 G#4:2 | C#5:1.5 A#4:.5 G4:2 | r:.5 A#4:.5 E5:1 C#5:.5 A#4:1.5 | G#4:3 r:1",
     "Amaj7 | G#m7 | C#m7 | F#7 | Emaj7 | D#7b9 | C#m6 | G#m6")),

 dict(name='Mittens on the Radiator', bpm=104, beats=4, form='AaBc', lead=['piano', 'vibes'], solo=['guitar', 'piano'],
  key='B', swing=.64, intro='bass', end='tag', structure='AABA', by=ME,
  motif='Everything comes in pairs: two low notes, two high notes, a beat of air (F# F# D# D#), over an old round of dominants. Sixteen bars in four-bar phrases.',
  nearest='Paired notes with a leap recall Twinkle, Twinkle, so the leap is a sixth, the pairs are syncopated and the second pair moves to a tritone.',
  A=("F#4:.5 F#4:1 D#5:.5 D#5:1 r:1 | C5:.5 C5:1 F#5:.5 F#5:1 r:1 | F5:.5 D#5:.5 r:.5 B4:.5 A#4:1 r:1 | C#5:.5 C#5:1 A#4:.5 F#4:1 r:1", "B6 | G#7 | C#7 | F#7"),
  a=("F#4:.5 F#4:1 D#5:.5 D#5:1 r:1 | C5:.5 C5:1 F#5:.5 F#5:1 r:1 | E5:.5 D#5:.5 r:.5 C#5:.5 A#4:1 G#4:1 | B4:.5 B4:1.5 r:2", "B6 | G#7 | C#m7 F#7 | B6 B7"),
  B=("G#5:1.5 F#5:.5 D#5:1 B4:1 | D5:1.5 B4:.5 G#4:1 r:1 | F#5:1.5 C#5:.5 C5:1 D#5:1 | F5:1.5 C#5:.5 E5:1 r:1", "Emaj7 | Fdim7 | D#m7 G#7b9 | C#7 F#7"),
  c=("F#4:.5 F#4:1 D#5:.5 D#5:1 r:1 | C5:.5 C5:1 F#5:.5 F#5:1 r:1 | E5:.5 D#5:.5 r:.5 C#5:.5 A#4:1 C#5:1 | B4:3 r:1", "B6 | G#7 | C#m7 F#7 | B6")),

 dict(name='Snowed In by Evening', bpm=76, beats=3, form='AaBc', lead=['vibes', 'guitar'], solo=['piano'],
  key='C minor', swing=.56, intro='bass', end='hold', structure='AABA', by=ME,
  motif='After a beat of silence, two small steps and a wide reach to a held note (G Ab | Eb). The bridge says the same words in F# major, a world away (C# D# | A#), and the last bar rests on the note the tune began with.',
  nearest='Starting on the second beat of a slow waltz bar recalls the first Gymnopedie; the steps and the reach are different.',
  A=("r:1 G4:1 Ab4:1 | Eb5:3 | r:1 Ab4:1 Bb4:1 | F5:3 | r:1 Bb4:1 C5:1 | G5:2 Eb5:1 | F5:1 D5:1 Ab4:1 | B4:2 r:1",
     "Cm6 | Abmaj7 | Fm7 | Bb7 | Ebmaj7 | Abmaj7 | Dm7b5 | G7b9"),
  a=("r:1 G4:1 Ab4:1 | Eb5:3 | r:1 Ab4:1 Bb4:1 | F5:3 | r:1 Bb4:1 C5:1 | G5:2 Eb5:1 | F5:1 D5:1 B4:1 | C5:2 r:1",
     "Cm6 | Abmaj7 | Fm7 | Bb7 | Ebmaj7 | Abmaj7 | Dm7b5 G7b9 | Cm6"),
  B=("r:1 C#5:1 D#5:1 | A#5:3 | r:1 B4:1 C#5:1 | G#5:3 | F5:1 Db5:1 G4:1 | C5:2 Eb5:1 | F5:2 Ab5:1 | F5:1 B4:1 r:1",
     "F#maj7 | D#m7 | G#m7 | C#7 | Bbm7 Eb7 | Abmaj7 | Dm7b5 | G7b9"),
  c=("r:1 G4:1 Ab4:1 | Eb5:3 | r:1 Ab4:1 Bb4:1 | F5:3 | r:1 Bb4:1 C5:1 | G5:3 | F5:1 D5:1 Ab4:1 | G4:3",
     "Cm6 | Abmaj7 | Fm7 | Bb7 | Ebmaj7 | Abmaj7 | Fm6 | Cm6")),
]

# ---------------------------------------------------------------- self-check
# More interval openings (semitones) of familiar tunes, recalled from memory; with KNOWN in tunes_originals.py a coarse tripwire, not a clearance search.
KNOWN = {'Brahms, Cradle Song': [0, 3, -3, 0, 3], 'Twinkle, Twinkle': [0, 7, 0, 2, 0, -2], 'Westminster chimes': [-4, 2, -7], 'Manha de Carnaval': [8, -1, -2], 'The Godfather waltz': [5, 3, -1, -2, 3, -3],
         'Satie, Gymnopedie 1': [3, -2, -1, -5, -2, 2], 'Summertime': [-4, 4, -2, -2, 2, 2], 'Yesterday': [-2, 0, 4, 2, 2], 'Memory': [0, -1, 1, 2], 'Schubert, Ave Maria': [-1, 1, 4, -2, -2], 'Hallelujah': [3, 0, 0, 2, 0, 0],
         'Pachelbel, Canon (bass)': [-5, 2, -5, 1, -5], 'Beauty and the Beast': [3, 4, 1], 'Ode to Joy': [0, 1, 2, 0, -2, -1], 'Amazing Grace': [5, 4, -4, 4, -2], 'My Bonnie': [9, -2, -2, 2, -2, -3], 'Danny Boy': [1, 2, 2, -2], 'Misty': [-3, -5],
         'Albinoni/Giazotto, Adagio in G minor': [-2, -2, -1]}

def check(show=True):
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import compose as C, tunes_originals as O
    lib = C.library(); fits = dict(O.FITS, aug={0, 2, 4, 6, 8, 11}); known = {**O.KNOWN, **KNOWN}; bad, info, rows, near = [], [], [], []; say = lambda T, m: bad.append(f"{T['name']}: {m}")
    for T in TUNES:
        bt = T['beats']
        try: mel, chs, _ = C.chorus(T); band = C.Band(T)  # parse() asserts that bars add up, bar counts agree and chords exist
        except AssertionError as e: say(T, f'does not parse: {e}'); continue
        n = len(chs); at = lambda b, x: [c for y, c in chs[b] if y <= x + 1e-6][-1]; top, low = max(p for *_, p in mel), min(p for *_, p in mel); strong = col = res = 0
        if not 54 <= T['bpm'] <= 104: say(T, 'tempo outside 54-104')
        if len(chs[-1]) > 1 or chs[-1][0][1][1] not in ('6', 'm6') or C.tonic(mel, chs, bt) != chs[-1][0][1]: say(T, 'last bar must be one tonic chord')
        for w in C.KEYS:                                  # the engine may give any of these players a share of the tune; guests only where the tune fits them
            lo, hi, _ = C.RANGE[w]; o = band.fit(w, mel)
            if low + o < lo - 2 or top + o > hi + 2: say(T, f'{w} would play {low + o}-{top + o}, well outside {lo}-{hi}')
        for i, (a, d, p) in enumerate(mel):
            b, x = int(a // bt), a % bt; r, q = at(b, x); k = (p - r) % 12; nxt = mel[i + 1] if i + 1 < len(mel) else None; joined = nxt and nxt[0] - a - d < .01; where = f'bar {b + 1} beat {x + 1:g}'
            if x == 0 or (bt == 4 and x == 2) or d >= 1.5 or any(abs(y - x) < 1e-6 for y, _ in chs[b]):
                strong += 1; col += k not in C.Q[q][1]
                if k not in fits[q]:
                    if joined and 0 < abs(nxt[2] - p) <= 2 and d <= 2: res += 1
                    else: say(T, f'{where}: note {p} does not fit {q} on {r} and does not resolve by step')
            if q == 'maj7' and k in (0, 5) and d >= 1.5: say(T, f'{where}: {"root" if k == 0 else "fourth"} held against a maj7')
            for y, (r2, q2) in chs[b]:                    # a note held across a chord change
                if x < y < x + d - 1e-6 and (p - r2) % 12 not in fits[q2]: say(T, f'{where}: held note {p} clashes with {q2} on {r2}')
            if nxt and abs(nxt[2] - p) > 12: say(T, f'{where}: leap wider than an octave')
            if joined and abs(nxt[2] - p) in (10, 11): say(T, f'{where}: awkward seventh leap')
        iv, ln = O.steps(mel); rhythm = lambda b: [(round(a % bt, 2), d) for a, d, p in mel if a // bt == b]; back = sum(rhythm(b) == rhythm(0) for b in range(n)); rows.append((T, iv, ln)); peak = 1 + int(next(a for a, d, p in mel if p == top) // bt)
        if back < (3 if n < 32 else 4): say(T, f'opening rhythm returns only {back} times')
        opens = [O.steps(C.parse(T[s], bt)[0])[0] for s in T['form']]
        for name, k in known.items():                     # long outlines are looked for anywhere, short ones where a section starts
            if any(o[:len(k)] == k for o in opens) or (len(k) >= 5 and tuple(k) in O.runs(iv, len(k))): say(T, f'same interval outline as {name}')
        dist = sorted((sum(abs(x - y) for x, y in zip(opens[0], k)) / min(len(k), len(opens[0])), name) for name, k in known.items() if len(k) >= 4)[:2]
        info.append(f"{T['name']:26s} {T['key']:17s} {bt}/4 {T['bpm']:3d}  {n} bars  notes {len(mel):3d}  range {low}-{top}, first peak bar {peak}  strong {strong} (colour {col}, resolving {res})  steps {sum(abs(v) <= 2 for v in iv) / len(iv):.0%}  silence {1 - sum(d for _, d, _ in mel) / (n * bt):.0%}  opening rhythm x{back}  chorus {n * bt * 60 / T['bpm']:.0f} s, as arranged {band.end:.0f} s\n{'':28s}nearest listed openings (mean semitone difference): " + ', '.join(f'{b} {a:.1f}' for a, b in dist))
    own = {T['name'] for T in TUNES}; others = [(T, *O.steps(C.chorus(T)[0])) for T in lib if T['name'] not in own]
    for i, (T, iv, ln) in enumerate(rows):                # against each other and against every other tune in the programme
        for U, iv2, ln2 in rows[i + 1:] + others:
            a, b = O.runs(list(zip(iv, ln)), 4), O.runs(list(zip(iv2, ln2)), 4); near.append((len(a & b) / min(len(a), len(b)), T['name'], U['name']))
            if O.runs(list(zip(iv, ln)), 6) & O.runs(list(zip(iv2, ln2)), 6): say(T, f"shares a run of seven notes, same rhythm, with {U['name']}")
            if O.runs(iv, 7) & O.runs(iv2, 7): say(T, f"shares a run of eight notes with {U['name']}")
            if iv[:4] == iv2[:4]: say(T, f"opens like {U['name']}")
    if len({T['key'] for T in TUNES}) < len(TUNES): bad.append('two pieces share a key')
    if show:
        print(*info, sep='\n'); print(f'\nCompared with {len(others)} other tunes. Closest pairs (share of 5-note cells with the same intervals and rhythm):'); [print(f'  {s:.0%}  {a} / {b}') for s, a, b in sorted(near, reverse=True)[:8]]
        print('\n' + ('\n'.join('FAIL ' + b for b in bad) if bad else f'OK: {len(TUNES)} pieces, no failures'))
    return bad

if __name__ == '__main__': raise SystemExit(1 if check() else 0)
