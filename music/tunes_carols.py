"""Eleven more public-domain carols in the dict format of compose.py (melody 'pitch:beats', bars split by '|').

Tunes are entered in the key hymnals usually print them in, so they can be proofread against a hymnal, and are
moved to the playing key by _tune(). The jazz harmony is original to this project. Every tune was published
before 1929 (US public domain); see each 'by'.

compose.library() picks up TUNES_CAROLS and EXTRA_Q from here by itself.
Check:  python music/tunes_carols.py
"""
import re

# Chord qualities compose.Q lacks: (rootless voicing, chord tones for lines, scale). tunes_originals.py defines the
# same two; keep them equal, because library() lets the later file win.
EXTRA_Q = {
    '7sus': ([5, 7, 10, 14], [0, 5, 7, 10], [0, 2, 4, 5, 7, 9, 10]),        # dominant with the tonic held over it
    '7#11': ([4, 6, 10, 14], [0, 4, 7, 10], [0, 2, 4, 6, 7, 9, 10]),        # tritone-substitute dominant
}

_SHARP = 'C C# D D# E F F# G G# A A# B'.split()
_FLAT = 'C Db D Eb E F Gb G Ab A Bb B'.split()
_PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def _shift(sec, semis, names):
    """Transpose one (melody, chords) section by semis, spelling with names."""
    def num(l, a): return _PC[l] + (a == '#') - (a == 'b')
    def note(m):
        n = num(m[1], m[2]) + 12 * int(m[3]) + semis
        return f'{names[n % 12]}{n // 12}:'
    def chord(m): return names[(num(m[1], m[2]) + semis) % 12] + m[3]
    return re.sub(r'([A-G])([#b]?)(\d):', note, sec[0]), re.sub(r'([A-G])([#b]?)(\S*)', chord, sec[1])


def _tune(name, by, key, semis, bpm, beats, form, lead, solo, pickup=False, feel=None, hand=None, **secs):
    names = _SHARP if key in ('G', 'D', 'A', 'E', 'B', 'Em', 'Bm', 'F#m') else _FLAT
    T = dict(name=name, by=by, key=key, bpm=bpm, beats=beats, form=form, lead=lead, solo=solo)
    if pickup: T['pickup'] = True
    if feel: T['feel'] = feel
    if hand: T['hand'] = hand
    for k, s in secs.items(): T[k] = _shift(s, semis, names)
    return T


