"""Original monochrome navigation symbols. Rebuild with python -m fc_tools.symbols."""
from math import ceil, cos, hypot, pi, sin
from fc_tools.art import ART_DIR, _tga

OUT = ART_DIR / "Symbols"


class Pen:
    """Round-cap strokes on a 24-unit icon grid or a full-size illustration."""
    def __init__(self, size=32, units=24, stroke=1.8):
        self.size, self.scale, self.stroke = size, size / units, stroke
        self.alpha = bytearray(size * size)

    def line(self, *coords, width=None, opacity=1):
        pts = [p * self.scale for p in coords]
        r = (width or self.stroke) * self.scale / 2
        for i in range(0, len(pts) - 2, 2):
            x, y, x2, y2 = pts[i:i+4]
            u, v = x2 - x, y2 - y
            denom = u*u + v*v or 1
            for j in range(max(0, int(min(y, y2) - r - 1)), min(self.size, ceil(max(y, y2) + r + 1))):
                for k in range(max(0, int(min(x, x2) - r - 1)), min(self.size, ceil(max(x, x2) + r + 1))):
                    a, b = k + .5 - x, j + .5 - y
                    t = min(1, max(0, (a*u + b*v) / denom))
                    coverage = min(1, max(0, r + .5 - hypot(a-u*t, b-v*t)))
                    index = j * self.size + k
                    self.alpha[index] = max(self.alpha[index], round(255 * coverage * opacity))

    def arc(self, x, y, r, start=0, end=360, **kw):
        n = max(12, ceil(r * (end-start)/80))
        coords = []
        for i in range(n+1):
            a = (start + i*(end-start)/n) * pi / 180
            coords.extend((x+r*cos(a), y+r*sin(a)))
        self.line(*coords, **kw)

    def file(self):
        return _tga(self.size, self.size, lambda x, y: (255, 255, 255, self.alpha[y*self.size+x]))


def rose():
    p = Pen(256, 256, 2)
    for radius, weight, opacity in [(21, 2, 1), (26, 1.5, .7), (81, 1.5, .4),
                                    (88, 2, .9), (104, 1.4, .45), (109, 2.5, .85)]:
        p.arc(128,128,radius,width=weight,opacity=opacity)
    for i in range(96):
        a = i * pi / 48
        def pt(r, d=0):
            return (128+r*cos(a)-d*sin(a), 128+r*sin(a)+d*cos(a))
        p.line(*pt(102), *pt(91 if i%4==0 else 97), width=2 if i%4==0 else 1.4, opacity=.8)
        if i%12 == 0:
            end = 123 if i%24 == 0 else 76
            p.line(*pt(27), *pt(35,-11), *pt(end), *pt(35,11), *pt(27), width=2.5)
            p.line(*pt(28), *pt(end), width=1.6)
            for j in range(9):
                p.line(*pt(35,j), *pt(end-8), width=1.5, opacity=.8)
        if i%12 == 6:
            p.line(*pt(37), *pt(48,-4), *pt(58), *pt(48,4), *pt(37), width=1.5, opacity=.65)
    p.line(128,113,138,128,128,143,118,128,128,113,width=3)
    return p.file()


def images():
    out = {"rose": rose()}
    def icon(name, *paths, arcs=()):
        p = Pen()
        for pts in paths:
            p.line(*pts)
        for arc in arcs:
            p.arc(*arc)
        out[name] = p.file()
    icon("book", (12,8,7,5,2,5,2,18,7,18,12,21,17,18,22,18,22,5,17,5,12,8,12,21),
         (5,9,8,10), (5,13,8,14), (19,9,16,10), (19,13,16,14))
    icon("home", (2,11,12,3,22,11), (5,10,5,21,10,21,10,15,14,15,14,21,19,21,19,10))
    icon("crafting", (3,6,13,3,21,6,21,10,16,11,14,15,7,15,6,11,2,9,2,6,3,6),
         (3,7,11,9,21,6),(11,9,11,14),(8,15,6,19,5,19,5,21,17,21,17,19,16,19,14,15))
    icon("professions", (8,3,16,3),(10,4,10,10,4,19,5,21,19,21,20,19,14,10,14,4),(8,14,16,14))
    icon("dungeons", (3,21,3,10,6,5,12,2,18,5,21,10,21,21,16,21,16,12,15,10,12,8,9,10,8,12,8,21,3,21),
         (3,15,8,15),(16,15,21,15),(5,7,9,10),(19,7,15,10),(12,3,12,8))
    icon("farms", (12,22,9,14,2,12,10,9,12,2,15,10,22,12,14,15,12,22),arcs=((12,12,8.4),))
    icon("favourites",(12,2,15.1,8.4,22,9.2,17,14.2,18.3,21,12,17.6,5.7,21,7,14.2,2,9.2,8.9,8.4,12,2))
    icon("recent",(12,7,12,12,16,14.5),(2,4,2,9,7,9),arcs=((12,12,9,-155,155),))
    icon("settings",(3,6,7,6),(12,6,21,6),(3,18,12,18),(17,18,21,18),
         arcs=((9.5,6,2.5),(14.5,18,2.5)))
    icon("search",(15.8,15.8,21,21),arcs=((10.5,10.5,7.4),))
    icon("close",(6,6,18,18),(18,6,6,18))
    icon("arrow",(5,12,19,12),(13,6,19,12,13,18))
    icon("item",(3,7,12,2,21,7,21,17,12,22,3,17,3,7,12,12,21,7),(12,12,12,22),(7.5,4.5,16.5,9.5))
    icon("zone",(2,6,9,3,15,6,22,3,22,18,15,21,9,18,2,21,2,6),(9,3,9,18),(15,6,15,21))
    icon("npc",(3,21,4,17,8,14,16,14,20,17,21,21),arcs=((12,7,4),))
    icon("recipe",(6,3,19,3,19,16,21,16,21,18,19,21,7,21,5,19,5,5,6,3),
         (19,16,10,16,10,18,8,21),(9,8,15,8),(9,12,13,12))
    icon("pin",(12,22,4.5,13), (12,22,19.5,13),arcs=((12,9,8.4,152,388),(12,9,2.7)))
    icon("gold",(3,7,3,16,5,19,12,21,19,19,21,16,21,7),
         (3,7,6,4,12,3,18,4,21,7,18,10,12,11,6,10,3,7),(3,12,6,15,12,16,18,15,21,12))
    return out


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    for name, data in images().items():
        (OUT / f"{name}.tga").write_bytes(data)
