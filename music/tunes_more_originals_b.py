"""Eleven more original winter pieces, mostly gently moving, written for this project (2026). Same dict format as TUNES in compose.py.

Everything here is newly written: no melody, arrangement, sample or loop was taken from anywhere. The harmony uses stock devices of the
idiom (ii-V chains, tritone substitutes, line cliches, modal vamps, minor plagal cadences), which nobody owns.

compose.py loads this file by itself (library()).   To check: python music/tunes_more_originals_b.py        # exits 1 if anything fails

Every letter in `form` is a section key; lower case is a variant ending of an earlier section. The last two bars of each chart are a cadence and one
tonic chord, because the engine builds introductions, tags and endings out of them. key, structure, motif and nearest (the familiar tunes that come
closest, judged from memory, and what differs) are notes that compose.py ignores."""

# quality -> (rootless voicing, chord tones for lines, scale), as Q in compose.py; the same entries as in tunes_originals.py
EXTRA_Q = {
 '7sus':  ([5, 7, 10, 14], [0, 5, 7, 10], [0, 2, 4, 5, 7, 9, 10]),
 '7#11':  ([4, 6, 10, 14], [0, 4, 7, 10], [0, 2, 4, 6, 7, 9, 10]),
 'mmaj7': ([3, 7, 11, 14], [0, 3, 7, 11], [0, 2, 3, 5, 7, 9, 11]),
}
ME = 'original, written for this project, 2026'