# Two rules of compose.py shape the data. With pickup=True every section opens with a pickup bar, which is laid over
# the last bar of the section before; that bar must leave room for it. And the chord under the last melody note is
# taken as the tonic the piece comes home to, so any turnaround sits in a bar of rest after that note.
TUNES_CAROLS = [
    # hymnal key D
    _tune('The First Noel', 'English traditional; W. Sandys, Christmas Carols Ancient and Modern, 1833',
          'E', 2, 88, 3, 'ABC', ['guitar', 'piano'], ['vibes'], pickup=True,
          A=("r:2 F#4:.5 E4:.5 | D4:1.5 E4:.5 F#4:.5 G4:.5 | A4:2 B4:.5 C#5:.5 | D5:1 C#5:1 B4:1 | A4:2 B4:.5 C#5:.5 | "
             "D5:1 C#5:1 B4:1 | A4:1 B4:1 C#5:1 | D5:1 A4:1 G4:1 | F#4:2 r:1",
             "A7sus | D6 Bm7 | Gmaj7 A7 | Bm7 E7 | Em7 A7 | Bm7 G6 | F#m7 | Em7 A7 | Dmaj7 A7sus"),
          B=("r:2 F#4:.5 E4:.5 | D4:1.5 E4:.5 F#4:.5 G4:.5 | A4:2 B4:.5 C#5:.5 | D5:1 C#5:1 B4:1 | A4:2 B4:.5 C#5:.5 | "
             "D5:1 C#5:1 B4:1 | A4:1 B4:1 C#5:1 | D5:1 A4:1 G4:1 | F#4:2 r:1",
             "A7sus | Bm7 E7sus | Am7 D7 | Gmaj7 E7 | F#m7 B7sus | Em7 A7 | Dmaj7 F#7 | Gmaj7 A7sus | Dmaj7 D7"),
          C=("r:2 F#4:.5 E4:.5 | D4:1.5 E4:.5 F#4:.5 G4:.5 | A4:2 D5:.5 C#5:.5 | B4:2 B4:1 | A4:3 | "
             "D5:1 C#5:1 B4:1 | A4:1 B4:1 C#5:1 | D5:1 A4:1 G4:1 | F#4:2 r:1",
             "A7sus | Gmaj7 A7 | F#m7 Bm7 | Gmaj7 Em7 | F#m7 F7 | Em7 A7 | Dmaj7 Bm7 | Em7 A7 | D6")),

    # hymnal key E minor / G; printed in 3/8, so one hymnal bar is one bar here
    _tune('We Three Kings', 'John Henry Hopkins Jr., 1857; published in his Carols, Hymns, and Songs, 1863',
          'Gm', 3, 104, 3, 'AB', ['vibes', 'guitar'], ['piano', 'vibes'],
          A=("B4:2 A4:1 | G4:2 E4:1 | F#4:1 G4:1 F#4:1 | E4:3 | B4:2 A4:1 | G4:2 E4:1 | F#4:1 G4:1 F#4:1 | E4:3 | "
             "G4:2 G4:1 | A4:2 A4:1 | B4:2 B4:1 | D5:1 C5:1 B4:1 | A4:1 B4:1 A4:1 | G4:2 F#4:1 | E4:3 | F#4:2 A4:1",
             "Em7 | Cmaj7 | F#m7b5 B7b9 | Em6 | Em7 | Am7 | F#m7b5 B7b9 | Em7 | "
             "Cmaj7 | D7 | Gmaj7 | Bm7 E7b9 | Am7 | Cmaj7 B7b9 | Em6 | D7"),
          B=("G4:2 G4:1 | G4:2 D4:1 | G4:2 E4:1 | G4:3 | G4:2 G4:1 | G4:2 D4:1 | G4:2 E4:1 | G4:3 | "
             "G4:2 G4:1 | A4:2 B4:1 | C5:2 B4:1 | A4:2 B4:1 | G4:2 G4:1 | G4:2 D4:1 | G4:2 E4:1 | G4:3",
             "G6 | Em7 | Cmaj7 | G6 | Em7 | Am7 | Cmaj7 | G6 F7 | "
             "Em7 | D7 | Am7 | Bm7 E7b9 | Em7 | Cmaj7 | Am7 D7 | G6")),

    # hymnal key Bb; printed in 6/8, so one hymnal bar is two waltz bars here
    _tune('It Came Upon the Midnight Clear', 'Richard Storrs Willis (tune "Carol"), 1850',
          'Ab', -2, 108, 3, 'ABCD', ['piano', 'vibes'], ['guitar', 'piano'], pickup=True,
          A=("r:2 F4:1 | D5:2 A4:1 | C5:1 Bb4:1 G4:1 | F4:2 G4:1 | F4:2 F4:1 | G4:1 A4:1 Bb4:1 | Bb4:1 C5:1 D5:1 | C5:3 | r:3",
             "Cm7 F7 | Bbmaj7 | Gm7 | Dm7 | Bb7 | Ebmaj7 | C7 | Cm7 | F7"),
          B=("r:2 F4:1 | D5:2 A4:1 | C5:1 Bb4:1 G4:1 | F4:2 G4:1 | F4:2 F4:1 | G4:2 G4:1 | A4:1 G4:1 F4:1 | Bb4:3 | r:3",
             "F7 | Bbmaj7 | Gm7 | Cm7 | Fm7 Bb7 | Ebmaj7 | F7 | Bb6 | Bb6 Am7b5"),
          C=("r:2 D5:1 | D5:2 D4:1 | D4:1 E4:1 F#4:1 | G4:2 A4:1 | Bb4:2 D5:1 | C5:1 Bb4:1 A4:1 | G4:1 A4:1 G4:1 | F4:3 | r:3",
             "Am7b5 | D7 | D7sus D7 | Gm7 | Em7b5 | Fmaj7 | Gm7 C7 | Cm7 | F7sus"),
          D=("r:2 F4:1 | D5:2 A4:1 | C5:1 Bb4:1 G4:1 | F4:2 G4:1 | F4:2 F4:1 | G4:2 G4:1 | A4:1 G4:1 F4:1 | Bb4:3 | r:3",
             "F7 | Bbmaj7 | Eb6 | Dm7 | Db7 | Cm7 | F7 | Bb6 | Bb6")),

    # hymnal key F
    _tune('O Little Town of Bethlehem', 'Lewis H. Redner (tune "St. Louis"), 1868; published 1874',
          'Eb', -2, 63, 4, 'A', ['vibes', 'piano'], ['guitar'], pickup=True,
          A=("r:3 A4:1 | A4:1 A4:1 G#4:1 A4:1 | C5:1 Bb4:1 D4:1 G4:1 | F4:1 E4:.5 F4:.5 G4:1 C4:1 | A4:3 A4:1 | "
             "A4:1 A4:1 D5:1 C5:1 | C5:1 Bb4:1 D4:1 G4:1 | F4:1 E4:.5 F4:.5 A4:1 G4:1 | F4:3 A4:1 | "
             "A4:1 A4:1 G4:1 F4:1 | E4:2 E4:1 E4:1 | D4:1 E4:1 F4:1 G4:1 | A4:3 A4:1 | "
             "A4:1 A4:1 G#4:1 A4:1 | C5:1 Bb4:1 D4:1 D5:1 | C5:1 F4:1 A4:1.5 G4:.5 | F4:3 r:1",
             "C7sus | Fmaj7 F#dim7 | Gm7 C7 | Dm7 Gm7 | Fmaj7 Eb7#11 | "
             "Am7 D7sus | Gm7 Bbmaj7 | Gm7 C7 | F6 Dm7 | "
             "Dm7 Gm7 | Em7b5 A7b9 | Dm7 G7 | A7 C7 | "
             "Fmaj7 F#dim7 | Gm7 Bbmaj7 | F6 C7 | F6")),

    # hymnal key F
    _tune('Away in a Manger', 'James R. Murray (tune "Mueller"), Dainty Songs for Little Lads and Lasses, 1887',
          'Bb', 5, 72, 3, 'A', ['guitar', 'vibes'], ['piano', 'guitar'], pickup=True,
          A=("r:2 C5:1 | C5:1.5 Bb4:.5 A4:1 | A4:1.5 G4:.5 F4:1 | F4:1 E4:1 D4:1 | C4:2 C4:1 | "
             "C4:1.5 D4:.5 C4:1 | C4:1 G4:1 E4:1 | D4:1 C4:1 F4:1 | A4:2 C5:1 | "
             "C5:1.5 Bb4:.5 A4:1 | A4:1.5 G4:.5 F4:1 | F4:1 E4:1 D4:1 | C4:2 C4:1 | "
             "Bb4:1.5 A4:.5 G4:1 | A4:1 G4:1 F4:1 | G4:1 D4:1 E4:1 | F4:2 r:1",
             "Gm7 C7 | Fmaj7 | Dm7 | Gm7 | C7sus C7 | "
             "Gm7 | C7 | Bbmaj7 F6 | Am7 D7b9 | "
             "Gm7 C7 | Fmaj7 Dm7 | Bbmaj7 Gm7 | Am7 F7 | "
             "Bb6 Gm7 | Am7 Dm7 | Gm7 C7 | F6")),

    # hymnal key G; the tune is 17 bars, plus a bar of turnaround
    _tune('Good King Wenceslas', 'Spring carol "Tempus adest floridum", Piae Cantiones, 1582; with these words 1853',
          'A', 2, 104, 4, 'ABC', ['vibes', 'piano'], ['guitar', 'vibes', 'piano'],
          A=("G4:1 G4:1 G4:1 A4:1 | G4:1 G4:1 D4:2 | E4:1 D4:1 E4:1 F#4:1 | G4:2 G4:2",
             "G6 Em7 | Cmaj7 G6 | Am7 D7 | G6 Em7"),
          B=("G4:1 G4:1 G4:1 A4:1 | G4:1 G4:1 D4:2 | E4:1 D4:1 E4:1 F#4:1 | G4:2 G4:2",
             "Em7 A7 | Dm7 G7 | Cmaj7 D7 | G6"),
          C=("D5:1 C5:1 B4:1 A4:1 | B4:1 A4:1 G4:2 | E4:1 D4:1 E4:1 F#4:1 | G4:2 G4:2 | "
             "D4:1 D4:1 E4:1 F#4:1 | G4:1 G4:1 A4:2 | D5:1 C5:1 B4:1 A4:1 | G4:2 C5:2 | G4:4 | r:4",
             "Bm7 Em7 | Em7 Cmaj7 | Am7 D7 | G6 G7 | "
             "Cmaj7 D7 | Em7 A7 | Am7 D7 | Em7 C6 | G6 | Am7 D7")),

    # hymnal key F
    _tune('In the Bleak Midwinter', 'Gustav Holst (tune "Cranham"), The English Hymnal, 1906',
          'Db', -4, 58, 4, 'AB', ['piano', 'piano'], ['guitar'],
          A=("A4:1.5 Bb4:.5 C5:1 A4:1 | G4:2 F4:2 | G4:1.5 A4:.5 G4:1 D4:1 | G4:4 | "
             "A4:1.5 Bb4:.5 C5:1 A4:1 | G4:2 F4:2 | G4:1 A4:1 G4:1.5 F4:.5 | F4:4",
             "Fmaj7 Am7 | Bbmaj7 Dm7 | Gm7 Em7b5 | C7sus C7 | Fmaj7 F7 | Bbmaj7 Bbm6 | Gm7 C7 | F6 F7"),
          B=("Bb4:1.5 A4:.5 Bb4:1 C5:1 | D5:1 D5:1 A4:2 | C5:1 A4:1 G4:1 F4:1 | E4:4 | "
             "A4:1.5 Bb4:.5 C5:1 A4:1 | G4:2 F4:2 | G4:1 A4:1 G4:1.5 F4:.5 | F4:4",
             "Gm7 C7 | Bbmaj7 Am7 | Dm7 G7 | Am7 C7 | Fmaj7 Am7 | Bbmaj7 Bbm6 | Gm7 C7sus | F6")),

    # hymnal key E minor
    _tune('O Come, O Come, Emmanuel', '15th-century French processional (tune "Veni Emmanuel"); T. Helmore, The Hymnal Noted, 1850s',
          'Fm', 1, 66, 4, 'A', ['guitar', 'vibes'], ['piano'], hand=12, pickup=True,
          A=("r:3 E4:1 | G4:1 B4:1 B4:1 B4:1 | A4:1 C5:1 B4:1 A4:1 | G4:3 A4:1 | B4:1 G4:1 E4:1 G4:1 | A4:1 F#4:1 E4:1 D4:1 | E4:3 A4:1 | "
             "A4:1 E4:1 E4:1 F#4:1 | G4:2 F#4:1 E4:1 | D4:3 G4:1 | A4:1 B4:1 B4:1 B4:1 | A4:1 C5:1 B4:1 A4:1 | G4:3 D5:1 | "
             "D5:3 B4:1 | B4:3 B4:1 | A4:1 C5:1 B4:1 A4:1 | G4:3 A4:1 | B4:1 G4:1 E4:1 G4:1 | A4:1 F#4:1 E4:1 D4:1 | E4:3 r:1",
             "B7sus | Em7 Cmaj7 | Am7 D7 | G6 Em7 | Cmaj7 Am7 | F#m7b5 B7sus | Em7 | "
             "Am7 Cmaj7 | Em7 A7 | D6 Em7 | Cmaj7 Em7 | Am7 D7 | G6 Em7 | "
             "Bm7 | Cmaj7 G6 | F#m7b5 B7sus | Em7 A7 | Cmaj7 Am7 | F#m7b5 B7sus | Em6")),

    # hymnal key F
    _tune('Angels We Have Heard on High', 'French traditional (tune "Gloria"); Nouveau recueil de cantiques, 1855',
          'C', -5, 104, 4, 'ABCD', ['piano', 'vibes'], ['vibes', 'guitar'], feel='bossa',
          A=("A4:1 A4:1 A4:1 C5:1 | C5:1.5 Bb4:.5 A4:2 | A4:1 G4:1 A4:1 C5:1 | A4:1.5 G4:.5 F4:2",
             "Fmaj7 Dm7 | Gm7 C7 | Am7 Dm7 | C7 F6"),
          B=("A4:1 A4:1 A4:1 C5:1 | C5:1.5 Bb4:.5 A4:2 | A4:1 G4:1 A4:1 C5:1 | A4:1.5 G4:.5 F4:2",
             "Dm7 Am7 | Bbmaj7 D7b9 | Gm7 Am7 | Bbmaj7 F6"),
          C=("C5:2 D5:.5 C5:.5 Bb4:.5 A4:.5 | Bb4:2 C5:.5 Bb4:.5 A4:.5 G4:.5 | A4:2 Bb4:.5 A4:.5 G4:.5 F4:.5 | "
             "G4:1.5 C4:.5 C4:2 | F4:1 G4:1 A4:1 Bb4:1 | A4:2 G4:2",
             "Am7 D7sus | Gm7 C7 | Fmaj7 Bb6 | Gm7 C7 | Dm7 Gm7 | C7sus C7"),
          D=("C5:2 D5:.5 C5:.5 Bb4:.5 A4:.5 | Bb4:2 C5:.5 Bb4:.5 A4:.5 G4:.5 | A4:2 Bb4:.5 A4:.5 G4:.5 F4:.5 | "
             "G4:1.5 C4:.5 C4:2 | F4:1 G4:1 A4:1 Bb4:1 | A4:2 G4:2 | F4:4 | r:4",
             "Cm7 F7 | Bb6 Gm7 | Am7 Gm7 | G7 C7 | Dm7 Gm7 | C7sus C7 | F6 | Gm7 C7")),

    # hymnal key F
    _tune('Auld Lang Syne', 'Scottish traditional; to this tune in G. Thomson, Select Collection of Scotish Airs, 1799',
          'G', 2, 66, 4, 'A', ['guitar', 'piano'], ['vibes'], pickup=True,
          A=("r:3 C4:1 | F4:1.5 E4:.5 F4:1 A4:1 | G4:1.5 F4:.5 G4:1 A4:1 | F4:1.5 F4:.5 A4:1 C5:1 | D5:3 D5:1 | "
             "C5:1.5 A4:.5 A4:1 F4:1 | G4:1.5 F4:.5 G4:1 A4:1 | F4:1.5 D4:.5 D4:1 C4:1 | F4:3 D5:1 | "
             "C5:1.5 A4:.5 A4:1 F4:1 | G4:1.5 F4:.5 G4:1 D5:1 | C5:1.5 A4:.5 A4:1 C5:1 | D5:3 D5:1 | "
             "C5:1.5 A4:.5 A4:1 F4:1 | G4:1.5 F4:.5 G4:1 A4:1 | F4:1.5 D4:.5 D4:1 C4:1 | F4:3 r:1",
             "Gm7 C7 | F6 Dm7 | Gm7 C7 | F6 F7 | Bbmaj7 Bdim7 | "
             "Am7 Dm7 | Gm7 C7 | Bbmaj7 C7 | F6 Dm7 | "
             "Fmaj7 Dm7 | Gm7 C7 | Am7 D7 | Gm7 E7 | "
             "Am7 Dm7 | G7 C7 | Gm7 C7 | F6")),

    # hymnal key G
    _tune('O Come, All Ye Faithful', 'John F. Wade (tune "Adeste Fideles"), c. 1743; printed 1751 and 1782',
          'D', -5, 76, 4, 'A', ['vibes', 'piano'], ['guitar'], hand=8, pickup=True,
          A=("r:3 G4:1 | G4:2 D4:1 G4:1 | A4:2 D4:2 | B4:1 A4:1 B4:1 C5:1 | B4:2 A4:1 G4:1 | "
             "G4:2 F#4:1 E4:1 | F#4:1 G4:1 A4:1 B4:1 | F#4:2 E4:1.5 D4:.5 | D4:3 r:1 | "
             "D5:2 C5:1 B4:1 | C5:2 B4:2 | A4:1 B4:1 G4:1 A4:1 | F#4:1.5 E4:.5 D4:1 G4:1 | "
             "G4:1 F#4:1 G4:1 A4:1 | G4:2 D4:1 B4:1 | B4:1 A4:1 B4:1 C5:1 | B4:2 A4:1 B4:1 | "
             "C5:1 B4:1 A4:1 G4:1 | F#4:2 G4:1 C5:1 | B4:2 A4:1.5 G4:.5 | G4:3 r:1",
             "D7sus | G6 Em7 | Am7 D7 | Gmaj7 Em7 | Cmaj7 Am7 | "
             "Em7 A7 | Dmaj7 Bm7 | Em7 A7 | D6 D7 | "
             "Gmaj7 Am7 | D7 Gmaj7 | Am7 Em7 | D7 Em7 | "
             "Cmaj7 Am7 | Em7 G6 | Cmaj7 Am7 | Em7 A7 | "
             "Am7 A7 | D7 Am7 | Gmaj7 D7 | G6")),
]

