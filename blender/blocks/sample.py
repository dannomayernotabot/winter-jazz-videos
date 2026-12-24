"""Reference examples: two finished buildings built with the facade kit."""
from facade import *
def b818(col, z):
    """818 Lincoln, Schaffnit Building (1909): rock-faced sandstone, timber folding front. Now Besame."""
    f = F(col, -1, 547.5, 555.2, 13.1, z, '818'); w, h = f.w, 6.6; f.shell(h, 33, 'red')
    f.wall('sand', 0, w, 0, h, [(.62, w - .62, 0, 4.45)]); f.cope('stonetrim', [(0, h), (w, h)], .12)
    f.box(.62, w - .62, -.3, .03, 4.3, 4.62, (.42, .1, .06)); wood = (.46, .22, .07)
    f.store(.62, w - .62, 4.3, [1.6, 1.6, 1.6, -1.6], wood, wood, 'bar', bz=.3, tz=1.35, mull=.8, door=wood)
    f.board(w / 2, 5.25, 3.1, .85, (.05, .09, .1), 'oval', edge=(.6, .42, .18)); f.text(w / 2, 5.25, 'Besame', .62, 'lob', (1, .78, .42), y=.07)
    for u in (1.9, w / 2, w - 1.9): f.goose(u, 5.95)
    f.done()
def b827(col, z):
    """827 Lincoln, Skee Inn Cafe (1911): red brick with heavy corbelling and projecting end piers. Now Karen Kane at 8th Street West."""
    f = F(col, 1, 531.7, 539.7, 16.0, z, '827'); w, h = f.w, 6.35; f.shell(h, 29, 'red')
    f.wall('orange', 0, w, 0, h, [(.55, w - .55, 0, 3.75)]); [f.box(a, b, -.3, .1, 0, h + .35, 'orange', 0) for a, b in ((0, .5), (w - .5, w))]; [f.box(a - .06, b + .06, -.36, .17, h + .35, h + .5, 'stonetrim') for a, b in ((0, .5), (w - .5, w))]
    f.box(.5, w - .5, -.1, .05, 3.75, 4.3, 'cream'); f.box(.5, w - .5, -.1, .1, 4.3, 4.55, (.36, .22, .12)); [f.box(u - .06, u + .06, .1, .14, 4.37, 4.49, (.2, .1, .05)) for k in range(4) for u in (1.0 + k * (w - 2.3) / 3, 1.3 + k * (w - 2.3) / 3)]
    f.dent('orange', .5, w - .5, 5.62, 5.9, out=.09, step=.21); f.box(.5, w - .5, -.1, .11, 5.9, 6.0, 'orange'); f.dent('orange', .5, w - .5, 5.05, 5.17, out=.06, step=.42); f.box(.5, w - .5, -.1, .05, 4.95, 5.03, 'orange'); f.cope('stonetrim', [(.5, h), (w - .5, h)], .1)
    f.store(.55, w - .55, 3.75, [2.5, -1.7, 2.5], (.62, .56, .44), 'orange', 'clothes', bz=.6, tz=.65, door=(.42, .16, .05), mull=2.6)
    for u in (1.7, w / 2, w - 1.7): f.goose(u, 6.25)
    f.text(2.1, 2.75, '8th Street West', .26, 'serif', (.95, .93, .88), y=-.02); f.done()
BUILDINGS = {'818': b818, '827': b827}
