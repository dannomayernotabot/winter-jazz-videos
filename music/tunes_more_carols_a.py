"""Eleven more public-domain carols and a lullaby, in the dict format of compose.py; library() loads TUNES and EXTRA_Q by itself.

Each tune is written in the key hymnals usually print it in, so it can be proofread, and moved to its playing key by _tune().
The jazz harmony is original to this project; every melody was in print before 1929 (US public domain), see each 'by'.

How the metres are written: in a 4/4 tune with swing=.667 a beat is a dotted quarter of the 6/8 or 12/8 original, and two
notes of .5 sound as quarter plus eighth (.25 .25 .5 as three even eighths). 'I Saw Three Ships' gives each half bar of its
6/8 a waltz bar. A tie over a bar line is written as the full length followed by a negative rest: 'G4:2 r:-1 | r:1 ...'."""
from tunes_carols import _shift, _SHARP, _FLAT

EXTRA_Q = {      # same entries as in tunes_originals.py: keep them equal
    '7sus': ([5, 7, 10, 14], [0, 5, 7, 10], [0, 2, 4, 5, 7, 9, 10]),
    '7#11': ([4, 6, 10, 14], [0, 4, 7, 10], [0, 2, 4, 6, 7, 9, 10]),
}


def _tune(name, by, key, semis, bpm, beats, form, lead, solo, secs, **opt):
    names = _SHARP if key in ('G', 'D', 'A', 'E', 'B', 'Em', 'Bm', 'F#m') else _FLAT
    return dict(name=name, by=by, key=key, bpm=bpm, beats=beats, form=form, lead=lead, solo=solo, **opt,
                **{k: _shift(s, semis, names) for k, s in secs.items()})


_SHIP = ("r:2 D4:1 | G4:2 G4:1 | A4:2 B4:1 | D5:2 B4:1 | A4:2 C5:1 | B4:2 G4:1 | G4:2 B4:1 | A4:2 F#4:1 | D4:2 D4:1 | "
         "G4:2 G4:1 | A4:2 B4:1 | D5:2 B4:1 | A4:2 C5:1 | B4:2 G4:1 | G4:1 A4:1 B4:1 | A4:3 | G4:2 r:1")
_ROSE = "r:2 C5:2 | C5:1 C5:1 D5:1 C5:1 | C5:2 A4:2 | Bb4:2 A4:1 G4:2 r:-1 | r:1 F4:2 E4:1 | F4:2 r:2"
_HOLLY = ("r:2 F4:1 | F4:.5 F4:.5 F4:1 D5:1 | C5:1 A4:1 F4:1 | F4:.5 F4:.5 F4:1 D5:1 | C5:2 C5:.5 Bb4:.5 | "
          "A4:.5 G4:.5 F4:1 A4:.5 A4:.5 | D4:.5 D4:.5 C4:1 F4:.5 G4:.5 | A4:.5 Bb4:.5 A4:1 G4:1 | F4:2 r:1")
_BELL = "C5:1 B4:.5 C5:.5 A4:1"
_CHIME = "E5:1 D5:.5 E5:.5 C5:1"

