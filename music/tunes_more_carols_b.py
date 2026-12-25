"""Twelve more public-domain Christmas and winter tunes in the dict format of compose.py (melody 'pitch:beats', bars split by '|').

Tunes are entered in a key they are commonly printed in, so they can be proofread, and moved to the playing key by _tune(). The jazz
harmony is original to this project. Every tune was published before 1929 (US public domain); see each 'by'. Only tunes are used, no
modern arrangement. compose.library() picks up TUNES and EXTRA_Q by itself.

Compound metre: 6/8 tunes that contain three-quaver groups are written as two 3/4 bars per printed bar (quaver = beat); Good Christian
Men, whose 6/8 is all long-short pairs, is written as swung quavers in 4/4 (swing 2/3 gives back the printed long-short exactly).
Two rules of compose.py shape the data: a pickup bar is laid over the last bar of the section before, which must leave room for it, and
the chord under the last melody note is the tonic the piece comes home to."""
import re

# equal to the entries of the same name in tunes_carols.py and tunes_originals.py: library() lets the later file win
EXTRA_Q = {
    '7sus': ([5, 7, 10, 14], [0, 5, 7, 10], [0, 2, 4, 5, 7, 9, 10]),
    '7#11': ([4, 6, 10, 14], [0, 4, 7, 10], [0, 2, 4, 6, 7, 9, 10]),
}
_SHARP = 'C C# D D# E F F# G G# A A# B'.split()
_FLAT = 'C Db D Eb E F Gb G Ab A Bb B'.split()
_PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def _shift(sec, semis, names):
    """Transpose one (melody, chords) section by semis, spelling with names."""
    def num(l, a): return _PC[l] + (a == '#') - (a == 'b')
    def note(m): n = num(m[1], m[2]) + 12 * int(m[3]) + semis; return f'{names[n % 12]}{n // 12}:'
    def chord(m): return names[(num(m[1], m[2]) + semis) % 12] + m[3]
    return re.sub(r'([A-G])([#b]?)(\d):', note, sec[0]), re.sub(r'([A-G])([#b]?)(\S*)', chord, sec[1])


def _tune(name, by, key, semis, bpm, beats, form, lead, solo, pickup=False, more=None, **secs):
    names = _SHARP if key in ('G', 'D', 'A', 'E', 'B', 'Em', 'Bm', 'F#m') else _FLAT
    T = dict(name=name, by=by, key=key, bpm=bpm, beats=beats, form=form, lead=lead, solo=solo, **(more or {}))
    if pickup: T['pickup'] = True
    for k, s in secs.items(): T[k] = _shift(s, semis, names)
    return T


# melodies that come twice in a chorus, the second time over other chords
_BELLS = ("r:3 F4:1 | A4:1.5 G#4:.5 A4:1 A4:1 | Bb4:1.5 A4:.5 Bb4:1 Bb4:1 | C5:1 F5:1 E5:1 D5:1 | D5:1.5 C5:.5 C5:1 C5:1 | "
          "C5:1.5 Bb4:.5 A4:1 Bb4:1 | A4:1.5 G4:.5 F4:1 G4:1 | A4:1 Bb4:1 C5:1 D5:1 | ")
_REGENT = ("F4:1 D4:1 Bb4:1 F4:1 | D5:1.5 C5:.5 Bb4:1 F4:1 | G4:1 G4:1 F4:1 Bb4:1 | F4:1 Eb4:1 D4:2 | "
           "F4:1 D4:1 Bb4:1 F4:1 | D5:1.5 C5:.5 Bb4:1 A4:1 | Bb4:1 A4:1 G4:1 A4:.5 Bb4:.5 | A4:1 G4:1 F4:2 | "
           "C5:1.5 C5:.5 A4:1 F4:1 | D5:1.5 C5:.5 Bb4:1 G4:1 | Eb5:1 D5:1 C5:1 Bb4:1 | Bb4:1.5 A4:.5 Bb4:2")