TUNES = [
 # easy medium swing at a whisper; the bass falls by semitones from iii (E Eb D Db C), the bridge visits E major and then F
 dict(name='Every Window Lit', bpm=96, beats=4, form='AaBc', lead=['piano', 'guitar'], solo=['vibes', 'piano'], swing=.64, intro='bass', end='tag',
  key='C', structure='AABA', by=ME,
  motif='Three notes climb a ladder and hold (G B D); after half a beat of air three notes come down another one (C A F#). Each pair starts a step lower; the bridge uses only the coming-down half.',
  nearest='Have Yourself a Merry Little Christmas also begins with a rising triad, but on its root, in even notes, and leaps on up the octave; this one starts on the fifth of the key, stops at three notes and answers with a diminished chord coming down.',
  A=("G4:1 B4:.5 D5:2 r:.5 | r:.5 C5:1 A4:.5 F#4:2 | F4:1 A4:.5 C5:2 r:.5 | r:.5 B4:1 G4:.5 F4:2 | E4:1 G4:.5 B4:2 r:.5 | r:.5 A4:1 B4:.5 Eb5:2 | D5:1 B4:1 G4:.5 Bb4:1 A4:.5 | F4:2 r:2",
     "Em7 | Ebdim7 | Dm7 | Db7#11 | Cmaj7 | F7#11 | Em7 A7b9 | Dm7 G7"),
  a=("G4:1 B4:.5 D5:2 r:.5 | r:.5 C5:1 A4:.5 F#4:2 | F4:1 A4:.5 C5:2 r:.5 | r:.5 B4:1 G4:.5 F4:2 | E4:1 G4:.5 B4:2 r:.5 | r:.5 A4:1 B4:.5 Eb5:2 | C5:1 A4:.5 F4:.5 E4:1 F4:1 | G4:3 r:1",
     "Em7 | Ebdim7 | Dm7 | Db7#11 | Cmaj7 | F7#11 | Dm7 G7 | C6"),
  B=("r:.5 E5:1 C#5:.5 A4:2 | G#4:3 r:1 | r:.5 D#5:1 B4:.5 G#4:2 | F#4:3 r:1 | r:.5 F5:1 D5:.5 Bb4:2 | A4:2 D5:2 | G5:2.5 E5:.5 C5:1 | A4:1 D5:1 B4:1 r:1",
     "F#m7 | B7 | Emaj7 | Emaj7 | Gm7 | C7 | Fmaj7 | Dm7 G7"),
  c=("G4:1 B4:.5 D5:2 r:.5 | r:.5 C5:1 A4:.5 F#4:2 | F4:1 A4:.5 C5:2 r:.5 | r:.5 B4:1 G4:.5 F4:2 | E4:1 G4:.5 B4:2 r:.5 | r:.5 A4:1 B4:.5 Eb5:2 | D5:1 A4:.5 F4:.5 B4:2 | C5:3 r:1",
     "Em7 | Ebdim7 | Dm7 | Db7#11 | Cmaj7 | F7#11 | Dm7 G7 | C6")),

 # bossa, minor; two bars of falling inner line (Eb D), then Gb major and, by surprise, E
 dict(name='Flurries After Supper', bpm=88, beats=4, form='AaBC', lead=['guitar', 'vibes'], solo=['piano', 'guitar'], feel='bossa', intro='quote', end='vamp',
  key='Eb minor', structure='AABC', by=ME,
  motif='Two quick flakes after the beat and a long one (Gb F | Bb), then the same two flakes with the long one blown up to D. The bridge is all long notes, in Gb and then, by surprise, in E; the end lets the flakes settle downwards.',
  nearest='My Funny Valentine and Chim Chim Cher-ee stand on the same minor line cliche (common property). In F minor with a IV7 in bar 4 the first version had almost the chords of This Masquerade, so it moved to Eb minor and leaves the cliche after two bars; the tune, a half step down and a leap of a fourth, then of a sixth, was never like it.',
  A=("r:.5 Gb4:.5 F4:.5 Bb4:2.5 | r:.5 Gb4:.5 F4:.5 D5:2.5 | Db5:1 r:.5 Bb4:.5 Gb4:2 | C5:3 r:1 | r:.5 Eb4:.5 Gb4:.5 Bb4:2.5 | r:.5 Ab4:.5 Gb4:.5 B4:2.5 | B4:1 Ab4:.5 F4:1 D4:1.5 | F4:3 r:1",
     "Ebm7 | Ebmmaj7 | Gb6 | Cm7b5 | Bmaj7 | Fm7b5 | Bb7b9 | Bb7b9"),
  a=("r:.5 Gb4:.5 F4:.5 Bb4:2.5 | r:.5 Gb4:.5 F4:.5 D5:2.5 | Db5:1 r:.5 Bb4:.5 Gb4:2 | C5:3 r:1 | r:.5 Eb4:.5 Gb4:.5 Bb4:2.5 | r:.5 Ab4:.5 Gb4:.5 B4:2.5 | B4:1 Ab4:.5 F4:1 Ab4:1.5 | Gb4:3 r:1",
     "Ebm7 | Ebmmaj7 | Gb6 | Cm7b5 | Bmaj7 | Fm7b5 | Bb7b9 | Ebm6"),
  B=("Eb5:3 B4:1 | Bb4:1.5 Ab4:2.5 | Db5:3 Bb4:1 | Ab4:1.5 Db5:2.5 | E5:3 Db5:1 | A4:1.5 Ab4:2.5 | Eb5:2 B4:1 Ab4:1 | Ab4:2 F4:2",
     "Abm7 | Db7 | Gbmaj7 | Gbmaj7 | F#m7 | B7 | Emaj7 | Fm7b5 Bb7b9"),
  C=("r:.5 Gb4:.5 F4:.5 Bb4:2.5 | r:.5 Gb4:.5 F4:.5 D5:2.5 | r:.5 Gb4:.5 Bb4:.5 Eb5:2.5 | D5:1.5 C5:2.5 | r:.5 B4:.5 Bb4:.5 Ab4:2.5 | r:.5 Ab4:.5 Gb4:.5 F4:2.5 | Bb4:1.5 Ab4:.5 Gb4:2 | Eb4:3 r:1",
     "Ebm7 | Ebmmaj7 | Bmaj7 | Ab7#11 | Fm7b5 | Bb7b9 | E7#11 | Ebm6")),

 # bossa, major; a passing diminished, then G major in the second strain
 dict(name='Slow Snow, Warm Room', bpm=84, beats=4, form='ABAC', lead=['vibes', 'piano'], solo=['guitar'], feel='bossa', intro='turn', end='tag',
  key='E', structure='ABAC', by=ME,
  motif='A rocking note that dips and tips over (D# C# D# B), answered after half a beat by three notes sinking. The third time it tips upwards instead and climbs to the top of the tune.',
  nearest='Corcovado and Meditation rock between two neighbouring notes for whole bars; this one rocks once, drops a third and answers. The usual major bossa chords (I, II7, ii, V) were avoided on purpose.',
  A=("D#5:1.5 C#5:.5 D#5:.5 B4:1.5 | r:.5 C#5:1 A#4:.5 G4:2 | C#5:1.5 B4:.5 C#5:.5 A4:1.5 | r:.5 B4:1 A4:.5 F#4:1 r:1 | B4:1.5 A#4:.5 B4:.5 F#5:1.5 | r:.5 F5:1 D5:.5 B4:2 | A4:1 C#5:1 E5:1 G#5:1 | G5:1.5 Eb5:1.5 r:1",
     "Emaj7 | Gdim7 | F#m7 | B7sus | G#m7 | C#7b9 | F#m7 | F7#11"),
  B=("r:.5 G#4:.5 C#5:1.5 E5:1.5 | E5:2 D5:.5 C5:.5 r:1 | r:.5 F#4:.5 B4:1.5 D5:1.5 | D5:2 C5:.5 B4:.5 r:1 | r:.5 E4:.5 A4:1.5 C5:1.5 | C5:2.5 B4:.5 A4:1 | G#4:1 B4:1 A4:1 C#5:1 | C#5:1.5 B4:1.5 r:1",
     "Amaj7 | Am7 D7 | Gmaj7 | Cmaj7 | F#m7b5 | B7b9 | F#m7 | B7sus"),
  C=("r:.5 G#4:.5 C#5:1.5 E5:1.5 | E5:2 D5:.5 C5:.5 r:1 | r:.5 B4:.5 D#5:1.5 F#5:1.5 | F5:2 D5:.5 B4:.5 r:1 | A4:1.5 G#4:.5 A4:.5 C#5:1.5 | r:.5 C#5:1 A4:.5 G#4:2 | B4:1.5 A4:.5 B4:.5 F#4:1.5 | G#4:4",
     "Amaj7 | Am7 D7 | G#m7 | C#7b9 | F#m7 | B7 | Am6 | E6")),

 # light jazz waltz; a twirl answered upside down, a minor iv, a bridge in Db
 dict(name='Powder in the Porch Light', bpm=100, beats=3, form='AaBc', lead=['vibes', 'guitar'], solo=['piano', 'vibes'], swing=.61, intro='turn', end='vamp',
  key='F', structure='AABA', by=ME,
  motif='A twirl of four quick notes that lands low (D C A C F | G), and the same twirl turned over that lands high (C D E C G | F#); then it drifts down by way of a minor iv. The bridge sighs on slow sixths, in Db and then half a step lower; the last lift goes to the high A.',
  nearest='The first version rocked Fmaj7 and Ebmaj7 in a slow three, which is the opening of Christmas Time Is Here in its own key; tune and chords were both replaced. The twirl 6 5 3 5 1 is pentatonic stock; What the World Needs Now and Moonlight in Vermont also start 6 5 3 but go on 2, in other rhythms.',
  A=("D5:.5 C5:.5 A4:.5 C5:.5 F4:1 | G4:2 r:1 | C5:.5 D5:.5 E5:.5 C5:.5 G5:1 | F#5:2 r:1 | F5:1 D5:1 Bb4:1 | Db5:2 C5:1 | A4:2 C5:1 | G4:2 r:1",
     "F6 | Gm7 | Am7 | D7b9 | Gm7 | Bbm6 | Am7 | Gm7 C7"),
  a=("D5:.5 C5:.5 A4:.5 C5:.5 F4:1 | G4:2 r:1 | C5:.5 D5:.5 E5:.5 C5:.5 G5:1 | F#5:2 r:1 | F5:1 D5:1 Bb4:1 | Db5:2 C5:1 | A4:1 Bb4:1 E4:1 | F4:2 r:1",
     "F6 | Gm7 | Am7 | D7b9 | Gm7 | Bbm6 | Gm7 C7 | F6"),
  B=("Bb4:1 Gb5:2 | F5:1 Eb5:1 C5:1 | Ab4:2 C5:1 | F5:2 r:1 | A4:1 F5:2 | E5:1 D5:1 B4:1 | A4:1 Bb4:1 D5:1 | E5:2 r:1",
     "Ebm7 | Ab7 | Dbmaj7 | Dbmaj7 | Dm7 | G7 | Gm7 | C7"),
  c=("D5:.5 C5:.5 A4:.5 C5:.5 F4:1 | G4:2 r:1 | C5:.5 D5:.5 E5:.5 C5:.5 G5:1 | F#5:2 r:1 | D5:1 F5:1 A5:1 | G5:2 Db5:1 | Bb4:1 D5:1 E5:1 | F5:3",
     "F6 | Gm7 | Am7 | D7b9 | Gm7 | Bbm6 | Gm7 C7 | F6")),

 # sleigh trot in 2; the bridge steps out into C major and comes back by way of ii
 dict(name='Trotting Home by Lantern', bpm=88, beats=2, form='AaBc', lead=['guitar', 'piano'], solo=['piano', 'vibes'], swing=.57, intro='bass', end='tag',
  key='A', structure='AABA', by=ME,
  motif='A hop down and a step back (E B C#), like hooves, said twice over changing chords, the second time rolling on into a run that slides to a stop. The bridge leans on long-short sighs.',
  nearest='The Westminster chime (E C D G) has a similar hop down and step back, but falls a fourth where this rises a third. Sleigh Ride and Jingle Bells open on repeated notes; there are none here.',
  A=("E5:.5 B4:.5 C#5:1 | E5:.5 B4:.5 C#5:.5 E5:.5 | F#5:.5 E5:.5 C#5:.5 B4:.5 | G#4:1 r:1 | G#4:.5 B4:.5 E5:1 | Eb5:.5 A4:.5 F#4:1 | D5:.5 C#5:.5 B4:.5 F#4:.5 | G#4:1 r:1",
     "A6 | A7 | Dmaj7 | E7 | C#m7 | Cdim7 | Bm7 | E7"),
  a=("E5:.5 B4:.5 C#5:1 | E5:.5 B4:.5 C#5:.5 E5:.5 | F#5:.5 E5:.5 C#5:.5 B4:.5 | G#4:1 r:1 | G#4:.5 B4:.5 E5:1 | Eb5:.5 A4:.5 F#4:1 | D5:.5 B4:.5 G#4:.5 B4:.5 | A4:1 r:1",
     "A6 | A7 | Dmaj7 | E7 | C#m7 | Cdim7 | Bm7 E7 | A6"),
  B=("F5:1.5 E5:.5 | D5:1 B4:1 | E5:1.5 D5:.5 | B4:1 r:1 | G5:1.5 F#5:.5 | E5:1 A#4:1 | D5:1.5 C#5:.5 | B4:1 G#4:1",
     "Dm7 | G7 | Cmaj7 | Cmaj7 | C#m7b5 | F#7b9 | Bm7 | E7"),
  c=("E5:.5 B4:.5 C#5:1 | E5:.5 B4:.5 C#5:.5 E5:.5 | F#5:.5 E5:.5 C#5:.5 B4:.5 | G#4:1 r:1 | G#4:.5 B4:.5 E5:1 | G5:.5 E5:.5 A#4:1 | D5:.5 B4:.5 G#4:.5 E4:.5 | A4:2",
     "A6 | A7 | Dmaj7 | E7 | C#m7 | F#7b9 | Bm7 E7 | A6")),

 # warm, gospel-tinged; sixteen bars, IV and the diminished above it
 dict(name='Warm Hands, Full Table', bpm=66, beats=4, form='AB', lead=['piano', 'guitar'], solo=['guitar', 'vibes'], swing=.62, intro='quote', end='tag',
  key='Gb', structure='AB (16 bars)', by=ME,
  motif='A blue third leaning into the sweet one and up to the fifth (A Bb Db), and an answer after a beat of silence that climbs on to a blue seventh (Db Eb E). The answer reaches higher each time.',
  nearest='The blue lean is gospel stock. The first version began 6 5 3 | 2 3, which is how What the World Needs Now goes and close to Moonlight in Vermont, and was rewritten; Stormy Weather also leans #2-3, but leaps on to the octave.',
  A=("A4:.5 Bb4:1.5 Db5:2 | r:1 Db5:.5 Eb5:.5 E5:2 | Eb5:.5 Db5:1.5 B4:2 | r:1 A4:.5 C5:.5 Gb5:2 | A4:.5 Bb4:1.5 Db5:2 | r:1 Db5:.5 E5:.5 G5:2 | Gb5:1.5 Eb5:.5 B4:1 Ab4:1 | Ab4:3 r:1",
     "Gb6 | Gb7 | B6 | Cdim7 | Gb6 | Eb7b9 | Abm7 | Db7sus"),
  B=("r:.5 Eb5:.5 Gb5:1 Eb5:1 Db5:1 | Eb5:1 C5:2 r:1 | r:.5 Db5:.5 Eb5:1 Db5:1 Bb4:1 | Db5:1 Bb4:2 r:1 | Eb5:1 Db5:1 C5:1 Eb5:1 | Gb5:2 E5:1 Db5:1 | B4:1 Ab4:1 Bb4:1 Ab4:1 | Gb4:3 r:1",
     "B6 | Cdim7 | Gb6 | Ebm7 | B6 Cdim7 | Gb6 Eb7b9 | Abm7 Db7 | Gb6")),

 # playful; pecked notes against a smooth second strain over climbing diminished chords
 dict(name='Magpie on the Fence Rail', bpm=102, beats=4, form='ABAC', lead=['vibes', 'piano'], solo=['guitar', 'piano'], swing=.62, intro='turn', end='hold',
  key='G minor', structure='ABAC', by=ME,
  motif='Hop, hop, and a quick chatter at the top (G . D . F D) with holes between, answered by a cocked head (Bb . Db Bb A). The second strain smooths it into long swoops, each a step higher; one last hop before home.',
  nearest='A first version answered with Bb . A Bb G, the cell of Carol of the Bells, and slithered 1 5 b5 4 like the end of the Grinch song\'s first line as I remember it; both rewritten. What is left is an arpeggio with holes in it, common stock, and an answer of its own.',
  A=("G4:.5 r:.5 D5:.5 r:.5 F5:.5 D5:.5 r:1 | r:1 Bb4:.5 r:.5 Db5:.5 Bb4:.5 A4:1 | A4:.5 r:.5 Eb5:.5 r:.5 G5:.5 Eb5:.5 r:1 | r:1 C5:.5 r:.5 Eb5:.5 C5:.5 A4:1 | Bb4:.5 r:.5 F5:.5 r:.5 A5:.5 F5:.5 r:1 | r:1 D5:.5 r:.5 E5:.5 C5:.5 Bb4:1 | G5:1 Eb5:.5 Db5:1 A4:1.5 | C5:.5 A4:.5 F#4:1 r:2",
     "Gm7 | Eb7#11 | Am7b5 | D7b9 | Gm7 | C7 | Eb7#11 | D7b9"),
  B=("r:1 D5:1.5 C5:.5 Bb4:1 | Db5:2 G4:2 | r:1 F5:1.5 D5:.5 C5:1 | B4:2 Ab4:2 | r:1 G5:1.5 Eb5:.5 D5:1 | E5:2 Bb4:2 | A4:1 C5:1 F5:1 E5:1 | Eb5:1 C5:.5 A4:.5 F#4:1 r:1",
     "Ebmaj7 | Edim7 | Bbmaj7 | G7b9 | Cm7 | C#dim7 | Dm7 | D7b9"),
  C=("r:1 D5:1.5 C5:.5 Bb4:1 | Db5:2 G4:2 | r:1 F5:1.5 D5:.5 C5:1 | B4:2 Ab4:2 | r:1 G5:1.5 Eb5:.5 D5:1 | Eb5:1 C5:1 A4:.5 F#4:.5 A4:1 | Bb4:.5 r:.5 D5:.5 r:.5 F5:.5 D5:.5 r:1 | G4:2 r:2",
     "Ebmaj7 | Edim7 | Bbmaj7 | G7b9 | Cm7 | Am7b5 D7b9 | Ab7#11 | Gm6")),

 # smoky, over a walking bass; twelve-bar minor blues with substitutes
 dict(name='Banked Embers', bpm=86, beats=4, form='A', lead=['guitar', 'vibes'], solo=['piano', 'guitar'], swing=.66, intro='bass', end='vamp',
  key='Bb minor', structure='12-bar minor blues', by=ME,
  motif='After a long wait, a low note steps up and leans (F G | Bb), then glows for a moment over the bar line, dips and settles (C Ab | Bb). Each time the lean goes higher, until it burns down by semitones.',
  nearest='Harlem Nocturne also enters late with a short climb in minor, but arpeggiates to a major seventh. The first version ran 5 6 1 2 1, five notes of Someone to Watch Over Me; the dip now breaks that run.',
  A=("r:1.5 F4:.5 G4:.5 Bb4:1.5 | C5:1 Ab4:.5 Bb4:2.5 | r:1.5 F4:.5 G4:.5 Db5:1.5 | D5:1 Ab4:.5 B4:2.5 | r:1.5 Bb4:.5 Db5:.5 Eb5:1.5 | F5:1 C5:.5 Eb5:2.5 | r:1.5 F4:.5 Ab4:.5 Db5:1.5 | B4:1 Ab4:1 E4:2 | r:.5 Eb5:.5 Gb5:1 Eb5:.5 C5:1.5 | r:.5 C5:.5 Eb5:.5 A4:.5 Gb4:2 | F4:1 Ab4:1 A4:2 | Bb4:3 r:1",
     "Bbm6 | Gb7#11 | Bbm6 | Bb7b9 | Ebm7 | Ab7 | Bbm7 | Dbm7 Gb7 | Cm7b5 | F7b9 | Bbm7 B7#11 | Bbm6")),

 # nocturne, to rest; twenty-four bars that do not repeat until the first thought comes back
 dict(name='The Valley Asleep', bpm=54, beats=4, form='ABC', lead=['piano', 'piano'], solo=['vibes'], swing=.56, intro='pedal', end='hold',
  key='B', structure='through-composed (24 bars)', by=ME,
  motif='Breathing: a short note and a long one above it (F# A# | G# B | A# D#), each breath a little deeper, then let out. The middle turns to G major and falls instead; the last breath is the deepest and ends on the first note.',
  nearest='No tune I know opens 5-7-6-1-7-3. Slow maj7 harmony with single notes recalls the mood of Satie, not a line of his.',
  A=("F#4:1 A#4:3 | G#4:1 B4:2 r:1 | A#4:1 D#5:3 | C#5:3 r:1 | A#4:1 F#5:3 | E5:1 D#5:1 C5:2 | B4:1 G#4:2 r:1 | C#5:1 B4:2 r:1",
     "Bmaj7 | Emaj7 | D#m7 | A7#11 | G#m7 | G#7b9 | C#m7 | F#7sus"),
  B=("r:1 D5:1 F#5:2 | E5:1 D5:1 B4:2 | r:1 B4:1 E5:2 | G4:1 B4:2 r:1 | r:1 C#5:1 E5:2 | D#5:1 B4:1 F#4:2 | G#4:1 D#5:3 | C#5:3 r:1",
     "Gmaj7 | Em7 | Cmaj7 | C#m7b5 | F#7b9 | G#m7 | C#7 | F#7sus"),
  C=("F#4:1 A#4:3 | G#4:1 B4:2 r:1 | A#4:1 D#5:3 | B4:1 G5:3 | F#5:2 C5:2 | E5:1 D#5:1 B4:2 | C#5:2 G4:2 | F#4:4",
     "Bmaj7 | Emaj7 | D#m7 | Em6 | D#m7 G#7b9 | C#m7 | Em6 | B6")),

 # modal swing: a Dorian vamp, a middle in A Dorian and G
 dict(name='Moonrise Over the Aspens', bpm=90, beats=4, form='ABc', lead=['guitar', 'piano'], solo=['vibes', 'piano'], swing=.60, intro='pedal', end='vamp',
  key='F# minor', structure='ABA (24 bars)', by=ME,
  motif='Short, longer, longest, rising (A B | C#), each start a rung higher (B C# | E, then C# E | F#): the moon through branches. Late, small answers below. At the end the same rhythm comes back down.',
  nearest='So What and Impressions share the Dorian idea and nothing else (theirs shift up a half step; this goes up a minor third and has a tune of three rising rungs).',
  A=("A4:.5 B4:1 C#5:2.5 | r:1.5 A4:.5 B4:1 F#4:1 | B4:.5 C#5:1 E5:2.5 | r:1.5 C#5:.5 D#5:1 B4:1 | C#5:.5 E5:1 F#5:2.5 | r:1.5 E5:.5 D#5:1 C#5:1 | C#5:.5 A4:1 F#4:2.5 | G#4:3 r:1",
     "F#m7 | B7 | F#m7 | B7 | F#m7 | B7 | Dmaj7 | C#7sus"),
  B=("E5:3 C5:1 | B4:3 r:1 | G5:3 E5:1 | F#5:2 E5:2 | D5:1 B4:1 F#4:2 | F#5:1 E5:1 D5:2 | B4:1 D5:1 F#5:2 | F5:1 D5:1 B4:1 G#4:1",
     "Am7 | D7 | Am7 | D7 | Gmaj7 | C7#11 | G#m7b5 | C#7b9"),
  c=("A4:.5 B4:1 C#5:2.5 | r:1.5 A4:.5 B4:1 F#4:1 | B4:.5 C#5:1 E5:2.5 | r:1.5 C#5:.5 D#5:1 B4:1 | C#5:.5 E5:1 F#5:2.5 | r:1.5 F5:.5 D5:1 B4:1 | C#5:.5 B4:1 A4:2.5 | F#4:3 r:1",
     "F#m7 | B7 | F#m7 | B7 | Dmaj7 | C#7b9 | G7#11 | F#m6")),

 # easy, late two-beat swing; ii-V pairs with tritone substitutes, a second strain in A major
 dict(name='Long Way Round in the Snow', bpm=78, beats=4, form='ABAC', lead=['piano', 'vibes'], solo=['guitar', 'piano'], swing=.63, intro='quote', end='tag',
  key='Db', structure='ABAC', by=ME,
  motif='A switchback: a step out, a look back and a drop to a long note (C . Eb C Ab), the next bend lower (Bb . C Bb A), and then a straight climb out of the dip.',
  nearest='Body and Soul is also in Db with descending chromatic chords; its tune circles the second degree in offbeat quavers, this one is a one-bar switchback from the seventh down to the fifth.',
  A=("C5:1 Eb5:.5 C5:.5 Ab4:2 | Bb4:1 C5:.5 Bb4:.5 A4:2 | Ab4:1 C5:.5 Ab4:.5 F4:1 r:1 | Gb4:1 B4:1 Db5:1 F5:1 | F5:1 Gb5:.5 F5:.5 Db5:2 | Eb5:1 Db5:.5 A4:.5 Ab4:1 r:1 | C5:1 Eb5:1 D5:1 Bb4:1 | Db5:2 C5:1 r:1",
     "Dbmaj7 | Cm7b5 F7b9 | Bbm7 | Abm7 G7#11 | Gbmaj7 | Gbm6 | Fm7 E7#11 | Ebm7 D7#11"),
  B=("r:1 D5:1 F#5:1.5 E5:.5 | C#5:3 r:1 | r:1 C#5:1 E5:1.5 C#5:.5 | B4:3 r:1 | r:1 C5:1 Eb5:1.5 C5:.5 | D5:1 F5:1 Ab4:2 | Bb4:1 Db5:1 F5:1 Gb5:1 | Eb5:2 Bb4:1 r:1",
     "Bm7 | E7 | Amaj7 | F#m7 | Fm7 | Bb7b9 | Ebm7 | Ab7sus"),
  C=("F5:1 Gb5:.5 F5:.5 Db5:2 | Eb5:1 Gb5:.5 Eb5:.5 A4:2 | C5:1 Eb5:.5 C5:.5 Ab4:2 | B4:1 Ab4:1 F4:1 r:1 | G4:1 Bb4:1 Db5:1 F5:1 | Gb5:2 C5:2 | Db5:1 Eb5:.5 Db5:.5 A4:2 | Ab4:4",
     "Gbmaj7 | Gbm6 | Fm7 | Bb7b9 | Eb7 | Ebm7 Ab7 | Gbm6 | Db6")),
]