# ---------------------------------------------------------------- self-check
# Melody degrees that sit well on each quality: chord tones and usual tensions. The root is left out where the
# voicing puts a note a semitone from it (maj7, 7b9).
FITS = {'maj7': {2, 4, 6, 7, 9, 11}, '6': {0, 2, 4, 7, 9}, 'm7': {0, 2, 3, 5, 7, 10}, 'm6': {0, 2, 3, 5, 7, 9, 11},
        '7': {0, 2, 4, 7, 9, 10}, '7b9': {1, 4, 7, 8, 10}, 'm7b5': {0, 3, 5, 6, 8, 10}, 'dim7': {0, 2, 3, 5, 6, 8, 9, 11},
        '7sus': {0, 2, 5, 7, 9, 10}, '7#11': {0, 2, 4, 6, 7, 9, 10}}
RANGE = dict(piano=(48, 96), vibes=(53, 89), guitar=(48, 81))       # what the instruments (and the sound font) can play
# Melody notes that are on a strong beat or last a full beat and still rub against their chord, each looked at and
# kept: (tune, bar of the chorus with a pickup bar as 0, beat): reason. Anything not listed here fails the check.
# All are on weak beats, and compose.py drops comping notes a semitone from the melody.
JUDGED = {
    ('The First Noel', 13, 2): 'step between seventh and fifth',
    ('The First Noel', 21, 2): 'step between seventh and fifth',
    ('We Three Kings', 3, 2): 'neighbour note, returns at once',
    ('We Three Kings', 7, 2): 'neighbour note, returns at once',
    ('We Three Kings', 12, 2): 'passing step from third to root',
    ('It Came Upon the Midnight Clear', 21, 2): 'passing fourth between fifth and third, as in the hymnal',
    ('Away in a Manger', 3, 2): 'step between seventh and fifth',
    ('Good King Wenceslas', 5, 4): 'root over a flat ninth, passing down to the next chord',
    ('Good King Wenceslas', 9, 2): 'passing step from third to root',
    ('O Come, O Come, Emmanuel', 5, 4): 'minor third over a sus dominant: a sharp ninth resolving up a step to the tonic',
    ('O Come, O Come, Emmanuel', 18, 4): 'minor third over a sus dominant: a sharp ninth resolving up a step to the tonic',
    ('O Come, All Ye Faithful', 3, 4): 'passing sixth, resolves down a step',
    ('O Come, All Ye Faithful', 6, 2): 'passing fourth between third and fifth',
}