_PAN = ("E4:1 E4:1 B4:1 B4:1 | A4:1 B4:1 G4:1 F#4:.5 G4:.5 | A4:1 F#4:1 B4:2 | G4:2 F#4:2 | "
        "F#4:1 G4:1 F#4:1 D#4:1 | E4:1 F#4:1 G4:2 | E4:.5 F#4:.5 G4:.5 A4:.5 B4:2 | A4:.5 B4:.5 A4:.5 G4:.5 F#4:2 | "
        "F#4:1 G4:1 F#4:1 D#4:1 | E4:1 F#4:1 G4:1 F#4:.5 G4:.5 | A4:1 G4:1 A4:1 B4:1 | F#4:2 E4:2")
_DULCI = ("r:3.5 F4:.5 | F4:.5 F4:.5 A4:.5 Bb4:.5 C5:.5 D5:.5 C5:.5 F4:.5 | F4:.5 F4:.5 A4:.5 Bb4:.5 C5:.5 D5:.5 C5:1 | "
          "C5:.5 D5:.5 C5:.5 Bb4:.5 A4:.5 A4:.5 F4:1 | G4:.5 G4:.5 A4:.5 G4:.5 F4:.5 G4:.5 A4:1 | "
          "C5:.5 D5:.5 C5:.5 Bb4:.5 A4:.5 A4:.5 F4:.5 F4:.5 | G4:.5 G4:.5 A4:.5 G4:.5 F4:.5 G4:.5 A4:1 | "
          "D4:.5 D4:.5 E4:.5 E4:.5 F4:1 C5:1 | A4:.5 A4:.5 G4:.5 G4:.5 F4:1 r:1")
_SUSSEX = ("r:2 D5:1 | D5:2 B4:1 | C5:2 D5:1 | B4:1 A4:1 G4:1 | A4:2 F#4:1 | G4:2 G4:1 | A4:1 B4:1 C5:1 | B4:2 A4:1 | G4:2 r:1")
_GO = ("r:4 | A4:2 A4:.5 G4:.5 F4:.5 D4:.5 | C4:1 F4:3 | G4:.5 G4:.5 F4:.5 G4:1 F4:.5 A4:.5 C5:.5 | D5:.5 C5:2.5 r:1 | "
       "A4:2 A4:.5 G4:.5 F4:.5 D4:.5 | C4:1 F4:2 G4:1 | A4:1 A4:1 G4:.5 F4:.5 G4:1 | F4:3 r:1")
_DAY = "r:3 C4:.5 C4:.5 | C4:1 F4:.5 F4:.5 F4:1 E4:.5 F4:.5 | G4:.5 A4:.5 Bb4:.5 G4:.5 "
_PEAR = "C5:1 D5:.5 Bb4:.5 A4:.5 F4:.5 G4:1 | "