# ---------------------------------------------------------------- self-check
BARS = {'AABA': 32, 'ABAC': 32, 'AABC': 32, 'AB (16 bars)': 16, '12-bar minor blues': 12, 'through-composed (24 bars)': 24, 'ABA (24 bars)': 24}

def check(show=True):
    """as tunes_originals.check, for freer forms, and against every tune in the library, old and new"""
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import compose as C, tunes_originals as O
    lib = C.library(); C.Q.update(EXTRA_Q); runs, steps, FITS = O.runs, O.steps, O.FITS; bad, info, rows = [], [], []; say = lambda T, m: bad.append(f"{T['name']}: {m}")
    for T in TUNES:
        bt = T['beats']
        try: mel, chs, _ = C.chorus(T); band = C.Band(T)
        except AssertionError as e: say(T, f'does not parse: {e}'); continue
        n = len(chs); at = lambda b, x: [c for y, c in chs[b] if y <= x + 1e-6][-1]
        if n != BARS[T['structure']]: say(T, f'{n} bars')
        if not 54 <= T['bpm'] <= 104: say(T, 'tempo outside 54-104')
        if len(chs[-1]) > 1 or chs[-1][0][1][1] not in ('6', 'm6') or C.tonic(mel, chs, bt) != chs[-1][0][1]: say(T, 'last bar must be one tonic chord')
        top, low = max(p for *_, p in mel), min(p for *_, p in mel); col = res = strong = 0
        for w in C.KEYS:                                  # guests (clarinet, horn, celesta) are only used where the tune fits them
            lo, hi, _ = C.RANGE[w]; o = band.fit(w, mel)
            if low + o < lo - 2 or top + o > hi + 2: say(T, f'{w} would play {low + o}-{top + o}, well outside {lo}-{hi}')
        for i, (a, d, p) in enumerate(mel):
            b, x = int(a // bt), a % bt; r, q = at(b, x); k = (p - r) % 12; nxt = mel[i + 1] if i + 1 < len(mel) else None; joined = nxt and nxt[0] - a - d < .01; where = f'bar {b + 1} beat {x + 1:g}'
            if x == 0 or (bt == 4 and x == 2) or d >= 1.5 or any(abs(y - x) < 1e-6 for y, _ in chs[b]):
                strong += 1; col += k not in C.Q[q][1]
                if k not in FITS[q]:
                    if joined and 0 < abs(nxt[2] - p) <= 2 and d <= 2: res += 1
                    else: say(T, f'{where}: note {p} does not fit {q} on {r} and does not resolve by step')
            if q == 'maj7' and k in (0, 5) and d >= 1: say(T, f'{where}: {"root" if k == 0 else "fourth"} held against a maj7')
            for y, (r2, q2) in chs[b]:
                if x < y < x + d - 1e-6 and (p - r2) % 12 not in FITS[q2]: say(T, f'{where}: held note {p} clashes with {q2} on {r2}')
            if nxt and abs(nxt[2] - p) > 12: say(T, f'{where}: leap wider than an octave')
            if joined and abs(nxt[2] - p) in (10, 11): say(T, f'{where}: awkward seventh leap')
        iv, ln = steps(mel); rhythm = lambda b: [(round(a % bt, 2), d) for a, d, p in mel if a // bt == b]; back = sum(rhythm(b) == rhythm(0) for b in range(n)); rows.append((T, iv, ln))
        if back < 3: say(T, f'opening rhythm returns only {back} times')
        info.append(f"{T['name']:28s} {T['key']:8s} {bt}/4 {T['bpm']:3d}  {T['structure']:26s} notes {len(mel):3d}  range {low}-{top}, top in bar {[int(a // bt) + 1 for a, d, p in mel if p == top][0]}  strong {strong:2d} (colour {col:2d}, resolving {res})  steps {sum(abs(v) <= 2 for v in iv) / len(iv):.0%}  silence {1 - sum(d for _, d, _ in mel) / (n * bt):.0%}  opening rhythm x{back}  chorus {n * bt * 60 / T['bpm']:.0f} s, as arranged {band.end:.0f} s; opens {iv[:7]}")
        opens = [steps(C.parse(T[s], bt)[0])[0] for s in T['form']]
        for i in range(len(iv) - 2):                      # the cell of Carol of the Bells, anywhere: too famous at this time of year to brush against
            if iv[i:i + 3] in ([-1, 1, -3], [-1, 1, -4], [-2, 2, -3]) and ln[i] == 2 * ln[i + 1] == 2 * ln[i + 2]: say(T, f'note {i + 1}: cell of Carol of the Bells')
            if iv[i:i + 2] == [0, 0]: say(T, f'note {i + 1}: three repeated notes')
        for name, k in O.KNOWN.items():
            if any(o[:len(k)] == k for o in opens) or (len(k) >= 5 and tuple(k) in runs(iv, len(k))): say(T, f'same interval outline as {name}')
    near = []; own = {T['name'] for T in TUNES}; others = [(T, *steps(C.chorus(T)[0])) for T in lib if T['name'] not in own]; pair = lambda iv, ln: list(zip(iv, ln))
    if len(own) < len(TUNES) or sum(T['name'] in own for T in lib) != len(TUNES) or any(T is not U for T in TUNES for U in lib if T['name'] == U['name'] and U['by'] != ME): bad.append('two tunes share a name')
    for i, (T, iv, ln) in enumerate(rows):
        for U, iv2, ln2 in rows[i + 1:] + others:
            a, b = runs(pair(iv, ln), 4), runs(pair(iv2, ln2), 4); near.append((len(a & b) / min(len(a), len(b)), T['name'], U['name']))
            if runs(pair(iv, ln), 6) & runs(pair(iv2, ln2), 6): say(T, f"shares a run of seven notes, same rhythm, with {U['name']}")
            if runs(iv, 7) & runs(iv2, 7): say(T, f"shares a run of eight notes with {U['name']}")
            if iv[:4] == iv2[:4]: say(T, f"opens like {U['name']}")
            if ln[:6] == ln2[:6]: say(T, f"opens in the rhythm of {U['name']}")
    if len({T['key'] for T in TUNES}) < len(TUNES): bad.append('two pieces share a key')
    if show:
        print(*info, sep='\n'); print(f'\nCompared with {len(others)} other tunes. Closest pairs (share of 5-note cells with the same intervals and rhythm):'); [print(f'  {s:.0%}  {a} / {b}') for s, a, b in sorted(near, reverse=True)[:6]]
        print('\n' + ('\n'.join('FAIL ' + b for b in bad) if bad else f'OK: {len(TUNES)} pieces, no failures'))
    return bad

if __name__ == '__main__': raise SystemExit(1 if check() else 0)