def check():
    import compose as C
    C.library(); C.Q.update(EXTRA_Q); bad = []; judged = set(); names = [t['name'].lower() for t in C.TUNES]
    for T in TUNES_CAROLS:
        bt, nm = T['beats'], T['name']; err = lambda *a: bad.append((nm,) + a)
        if nm.lower() in names: err('duplicate tune')
        names.append(nm.lower())
        if not 56 <= T['bpm'] <= 112: err('tempo', T['bpm'])
        ends = []
        for s in T['form']:
            for q in {C.chord(c)[1] for c in T[s][1].replace('|', ' ').split()} - set(C.Q): err(s, 'unknown chord quality', q)
            m, c = C.parse(T[s], bt)                                # raises if a bar does not add up or the bar counts differ
            ends.append((m[0][0], max(a + d for a, d, _ in m) - (len(c) - 1) * bt))
        if T.get('pickup'):                                         # each section must leave room for the next pickup
            for i, (_, e) in enumerate(ends):
                if e > ends[(i + 1) % len(ends)][0] + 1e-6: err(T['form'][i], 'runs into the next pickup')
        mel, chs, up = C.chorus(T); ps = [p for _, _, p in mel]     # as compose.py will play it, dominants already altered
        for a, d, p in mel:
            b, x = int(a // bt), a % bt; bar = [(0, up)] if b < 0 else chs[b]
            for i, (x0, (r, q)) in enumerate(bar):                  # each chord this note sounds over
                x1 = bar[i + 1][0] if i + 1 < len(bar) else bt
                if min(x1, x + d) - max(x0, x) <= 0 or (p - r) % 12 in FITS[q]: continue
                where = f'bar {b + 1} beat {x + 1:g}: {C_name(p)} for {d:g} on {_FLAT[r]}{q}'; key = (nm, b + 1, x + 1)
                if not (x in (0, 2) or x < x0 or d >= 1): print('  passing  ', where)
                elif key in JUDGED: judged.add(key); print('  judged   ', where, '-', JUDGED[key])
                else: err('note does not fit:', where)
        home = C.tonic(mel, chs, bt); rel = {'Gm': 'Bb'}.get(T['key'], T['key'])      # We Three Kings ends in the relative major
        if (home[0], C.minor(home[1])) != (C.chord(rel.rstrip('m'))[0], rel.endswith('m')): err('does not come home to the tonic', home)
        band = C.Band(T); where = []
        for w in dict.fromkeys(T['lead']):
            o = band.fit(w, mel); lo, hi = min(ps) + o, max(ps) + o; where.append(f'{w} {C_name(lo)}-{C_name(hi)}')
            if not (RANGE[w][0] <= lo and hi <= RANGE[w][1]): err(w, 'out of range', where[-1])
        print(f"{nm}: {T['key']}, {bt}/4 at {T['bpm']}{' bossa' if T.get('feel') else ''}, {len(chs)} bars, lead {', '.join(where)}; solo {', '.join(T['solo'])}; about {band.end:.0f} s")
    for k in set(JUDGED) - judged: bad.append(('stale JUDGED entry', k))
    for b in bad: print('PROBLEM', *b)
    print(f'{len(TUNES_CAROLS)} tunes, {len(judged)} judged exceptions, {len(bad)} problems'); return not bad


def C_name(n): return f'{_FLAT[n % 12]}{n // 12 - 1}'


if __name__ == '__main__':
    raise SystemExit(0 if check() else 1)