TUNES = [
    # printed key C; light two-feel, a borrowed minor fourth and a back-door cadence under 'ho ho ho'
    _tune('Up on the House Top', 'Benjamin R. Hanby, 1864', 'Bb', -2, 96, 4, 'AB', ['vibes', 'guitar'], ['piano', 'guitar'],
          more=dict(intro='bass', end='vamp'),
          A=("G4:1 G4:.5 A4:.5 G4:1 E4:1 | C4:1 E4:1 G4:2 | A4:1 A4:1 G4:1 E4:1 | D4:1 G4:1 E4:2 | "
             "G4:1 G4:.5 A4:.5 G4:1 E4:.5 E4:.5 | C4:1 E4:1 G4:2 | A4:1 A4:.5 A4:.5 G4:.5 G4:.5 E4:1 | D4:1 G4:1 C4:2",
             "Cmaj7 | Am7 | Fmaj7 Em7 | G7sus Cmaj7 | Em7 A7b9 | Dm7 G7sus | Fmaj7 Fm6 | G7sus C6"),
          B=("F4:1 F4:1 A4:2 | G4:1 G4:.5 G4:.5 E4:2 | D4:1 D4:1 F4:2 | E4:1 G4:.5 G4:.5 C4:1 E4:1 | "
             "G4:1 G4:.5 A4:.5 G4:1 E4:1 | F4:1 G4:1 A4:2 | G4:1 G4:.5 A4:.5 G4:1 E4:.5 E4:.5 | D4:1 G4:1 C4:2",
             "Dm7 G7 | Cmaj7 Am7 | Fm6 Bb7 | Em7 Am7 | C6 C7 | F6 F#dim7 | Em7 A7 | G7sus C6")),

    # printed key A; a gentle bossa over a chromatic inner line
    _tune('Jolly Old Saint Nicholas', 'attributed to James R. Murray; School Chimes, 1874', 'D', 5, 92, 4, 'AB',
          ['guitar', 'piano'], ['vibes', 'piano'], more=dict(feel='bossa', intro='turn', end='tag'),
          A=("C#5:1 C#5:1 C#5:1 C#5:1 | B4:1 B4:1 B4:2 | A4:1 A4:1 A4:1 A4:1 | C#5:4 | "
             "F#4:1 F#4:1 F#4:1 F#4:1 | E4:1 E4:1 A4:2 | B4:1 A4:1 B4:1 C#5:1 | B4:4",
             "Amaj7 | G#m7b5 C#7b9 | F#m7 | Em6 A7 | Dmaj7 | C#m7 F#m7 | B7 | E7sus E7"),
          B=("C#5:1 C#5:1 C#5:1 C#5:1 | B4:1 B4:1 B4:2 | A4:1 A4:1 A4:1 A4:1 | C#5:4 | "
             "F#4:1 F#4:1 F#4:1 F#4:1 | E4:1 E4:1 A4:2 | B4:1 A4:1 B4:1 C#5:1 | A4:4",
             "Amaj7 | Dmaj7 Dm6 | F#m7 B7 | C#m7 A7 | Dmaj7 D#dim7 | C#m7 C7#11 | Bm7 E7 | A6")),

    # printed key F; the first, second and fifth days, so the whole tune is heard once and the list only as long as it is fun
    _tune('The Twelve Days of Christmas', 'traditional English; tune as printed by Frederic Austin, 1909', 'Ab', 3, 88, 4, 'ABC',
          ['piano', 'vibes'], ['guitar', 'piano'], pickup=True, more=dict(structure='days one, two and five', intro='turn', end='hold'),
          A=(_DAY + "A4:1.5 Bb4:.5 | " + _PEAR + "F4:2 r:2",
             "C7sus | F6 Dm7 | Gm7 C7 | Gm7 C7sus | F6 C7sus"),
          B=(_DAY + "A4:2 | C5:1 G4:.5 A4:.5 Bb4:1 A4:.5 Bb4:.5 | " + _PEAR + "F4:2 r:2",
             "C7sus | Dm7 Bbmaj7 | Gm7 Fmaj7 | Am7 Gm7 | Bbmaj7 C7 | F6 C7sus"),
          C=(_DAY + "A4:2 | C5:2 D5:1 B4:1 | C5:4 | r:4 | C5:.5 Bb4:.5 A4:.5 G4:.5 F4:2 | Bb4:1 D4:1 F4:2 | "
             "G4:.5 F4:.5 E4:.5 D4:.5 C4:1 A4:.5 Bb4:.5 | " + _PEAR + "F4:3 r:1 | r:4",
             "C7sus | Dm7 G7 | Gm7 C7 | Dm7 G7 | Am7 Abmaj7 | Gm7 C7sus | Bbmaj7 Bbm6 | Gm7 Eb7#11 | C7sus C7 | Am7 D7b9 Gm7 C7 | F6 | Gm7 C7sus")),

    # printed key F; slow gospel in twelve-eight time, church cadences, refrain - verse - refrain
    _tune('Go Tell It on the Mountain', 'African American spiritual; in print by 1909 (John W. Work)', 'F', 0, 69, 4, 'ABC',
          ['piano', 'guitar'], ['vibes'], pickup=True, more=dict(swing=.667, structure='refrain, verse, refrain', intro='quote', end='tag'),
          A=(_GO, "C7 | F6 F7 | Bb6 Bdim7 | Gm7 C7 | Am7 D7 | Gm7 C7 | F6 Dm7 | G7 C7sus | F6 Bb7"),
          B=("r:3 F4:1 | A4:1 C5:1 C5:1 D5:1 | C5:2 A4:1 F4:1 | G4:1 G4:1 F4:1 G4:1 | A4:3 F4:1 | "
             "A4:1 C5:1 C5:1 D5:1 | C5:2 A4:1 F4:1 | G4:1 G4:1 F4:1 D4:.5 C4:.5 | F4:3 r:1",
             "Bb7 | Dm7 Gm7 | Am7 Dm7 | Gm7 C7sus | F6 F7 | Bbmaj7 Gm7 | Fmaj7 Dm7 | Gm7 C7sus | F6 C7sus"),
          C=(_GO, "C7 | Fmaj7 Ebmaj7 | Dm7 Bb7 | Bbmaj7 C7 | Fmaj7 F7 | Bbmaj7 Bbm6 | F6 Dm7 | Gm7 C7sus | F6 C7sus")),

    # printed key Eb or D, entered in F; a slow ballad, two stanzas with different inner voices
    _tune('I Heard the Bells on Christmas Day', 'John Baptiste Calkin (tune "Waltham"), 1872', 'Db', -4, 60, 4, 'AB',
          ['piano', 'guitar'], ['vibes'], pickup=True, more=dict(intro='pedal', end='hold'),
          A=(_BELLS + "E4:1.5 G4:.5 F4:1 r:1",
             "C7sus | Fmaj7 F#dim7 | Gm7 C7 | F6 Bbmaj7 | Am7 D7 | Gm7 Em7b5 | Dm7 G7 | Gm7 Dm7 | C7 F6"),
          B=(_BELLS + "E4:1.5 G4:.5 F4:2 | r:4",
             "F6 | Dm7 F7 | Bb6 Bbm6 | F6 G7 | Gm7 C7 | Am7 Edim7 | Dm7 Bbm6 | Gm7 Am7 | C7 F6 | Gm7 C7sus")),

    # printed key Bb; the second time through starts on the fourth and leans on the minor subdominant
    _tune('Angels from the Realms of Glory', 'Henry T. Smart (tune "Regent Square"), 1867', 'E', -6, 84, 4, 'AB',
          ['vibes', 'piano'], ['guitar', 'piano'], more=dict(intro='quote', end='tag'),
          A=(_REGENT, "Bb6 Gm7 | Gm7 Ebmaj7 | Cm7 F7sus | F7 Bb6 | Gm7 Bb7 | Ebmaj7 Em7b5 | Gm7 C7 | C7 F7sus | "
                      "Ebmaj7 Dm7 | Cm7 Edim7 | Cm7 F7sus | F7sus Bb6"),
          B=(_REGENT, "Ebmaj7 Cm7 | Bb6 Bb7 | Ebmaj7 Ebm6 | F7sus G7 | Cm7 F7sus | Bb6 Gm7 | Em7b5 C7 | C7 F7 | "
                      "Am7b5 Dm7 | Gm7 Ebmaj7 | Cm7 F7sus | F7sus Bb6")),

    # entered in F; one 6/8 bar of the old book is two bars here
    _tune('Joseph Dearest, Joseph Mine', 'German lullaby carol, 14th c. (Resonet in laudibus); tune as printed by Johann Walther, 1544', 'A', 4, 88, 3, 'AB',
          ['guitar', 'vibes'], ['piano', 'vibes'], more=dict(intro='pedal', end='vamp'),
          A=("C5:2 A4:1 | F4:2 A4:1 | C5:2 D5:1 | C5:3 | C5:2 A4:1 | F4:2 A4:1 | C5:2 D5:1 | C5:3 | Bb4:2 Bb4:1 | Bb4:2 C5:1 | "
             "Bb4:2 A4:1 | G4:2 A4:1 | C5:2 A4:1 | F4:2 A4:1 | G4:2 F4:1 | G4:2 A4:1 | F4:2 E4:1 | F4:3",
             "Fmaj7 | Dm7 | Bbmaj7 | Am7 | Am7 | Bbmaj7 | Gm7 | F7 | Bb6 | Bbm6 | Gm7 | C7 | Am7 | Dm7 | Gm7 | C7sus | Gm7 C7 | F6"),
          B=("C5:3 | A4:3 | C5:3 | A4:3 | F4:2 G4:1 | A4:2 Bb4:1 | A4:2 G4:1 | A4:3 | "
             "F4:2 G4:1 | A4:2 Bb4:1 | A4:2 G4:1 | A4:2 A4:1 | F4:2 E4:1 | F4:3",
             "Fmaj7 | Em7b5 | Dm7 | F7 | Bb6 | C7 | Am7 | D7 | Gm7 | Eb7#11 | Am7 | Dm7 | Gm7 C7 | F6")),

    # printed key E minor or G minor; even quavers, a small drum of a tune
    _tune('Pat-a-Pan', 'Burgundian carol; Bernard de La Monnoye, Noei borguignon, 1701-1720', 'Cm', -4, 92, 4, 'AB',
          ['guitar', 'piano'], ['vibes', 'guitar'], more=dict(swing=.5, intro='pedal', end='vamp'),
          A=(_PAN, "Em7 A7 | D7 Cmaj7 | F#m7b5 Em7 | Cmaj7 B7 | Cmaj7 B7 | Em6 Cmaj7 | Am7 D7 | Gmaj7 D7 | C7#11 B7 | Em7 A7 | Cmaj7 F#m7b5 | B7 Em6"),
          B=(_PAN, "Cmaj7 Em7 | Am7 Em7 | D7 Gmaj7 | Am7 B7 | C7#11 B7 | Cmaj7 Em7 | Am7 D7 | Gmaj7 F#m7b5 | Cmaj7 B7 | Cmaj7 C#m7b5 | "
                   "Cmaj7 F#m7b5 | B7 Em6")),

    # printed key F in 6/8; two printed bars are one bar here, the swung pair being the printed crotchet and quaver
    _tune('Good Christian Men, Rejoice', 'German, 14th c. (tune "In dulci jubilo"); in print by the 1530s', 'Eb', -2, 66, 4, 'AB',
          ['vibes', 'guitar'], ['piano', 'guitar'], pickup=True, more=dict(swing=.667, intro='turn', end='tag'),
          A=(_DULCI, "C7sus | F6 Dm7 | Bbmaj7 C7sus | Am7 Dm7 | Gm7 C7sus | Bbmaj7 Bbm6 | Gm7 Dm7 | Bbmaj7 Dm7 | Gm7 C7 F6 C7sus"),
          B=(_DULCI, "C7sus | Dm7 Am7 | Gm7 C7 | Fmaj7 Dm7 | G7 C7sus | Ebmaj7 Dm7 | Gm7 C7sus | G7 Bbm6 | Gm7 C7 F6 C7sus")),

    # printed key G in 6/8 or 6/4; half a printed bar is one bar here
    _tune('Sussex Carol', 'English traditional; collected by Ralph Vaughan Williams in Sussex, 1904, published 1919', 'G', 0, 104, 3, 'ABC',
          ['piano', 'guitar'], ['vibes', 'piano'], pickup=True, more=dict(intro='bass', end='tag'),
          A=(_SUSSEX, "D7sus | Gmaj7 | Am7 | Em7 | D7 | Em7 | Am7 | Am7 D7 | Cmaj7 D7sus"),
          B=(_SUSSEX, "D7sus | Em7 | F#m7b5 | Em7 A7 | D7 | Cmaj7 | Am7 | Am7 D7 | G6"),
          C=("r:3 | A4:3 | A4:2 G4:1 | A4:1 B4:1 C5:1 | D5:1 C5:1 B4:1 | A4:3 | r:3 | D5:3 | E5:3 | D5:3 | C5:2 B4:1 | A4:1 G4:1 A4:1 | G4:2 r:1",
             "G6 | Am7 | Cmaj7 | D7sus | Am7 | F#m7b5 | B7 | Em7 | Cmaj7 | Gmaj7 | Am7 | Cm6 D7sus | G6 D7sus")),

    # printed key C in 6/8; one printed bar is two bars here
    _tune('Over the River and Through the Wood', 'traditional American, 19th c., to Lydia Maria Child\'s poem of 1844', 'Eb', 3, 104, 3, 'AB',
          ['vibes', 'piano'], ['guitar', 'piano'], more=dict(intro='turn', end='vamp'),
          A=("G4:1 G4:1 G4:1 | G4:1 E4:1 F4:1 | G4:2 G4:1 | G4:2 G4:1 | C5:1 C5:1 C5:1 | B4:2 A4:1 | G4:3 | r:2 G4:1 | "
             "F4:1 F4:1 F4:1 | F4:2 F4:1 | E4:1 E4:1 E4:1 | E4:1 E4:1 E4:1 | D4:2 D4:1 | D4:2 D4:1 | D4:3 | G4:3",
             "C6 | Dm7 | Em7 | A7 | Dm7 | G7 | Cmaj7 | C7 | F6 | Fm6 | Em7 | A7b9 | D7 | Dm7 | G7sus | G7"),
          B=("G4:1 G4:1 G4:1 | G4:1 E4:1 F4:1 | G4:2 G4:1 | G4:2 G4:1 | C5:2 C5:1 | B4:2 A4:1 | G4:3 | r:2 G4:1 | "
             "C5:2 C5:1 | B4:2 A4:1 | G4:2 E4:1 | C4:2 D4:1 | E4:1 E4:1 F4:1 | E4:2 D4:1 | C4:3 | r:3",
             "Em7 | Bbmaj7 | Dm7 | G7 | Am7 | Em7 | Cmaj7 | C7 | Fmaj7 | F#m7b5 | Em7 | Am7 | Dm7 | G7 | C6 | Dm7 G7")),

    # the first strain (after the introduction), printed in A; entered in G
    _tune('Les Patineurs (The Skaters\' Waltz)', 'Emile Waldteufel, op. 183, 1882 (first waltz)', 'C', 5, 108, 3, 'AB',
          ['piano', 'vibes'], ['guitar', 'vibes'], more=dict(intro='quote', end='hold'),
          A=("B3:3 | D4:2 E4:1 | E4:3 | r:3 | C4:3 | E4:2 F#4:1 | F#4:3 | r:3 | A4:3 | G4:2 B3:1 | D4:3 | C4:2 B3:1 | "
             "B3:3 | A3:3 | G3:1 E4:1 D4:1 | C4:1 B3:1 A3:1",
             "Gmaj7 | Em7 | Am7 | A7 | Am7 | D7 | Gmaj7 | E7 | Am7 | Cm6 | Bm7 | Am7 | E7 | Am7 D7 | G6 | Am7 D7"),
          B=("B3:3 | D4:2 E4:1 | E4:3 | r:3 | C4:3 | E4:2 F#4:1 | F#4:3 | r:3 | A4:3 | G4:2 B3:1 | D4:3 | C4:2 B3:1 | "
             "B3:3 | A3:3 | G3:3 | r:3",
             "Gmaj7 | Bm7 | Cmaj7 | C#dim7 | Am7 | D7 | Gmaj7 | G7 | Cmaj7 | Cm6 | Bm7 | F#m7b5 | Em7 A7 | D7sus | G6 | Am7 D7")),
]

# Held back by the proofreader: the line 'It stings the toes and bites the nose' could not be confirmed, and it is a Thanksgiving
# song. Delete these two lines to play it again.
HELD = [t for t in TUNES if t['name'].startswith('Over the River')]
TUNES = [t for t in TUNES if t not in HELD]