TUNES = [
    # hymnal key D, 2/4; note values doubled, so one hymnal bar is one bar here, plus a bar of turnaround
    _tune('Joy to the World', 'Lowell Mason (tune "Antioch"), 1836, partly after Handel', 'Eb', 1, 100, 4, 'A',
          ['guitar', 'piano'], ['piano', 'vibes'], dict(
              A=("D5:2 C#5:1.5 B4:.5 | A4:3 G4:1 | F#4:2 E4:2 | D4:3 A4:1 | B4:3 B4:1 | C#5:3 C#5:1 | D5:3 D5:1 | "
                 "D5:1 C#5:1 B4:1 A4:1 | A4:1.5 G4:.5 F#4:1 D5:1 | D5:1 C#5:1 B4:1 A4:1 | A4:1.5 G4:.5 F#4:1 F#4:1 | "
                 "F#4:1 F#4:1 F#4:1 F#4:.5 G4:.5 | A4:3 G4:.5 F#4:.5 | E4:1 E4:1 E4:1 E4:.5 F#4:.5 | G4:3 F#4:.5 E4:.5 | "
                 "D4:1 D5:2 B4:1 | A4:1.5 G4:.5 F#4:1 G4:1 | F#4:2 E4:2 | D4:4 | r:4",
                 "D6 Bm7 | Gmaj7 A7 | Bm7 E7 | Em7 A7sus | Gmaj7 | A7 F#7 | Bm7 D7 | "
                 "Bm7 Em7 | F#m7 Bm7 | Gmaj7 A7sus | D6 Bm7 | "
                 "Bm7 G#m7b5 | Gmaj7 F#m7 | Em7 A7sus | Cmaj7 A7 | "
                 "D6 D7 | Gmaj7 Gm6 | Em7 A7 | D6 | Em7 A7")), hand=11, intro='turn', end='tag'),

    # hymnal key G
    _tune('Hark! The Herald Angels Sing', 'Felix Mendelssohn, Festgesang, 1840; as a carol by W. H. Cummings, 1855', 'F', -2, 92, 4, 'A',
          ['vibes', 'guitar'], ['guitar', 'piano'], dict(
              A=("D4:1 G4:1 G4:1.5 F#4:.5 | G4:1 B4:1 B4:1 A4:1 | D5:1 D5:1 D5:1.5 C5:.5 | B4:1 A4:1 B4:2 | "
                 "D4:1 G4:1 G4:1.5 F#4:.5 | G4:1 B4:1 B4:1 A4:1 | D5:1 A4:1 A4:1.5 F#4:.5 | F#4:1 E4:1 D4:2 | "
                 "D5:1 D5:1 D5:1 G4:1 | C5:1 B4:1 B4:1 A4:1 | D5:1 D5:1 D5:1 G4:1 | C5:1 B4:1 B4:1 A4:1 | "
                 "E5:1 E5:1 E5:1 D5:1 | C5:1 B4:1 C5:2 | A4:1 B4:.5 C5:.5 D5:1.5 G4:.5 | G4:1 A4:1 B4:2 | "
                 "E5:1.5 E5:.5 E5:1 D5:1 | C5:1 B4:1 C5:2 | A4:1 B4:.5 C5:.5 D5:1.5 G4:.5 | G4:1 A4:1 G4:2",
                 "G6 Em7 | Cmaj7 D7 | Bm7 E7 | Am7 D7 | Em7 Cmaj7 | Em7 A7 | D6 Bm7 | A7 D6 | "
                 "Bm7 Em7 | Am7 D7 | Gmaj7 Dm7 G7 | Fmaj7 Em7 | Cmaj7 D7 | Am7 F#m7b5 | Am7 D7 | G6 Em7 | "
                 "Cmaj7 Bm7 | Am7 Cm6 | Bm7 Em7 | D7sus G6")), hand=8, feel='bossa', intro='bass', end='vamp'),

    # key C; one bar is one bar of the 12/8 original
    _tune('O Holy Night', 'Adolphe Adam, Cantique de Noel, 1847', 'Db', 1, 58, 4, 'ABC', ['vibes', 'piano'], ['piano'], dict(
              A=("E4:1 E4:.5 E4:.5 G4:1.5 G4:.5 | A4:.5 A4:.5 F4:.5 A4:.5 C5:2 | G4:.5 G4:.5 E4:.5 D4:.5 C4:1 E4:.5 F4:.5 | G4:1 F4:.5 D4:.5 C4:2 | "
                 "E4:1 E4:.5 E4:.5 G4:1.5 G4:.5 | A4:.5 A4:.5 F4:.5 A4:.5 C5:2 | G4:.5 G4:.5 F#4:.5 E4:.5 B4:1 G4:.5 A4:.5 | B4:1 C5:.5 B4:.5 E4:1.5 G4:.5",
                 "C6 Am7 | Fmaj7 Fm6 | Em7 Am7 | G7sus C6 | Cmaj7 Am7 | Fmaj7 F#m7b5 | Cmaj7 Em7 | B7sus Em7"),
              B=("G4:1.5 A4:.5 D4:1.5 G4:.5 | A4:.5 G4:.5 C5:.5 E4:.5 A4:1 G4:.5 G4:.5 | G4:1.5 A4:.5 D4:1.5 G4:.5 | A4:.5 G4:.5 C5:.5 E4:.5 G4:2 | "
                 "C5:3 B4:.5 A4:.5 | B4:3.5 B4:.5 | D5:2.5 A4:.5 A4:.5 A4:.5 | C5:2 C5:1.5 C5:.5",
                 "Dm7 G7 | C6 Am7 | Fmaj7 G7 | C6 Em7 | Am7 Fmaj7 | Em7 | Dm7 Fmaj7 | Am7 D7"),
              C=("E5:2 D5:1.5 G4:.5 | C5:3 B4:.5 A4:.5 | G4:1.5 G4:.5 A4:1.5 G4:.5 | G4:3.5 C5:.5 | "
                 "D5:3.5 G4:.5 | G5:3 F5:1 | E5:1.5 D5:.5 C5:1 B4:.25 C5:.25 D5:.5 | C5:4",
                 "Cmaj7 G7 | C6 Fmaj7 | Em7 Dm7 G7 | C6 A7b9 | Dm7 G7 | C6 F6 | C6 G7sus G7 | C6")), swing=.667, intro='pedal', end='hold'),

    # key A minor
    _tune('Shchedryk (Carol of the Bells)', 'Mykola Leontovych, on a Ukrainian New Year song, 1916', 'Gm', -2, 104, 3, 'ABC',
          ['piano', 'guitar'], ['vibes', 'piano'], dict(
              A=(' | '.join([_BELL] * 8), "Am7 | Am7 | F#m7b5 | Fmaj7 | Dm7 | G7sus | C6 | Fmaj7"),
              B=(' | '.join([_CHIME] * 4) + " | A5:1 A5:.5 A5:.5 G5:.5 F5:.5 | E5:1 E5:.5 E5:.5 D5:.5 C5:.5 | D5:1 D5:.5 D5:.5 E5:.5 D5:.5 | A4:1 A4:.5 A4:.5 A4:1",
                 "Am7 | C6 | Fmaj7 | D7 | Dm7 | Cmaj7 | Bm7b5 | Am7"),
              C=("E4:.5 F#4:.5 G#4:.5 A4:.5 B4:.5 C5:.5 | D5:.5 E5:.5 D5:1 C5:1 | E4:.5 F#4:.5 G#4:.5 A4:.5 B4:.5 C5:.5 | D5:.5 E5:.5 D5:1 C5:1 | "
                 + ' | '.join([_BELL] * 4),
                 "G#dim7 | Am7 | Bm7b5 | Fmaj7 | Am7 | F#m7b5 | Fmaj7 | Am6")), swing=.5, intro='pedal', end='vamp'),

    # hymnal key G, 6/8; each half bar of the 6/8 is one waltz bar; two verses
    _tune('I Saw Three Ships', 'traditional English; W. Sandys, Christmas Carols Ancient and Modern, 1833', 'A', 2, 120, 3, 'AB',
          ['guitar', 'vibes'], ['piano', 'guitar'], dict(
              A=(_SHIP, "D7sus | G6 | Am7 | Bm7 | Am7 D7 | Em7 | Cmaj7 | D7 | Bm7 E7 | Am7 | D7 | Gmaj7 | C6 | Em7 | A7 | Am7 D7 | G6"),
              B=(_SHIP, "D7sus | Em7 | F#m7b5 | Gmaj7 | Am7 | G6 | Cmaj7 | Am7 D7 | G7sus G7 | Cmaj7 | Cm6 | Bm7 | Am7 | Em7 | Cmaj7 | D7sus D7 | G6")),
          pickup=True, intro='quote', end='tag'),

    # hymnal key G minor; ends on the major third, as in the oldest copy
    _tune('Coventry Carol', 'traditional English, 16th c.; tune written down 1591, printed by T. Sharp, 1825', 'Em', -3, 66, 3, 'AB',
          ['guitar', 'piano'], ['vibes'], dict(
              A=("G4:1 G4:1 F#4:1 | G4:2 Bb4:1 | A4:2 G4:1 | F#4:3 | G4:1 A4:1 Bb4:1 | C5:2 A4:1 | G4:3",
                 "Gm6 | Ebmaj7 | Cm6 | D7b9 | Gm7 | Cm7 D7 | Ebmaj7"),
              B=("D5:3 | C5:2 Bb4:1 | A4:2 Bb4:1 | A4:2 G4:1 | F#4:3 | G4:1 F#4:1 G4:1 | C5:2 A4:1 | B4:3 | r:3",
                 "Bbmaj7 | Cm7 | Gm7 | Em7b5 | D7b9 | Gm6 | Cm7 D7 | G6 | Cm6")), swing=.55, intro='quote', end='hold'),

    # hymnal key F
    _tune("Lo, How a Rose E'er Blooming", 'German (Es ist ein Ros entsprungen), Speyer hymnal, Cologne 1599; M. Praetorius, 1609', 'Ab', 3, 66, 4, 'ABCD',
          ['piano', 'vibes'], ['guitar'], dict(
              A=(_ROSE, "F6 | Fmaj7 Bb6 | Am7 Dm7 | Gm7 C7 | Bbmaj7 C7sus C7 | F6 Am7"),
              B=(_ROSE, "F6 | Dm7 Gm7 | Am7 D7 | Gm7 Em7b5 | Dm7 Bm7b5 C7 | Bbmaj7"),
              C=("r:2 A4:2 | G4:2 E4:2 | F4:2 D4:2 | C4:2 r:2", "Bbmaj7 | Gm7 C7 | Dm7 Bb6 | Am7 C7sus"),
              D=(_ROSE, "C7sus | Am7 Bb6 | F6 F7 | Gm7 Bbm6 | Dm7 C7sus C7 | F6")), pickup=True, swing=.57, intro='quote', end='tag'),

    # hymnal key F
    _tune("Once in Royal David's City", 'Henry J. Gauntlett (tune "Irby"), 1849', 'G', 2, 60, 4, 'ABC', ['piano', 'guitar'], ['vibes', 'guitar'], dict(
              A=("C4:1 E4:1 F4:1.5 F4:.5 | F4:.5 E4:.5 F4:.5 G4:.5 G4:1 F4:1 | F4:1 A4:1 C5:1.5 A4:.5 | A4:.5 G4:.5 F4:.5 E4:.5 F4:2",
                 "Fmaj7 Dm7 | Gm7 C7sus | F6 Am7 | Gm7 C7 Dm7 Cm7"),
              B=("C4:1 E4:1 F4:1.5 F4:.5 | F4:.5 E4:.5 F4:.5 G4:.5 G4:1 F4:1 | F4:1 A4:1 C5:1.5 A4:.5 | A4:.5 G4:.5 F4:.5 E4:.5 F4:2",
                 "Bbmaj7 Bdim7 | F6 Gm7 | Dm7 F7 | Gm7 C7 F6 F6"),
              C=("D5:1.5 D5:.5 C5:1 F4:1 | Bb4:1.5 Bb4:.5 A4:2 | D5:1.5 D5:.5 C5:1 A4:1 | A4:.5 G4:.5 F4:.5 E4:.5 F4:2",
                 "Bbmaj7 F6 | Gm7 D7 | Gm7 Am7 | C7sus C7 F6 F6")), hand=8, swing=.57, intro='turn', end='hold'),

    # hymnal key G
    _tune('Ding Dong! Merrily on High', "Branle de l'Official, T. Arbeau, Orchesographie, 1589; as a carol by G. R. Woodward, 1924", 'Bb', 3, 100, 4, 'ABC',
          ['vibes', 'piano'], ['guitar', 'vibes'], dict(
              A=("G4:1 G4:1 A4:.5 G4:.5 F#4:.5 E4:.5 | D4:3 D4:1 | E4:1 G4:1 G4:1 F#4:1 | G4:2 G4:2", "G6 Am7 | Bm7 E7 | Am7 D7sus D7 | G6 Em7"),
              B=("G4:1 G4:1 A4:.5 G4:.5 F#4:.5 E4:.5 | D4:3 D4:1 | E4:1 G4:1 G4:1 F#4:1 | G4:2 G4:2", "Em7 C#m7b5 | Cmaj7 F7#11 | Em7 A7 | C6 D7sus"),
              C=("D5:1.5 C5:.5 B4:.5 C5:.5 D5:.5 B4:.5 | C5:1.5 B4:.5 A4:.5 B4:.5 C5:.5 A4:.5 | B4:1.5 A4:.5 G4:.5 A4:.5 B4:.5 G4:.5 | "
                 "A4:1.5 G4:.5 F#4:.5 G4:.5 A4:.5 F#4:.5 | G4:1.5 F#4:.5 E4:.5 F#4:.5 G4:.5 E4:.5 | F#4:1.5 E4:.5 D4:1 D4:1 | E4:1 G4:1 G4:1 F#4:1 | G4:2 G4:2",
                 "Gmaj7 Em7 | Am7 D7 | Cmaj7 Am7 | F#m7b5 B7 | Em7 A7 | Bm7 E7 | Am7 D7sus D7 | G6")), swing=.60, intro='bass', end='tag'),

    # key F; two verses
    _tune('The Holly and the Ivy', 'traditional English; Cecil Sharp, English Folk-Carols, 1911', 'D', -3, 88, 3, 'AB', ['guitar', 'vibes'], ['piano', 'guitar'], dict(
              A=(_HOLLY, "C7sus | F6 | Dm7 | Bb6 | Am7 D7 | Gm7 | Am7 Dm7 | Gm7 C7 | F6"),
              B=(_HOLLY, "C7sus | Dm7 | Bbmaj7 | Gm7 | Am7 | Dm7 | Bbmaj7 | Bbm6 C7 | F6")), pickup=True, swing=.57, intro='pedal', end='vamp'),

    # key C; the verse is 6/8, the refrain 2/2 with swung eighths, one beat all the way through
    _tune('Here We Come A-Wassailing', 'traditional English; Bramley and Stainer, Christmas Carols New and Old, 1871', 'F', 5, 96, 4, 'AB',
          ['piano', 'vibes'], ['guitar', 'piano'], dict(
              A=("C4:.5 D4:.5 E4:.5 D4:.5 C4:.5 D4:.5 E4:.5 D4:.5 | C4:.5 G4:.5 G4:.5 G4:.5 G4:2 | A4:.5 A4:.5 G4:.5 E4:.5 G4:.5 F4:.5 E4:.5 D4:.5 | C4:.5 D4:.5 E4:1 F4:2",
                 "C6 Am7 | Dm7 G7 | Fmaj7 C6 | Am7 G7"),
              B=("E4:1.5 F4:.5 G4:1 C5:1 | A4:2 G4:1 E4:.5 F4:.5 | G4:1.5 G4:.5 C5:1 A4:1 | G4:3 E4:.5 F4:.5 | "
                 "G4:1 A4:.5 E4:.5 F4:1 D4:.5 C4:.5 | B3:.5 C4:.5 E4:.5 C4:.5 F4:1 E4:.5 F4:.5 | G4:1 A4:.5 E4:.5 F4:1 D4:1 | C4:1 B3:1 C4:2",
                 "Cmaj7 Am7 | Fmaj7 Em7 | Em7 F6 | C6 C7 | Fmaj7 Dm7 | Am7 G7 | Em7 Dm7 | G7sus G7 C6 C6")), swing=.667, intro='turn', end='tag'),

    # printed key E flat; a cradle song rather than a carol
    _tune("Cradle Song (Brahms's Lullaby)", 'Johannes Brahms, Wiegenlied, op. 49 no. 4, 1868', 'C', -3, 72, 3, 'AB', ['vibes', 'guitar'], ['piano', 'guitar'], dict(
              A=("r:2 G4:.5 G4:.5 | Bb4:1.5 G4:.5 G4:1 | Bb4:2 G4:.5 Bb4:.5 | Eb5:1 D5:1.5 C5:.5 | C5:1 Bb4:1 F4:.5 G4:.5 | "
                 "Ab4:1.5 F4:.5 F4:.5 G4:.5 | Ab4:2 F4:.5 Ab4:.5 | D5:.5 C5:.5 Bb4:1 D5:1 | Eb5:2 r:1",
                 "Eb6 | Ebmaj7 | Cm7 | Cm7 Gm7 | Gm7 Gbdim7 | Fm7 | Fm7 Bb7 | Bb7 E7#11 | Eb6"),
              B=("r:2 Eb4:.5 Eb4:.5 | Eb5:2 C5:.5 Ab4:.5 | Bb4:2 G4:.5 Eb4:.5 | Ab4:1 Bb4:1 C5:1 | Bb4:2 Eb4:.5 Eb4:.5 | "
                 "Eb5:2 C5:.5 Ab4:.5 | Bb4:2 G4:.5 Eb4:.5 | Ab4:1 G4:1 F4:1 | Eb4:2 r:1",
                 "Eb7 | Abmaj7 | Gm7 C7 | Fm7 Bb7sus | Ebmaj7 Eb7 | Cm7 Fm7 | Ebmaj7 Cm7 | Fm7 Bb7 | Eb6")), pickup=True, swing=.55, intro='bass', end='hold'),
]
