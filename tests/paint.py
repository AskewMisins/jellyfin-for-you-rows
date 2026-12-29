"""Posters as if somebody drew them in a paint program in two minutes. Always the same drawing for the same film."""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BLACK, WHITE, RED, SKIN = "#151515", "#ffffff", "#e02b2b", "#ffd2a6"
W, H = 600, 900


class Paint:
    """A canvas with a shaky hand."""

    def __init__(self, name: str, background: str, width: int = W, height: int = H):
        self.image = Image.new("RGB", (width, height), background)
        self.draw = ImageDraw.Draw(self.image)
        self.hand = random.Random(name)

    def line(self, points, colour=BLACK, brush=9):
        """A line through the points that trembles a little."""
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 14))
            last = None
            for i in range(steps + 1):
                x = x1 + (x2 - x1) * i / steps + self.hand.uniform(-2.6, 2.6)
                y = y1 + (y2 - y1) * i / steps + self.hand.uniform(-2.6, 2.6)
                if last:
                    self.draw.line((*last, x, y), fill=colour, width=brush)
                self.draw.ellipse((x - brush / 2, y - brush / 2, x + brush / 2, y + brush / 2), fill=colour)
                last = (x, y)

    def shape(self, points, fill=None, colour=BLACK, brush=9):
        """A closed shape. The colour doesn't quite stay inside the lines."""
        if fill:
            self.draw.polygon([(x + self.hand.uniform(-7, 7), y + self.hand.uniform(-7, 7)) for x, y in points], fill=fill)
        self.line([*points, points[0]], colour, brush)

    def round(self, x, y, r, fill=None, colour=BLACK, brush=9, flat=1.0):
        turn = self.hand.uniform(0, 6)
        self.shape([(x + r * math.cos(turn + a / 3), y + r * flat * math.sin(turn + a / 3)) for a in range(19)], fill, colour, brush)

    def box(self, x, y, w, h, fill=None, colour=BLACK, brush=9):
        self.shape([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], fill, colour, brush)

    def scribble(self, x, y, w, h, colour, brush=12):
        """Colouring in, in a hurry."""
        rows = int(h / 20)
        self.line([(x + (w if i % 2 else 0) + self.hand.uniform(-12, 12), y + i * h / max(1, rows)) for i in range(rows + 1)], colour, brush)

    # ---- people -------------------------------------------------------------------------------------------------

    def person(self, x, y, size=1.0, shirt="#3b6fd4", pose="stand", hair="#4a2c17", mood="smile"):
        """x, y is where the feet are."""
        s = size
        arms, legs = {
            "stand": ([(-62, -150), (62, -150)], [(-32, 0), (32, 0)]),
            "jump": ([(-70, -300), (78, -318)], [(-72, -28), (66, -6)]),
            "run": ([(-74, -178), (70, -226)], [(-84, -20), (70, -8)]),
            "shrug": ([(-84, -236), (84, -236)], [(-30, 0), (30, 0)]),
            "point": ([(-52, -150), (108, -252)], [(-32, 0), (36, 0)]),
            "sneak": ([(60, -190), (84, -170)], [(-58, 0), (30, 0)]),
        }[pose]
        neck, hip = (x, y - 236 * s), (x, y - 110 * s)
        for dx, dy in legs:
            foot = (x + dx * s, y + dy * s)
            self.line([hip, foot, (foot[0] + 20 * s, foot[1])], BLACK, int(10 * s) + 2)
        self.shape([(x - 34 * s, neck[1]), (x + 34 * s, neck[1]), (x + 38 * s, hip[1]), (x - 38 * s, hip[1])], shirt, BLACK, int(7 * s) + 2)
        for dx, dy in arms:
            hand = (x + dx * s, y + dy * s)
            self.line([(x + (30 if dx > 0 else -30) * s, neck[1] + 12 * s), hand], BLACK, int(9 * s) + 2)
            self.round(*hand, 11 * s, SKIN, brush=4)
        hx, hy, r = x, neck[1] - 52 * s, 50 * s
        self.round(hx, hy, r, SKIN, brush=int(7 * s) + 1)
        for i in range(-3, 4):
            self.line([(hx + i * 14 * s, hy - r * 0.8), (hx + i * 17 * s + self.hand.uniform(-8, 8), hy - r * 1.35)], hair, int(8 * s) + 2)
        for side, big in ((-1, 7), (1, 9)):
            ex = hx + side * 17 * s
            self.draw.ellipse((ex - big * s, hy - 14 * s, ex + big * s, hy - 14 * s + big * 2 * s), fill=BLACK)
        if mood == "smile":
            self.line([(hx - 20 * s, hy + 14 * s), (hx, hy + 27 * s), (hx + 22 * s, hy + 12 * s)], RED, int(5 * s) + 1)
        elif mood == "scared":
            self.round(hx, hy + 22 * s, 11 * s, "#5b1010", brush=4)
        else:
            self.line([(hx - 18 * s, hy + 22 * s), (hx + 18 * s, hy + 20 * s)], BLACK, int(5 * s) + 1)

    # ---- things -------------------------------------------------------------------------------------------------

    def thing(self, what, x, y, s=1.0, colour=None):
        getattr(self, "_" + what)(x, y, s, colour)

    def _planet(self, x, y, s, c):
        self.round(x, y, 95 * s, c or "#e08a3c")
        self.round(x, y + 6 * s, 160 * s, None, BLACK, 7, flat=0.24)

    def _moon(self, x, y, s, c):
        self.round(x, y, 100 * s, c or "#f1ecc9")
        for dx, dy, r in ((-34, -22, 18), (30, 24, 25), (24, -42, 11)):
            self.round(x + dx * s, y + dy * s, r * s, "#cfc9a0", brush=5)

    def _stars(self, x, y, s, c):
        for _ in range(int(18 * s)):
            a, b, r = self.hand.uniform(20, W - 20), self.hand.uniform(20, 520), self.hand.uniform(5, 13)
            self.line([(a - r, b), (a + r, b)], c or "#ffe45c", 4)
            self.line([(a, b - r), (a, b + r)], c or "#ffe45c", 4)

    def _rocket(self, x, y, s, c):
        self.shape([(x - 44 * s, y), (x - 44 * s, y - 170 * s), (x, y - 260 * s), (x + 44 * s, y - 170 * s), (x + 44 * s, y)], c or "#e9e9e9")
        self.round(x, y - 150 * s, 22 * s, "#7fd0ff", brush=6)
        for side in (-1, 1):
            self.shape([(x + side * 44 * s, y - 70 * s), (x + side * 92 * s, y + 14 * s), (x + side * 44 * s, y)], RED)
        self.shape([(x - 32 * s, y + 6), (x - 14 * s, y + 92 * s), (x, y + 44 * s), (x + 16 * s, y + 100 * s), (x + 32 * s, y + 6)], "#ffb327", "#e0501f")

    def _robot(self, x, y, s, c):
        self.box(x - 66 * s, y - 210 * s, 132 * s, 140 * s, c or "#aab4bd")
        self.box(x - 50 * s, y - 312 * s, 100 * s, 86 * s, c or "#aab4bd")
        self.line([(x, y - 314 * s), (x, y - 356 * s)])
        self.round(x, y - 364 * s, 12 * s, RED, brush=5)
        for side in (-1, 1):
            self.round(x + side * 22 * s, y - 276 * s, 13 * s, "#ffe45c", brush=6)
            self.line([(x + side * 66 * s, y - 180 * s), (x + side * 128 * s, y - 214 * s)])
            self.line([(x + side * 30 * s, y - 70 * s), (x + side * 34 * s, y), (x + side * 60 * s, y)], brush=12)
        self.line([(x - 24 * s, y - 246 * s), (x - 8 * s, y - 238 * s), (x + 8 * s, y - 248 * s), (x + 24 * s, y - 238 * s)], brush=5)

    def _cactus(self, x, y, s, c):
        self.shape([(x - 24 * s, y), (x - 24 * s, y - 200 * s), (x + 24 * s, y - 200 * s), (x + 24 * s, y)], c or "#3f9a4a")
        for side, up in ((-1, 120), (1, 150)):
            self.line([(x + side * 24 * s, y - (up - 40) * s), (x + side * 70 * s, y - (up - 40) * s), (x + side * 70 * s, y - (up + 30) * s)], "#3f9a4a", int(26 * s))

    def _safe(self, x, y, s, c):
        self.box(x - 115 * s, y - 210 * s, 230 * s, 210 * s, c or "#7c8791")
        self.box(x - 86 * s, y - 182 * s, 172 * s, 154 * s, "#98a4ae")
        self.round(x, y - 105 * s, 36 * s, "#ffe45c")
        self.line([(x - 50 * s, y - 105 * s), (x + 50 * s, y - 105 * s)], brush=6)

    def _bag(self, x, y, s, c):
        self.round(x, y - 62 * s, 66 * s, c or "#c49a5a")
        self.line([(x - 26 * s, y - 124 * s), (x, y - 142 * s), (x + 26 * s, y - 124 * s)])
        self.line([(x + 18 * s, y - 88 * s), (x - 16 * s, y - 76 * s), (x + 18 * s, y - 54 * s), (x - 18 * s, y - 40 * s)], "#1d6b2c", 7)
        self.line([(x, y - 100 * s), (x, y - 28 * s)], "#1d6b2c", 6)

    def _hoop(self, x, y, s, c):
        self.line([(x + 80 * s, y - 60 * s), (x + 80 * s, y + 620 * s)], "#555555", 16)
        self.box(x - 80 * s, y - 150 * s, 170 * s, 130 * s, WHITE)
        self.round(x - 10 * s, y + 6 * s, 62 * s, None, "#ff5a1f", 11, flat=0.3)
        for i in range(-3, 4):
            self.line([(x - 10 * s + i * 19 * s, y + 14 * s), (x - 10 * s + i * 11 * s, y + 92 * s)], "#dddddd", 4)

    def _ball(self, x, y, s, c):
        self.round(x, y, 42 * s, c or "#f07f26", brush=7)
        self.line([(x - 40 * s, y), (x + 40 * s, y)], brush=5)
        self.line([(x, y - 40 * s), (x, y + 40 * s)], brush=5)

    def _train(self, x, y, s, c):
        self.box(x - 160 * s, y - 130 * s, 210 * s, 90 * s, c or "#c23b2e")
        self.box(x + 50 * s, y - 200 * s, 100 * s, 160 * s, c or "#c23b2e")
        self.box(x + 72 * s, y - 180 * s, 54 * s, 54 * s, "#bfe6ff", brush=6)
        self.box(x - 134 * s, y - 180 * s, 34 * s, 50 * s, BLACK)
        for i, r in ((-110, 34), (-20, 34), (96, 42)):
            self.round(x + i * s, y - 26 * s, r * s, "#8c8c8c")
        for i in range(3):
            self.round(x + (-100 + i * 62) * s, y - (225 + i * 42) * s, (26 + 10 * i) * s, "#f4f4f4", "#9a9a9a", 6)

    def _house(self, x, y, s, c):
        self.box(x - 105 * s, y - 180 * s, 210 * s, 180 * s, c or "#d9b27c")
        self.shape([(x - 132 * s, y - 176 * s), (x, y - 300 * s), (x + 132 * s, y - 176 * s)], "#a2402f")
        self.box(x - 28 * s, y - 92 * s, 56 * s, 92 * s, "#5d3a1e")
        for side in (-1, 1):
            self.box(x + side * 66 * s - 20 * s, y - 150 * s, 40 * s, 40 * s, "#ffe45c", brush=6)

    def _ghost(self, x, y, s, c):
        self.shape([(x - 66 * s, y), (x - 62 * s, y - 130 * s), (x - 30 * s, y - 186 * s), (x + 30 * s, y - 186 * s), (x + 62 * s, y - 130 * s), (x + 66 * s, y),
                    (x + 34 * s, y - 28 * s), (x, y), (x - 34 * s, y - 28 * s)], c or WHITE)
        for side in (-1, 1):
            self.round(x + side * 24 * s, y - 124 * s, 11 * s, BLACK, brush=4)
        self.round(x, y - 82 * s, 16 * s, BLACK, brush=4, flat=1.4)

    def _tree(self, x, y, s, c):
        self.box(x - 20 * s, y - 120 * s, 40 * s, 120 * s, "#7a4f2a")
        for dx, dy, r in ((-46, -160, 62), (46, -166, 62), (0, -226, 72)):
            self.round(x + dx * s, y + dy * s, r * s, c or "#4fae4b")

    def _heart(self, x, y, s, c):
        self.shape([(x, y + 60 * s), (x - 66 * s, y - 8 * s), (x - 52 * s, y - 54 * s), (x - 18 * s, y - 56 * s), (x, y - 26 * s),
                    (x + 20 * s, y - 56 * s), (x + 54 * s, y - 52 * s), (x + 66 * s, y - 6 * s)], c or RED)

    def _umbrella(self, x, y, s, c):
        self.shape([(x - 130 * s, y), (x - 100 * s, y - 76 * s), (x, y - 118 * s), (x + 100 * s, y - 76 * s), (x + 130 * s, y), (x + 64 * s, y - 20 * s), (x, y), (x - 64 * s, y - 20 * s)], c or "#e75a9b")
        self.line([(x, y), (x, y + 150 * s), (x + 26 * s, y + 166 * s), (x + 40 * s, y + 146 * s)])

    def _boat(self, x, y, s, c):
        self.shape([(x - 140 * s, y - 60 * s), (x + 140 * s, y - 60 * s), (x + 92 * s, y), (x - 92 * s, y)], c or "#8a5a2b")
        self.line([(x, y - 60 * s), (x, y - 270 * s)], brush=11)
        self.shape([(x + 10 * s, y - 262 * s), (x + 120 * s, y - 92 * s), (x + 10 * s, y - 92 * s)], WHITE)

    def _sub(self, x, y, s, c):
        self.round(x, y, 150 * s, c or "#f2c530", flat=0.52)
        self.box(x - 30 * s, y - 126 * s, 60 * s, 54 * s, c or "#f2c530")
        self.line([(x, y - 126 * s), (x, y - 176 * s), (x + 36 * s, y - 176 * s)])
        for dx in (-76, 0, 76):
            self.round(x + dx * s, y, 24 * s, "#bfe6ff", brush=7)

    def _dragon(self, x, y, s, c):
        c = c or "#58b85a"
        self.shape([(x + 90 * s, y - 40 * s), (x + 210 * s, y - 24 * s), (x + 100 * s, y - 4 * s)], c)
        self.round(x, y - 70 * s, 118 * s, c, flat=0.6)
        self.shape([(x - 20 * s, y - 130 * s), (x + 34 * s, y - 250 * s), (x + 84 * s, y - 120 * s)], "#f3a43b")
        self.round(x - 128 * s, y - 128 * s, 62 * s, c)
        self.line([(x - 156 * s, y - 136 * s), (x - 134 * s, y - 128 * s)], brush=6)
        self.line([(x - 110 * s, y - 128 * s), (x - 90 * s, y - 136 * s)], brush=6)
        self._letters("Z z z", x - 150 * s, y - 280 * s, int(58 * s), BLACK)

    def _pancake(self, x, y, s, c):
        for i in range(4):
            self.round(x, y - i * 30 * s, 118 * s, "#e2a656", "#8a5a1e", 8, flat=0.3)
        self.box(x - 26 * s, y - 128 * s, 50 * s, 32 * s, "#fff27a", brush=6)

    def _bee(self, x, y, s, c):
        for side in (-1, 1):
            self.round(x + side * 22 * s, y - 56 * s, 36 * s, "#dff3ff", brush=6)
        self.round(x, y, 62 * s, "#ffd22e", flat=0.7)
        for dx in (-22, 6, 32):
            self.line([(x + dx * s, y - 36 * s), (x + dx * s, y + 36 * s)], brush=int(13 * s))
        self.round(x - 74 * s, y - 6 * s, 24 * s, BLACK, brush=5)

    def _animal(self, x, y, s, c):
        c = c or "#a9713f"
        for dx in (-54, -20, 26, 58):
            self.line([(x + dx * s, y - 40 * s), (x + dx * s, y)], brush=11)
        self.round(x, y - 72 * s, 82 * s, c, flat=0.6)
        self.round(x - 92 * s, y - 118 * s, 44 * s, c)
        for dx in (-118, -72):
            self.shape([(x + (dx - 12) * s, y - 150 * s), (x + dx * s, y - 192 * s), (x + (dx + 14) * s, y - 150 * s)], c, brush=6)
        for dx in (-108, -80):
            self.round(x + dx * s, y - 124 * s, 5 * s, BLACK, brush=4)
        self.line([(x + 80 * s, y - 90 * s), (x + 122 * s, y - 138 * s)], c, int(14 * s))

    def _lighthouse(self, x, y, s, c):
        self.shape([(x - 58 * s, y), (x - 36 * s, y - 310 * s), (x + 36 * s, y - 310 * s), (x + 58 * s, y)], WHITE)
        for i in (0, 2):
            self.shape([(x - (54 - i * 7) * s, y - (50 + i * 62) * s), (x + (54 - i * 7) * s, y - (50 + i * 62) * s), (x + (48 - i * 7) * s, y - (106 + i * 62) * s), (x - (48 - i * 7) * s, y - (106 + i * 62) * s)], RED)
        self.box(x - 34 * s, y - 372 * s, 68 * s, 60 * s, "#ffe45c")
        self.shape([(x + 40 * s, y - 356 * s), (x + 260 * s, y - 430 * s), (x + 260 * s, y - 280 * s), (x + 40 * s, y - 330 * s)], "#fff6b0", "#ffe45c", 5)

    def _cloud(self, x, y, s, c):
        for dx, dy, r in ((-70, 0, 46), (70, 0, 46), (-20, -30, 58), (36, -22, 50)):
            self.round(x + dx * s, y + dy * s, r * s, c or WHITE, "#9fb4c4", 7)
        self.draw.rectangle((x - 78 * s, y - 24 * s, x + 78 * s, y + 24 * s), fill=c or WHITE)

    def _clock(self, x, y, s, c):
        self.round(x, y, 104 * s, c or WHITE)
        self.line([(x, y), (x, y - 72 * s)])
        self.line([(x, y), (x + 46 * s, y + 26 * s)], RED)
        for a in range(12):
            self.line([(x + 86 * s * math.cos(a * math.pi / 6), y + 86 * s * math.sin(a * math.pi / 6)), (x + 96 * s * math.cos(a * math.pi / 6), y + 96 * s * math.sin(a * math.pi / 6))], brush=5)

    def _keys(self, x, y, s, c):
        for i in range(11):
            a, b = x + (i % 4 - 1.5) * 112 * s, y + (i // 4) * 120 * s
            self.round(a, b, 24 * s, None, c or "#e8b923", 9)
            self.line([(a, b + 24 * s), (a, b + 84 * s), (a + 20 * s, b + 84 * s)], c or "#e8b923", 9)

    def _letter(self, x, y, s, c):
        self.box(x - 90 * s, y - 58 * s, 180 * s, 116 * s, c or WHITE)
        self.line([(x - 90 * s, y - 58 * s), (x, y + 14 * s), (x + 90 * s, y - 58 * s)])

    def _snow(self, x, y, s, c):
        for _ in range(int(44 * s)):
            self.round(self.hand.uniform(10, W - 10), self.hand.uniform(10, 700), self.hand.uniform(3, 8), WHITE, WHITE, 3)

    def _sun(self, x, y, s, c):
        self.round(x, y, 62 * s, c or "#ffd22e", "#f0a01f")
        for a in range(10):
            self.line([(x + 80 * s * math.cos(a * 0.628), y + 80 * s * math.sin(a * 0.628)), (x + 122 * s * math.cos(a * 0.628), y + 122 * s * math.sin(a * 0.628))], "#f0a01f", 9)

    def _car(self, x, y, s, c):
        self.shape([(x - 150 * s, y - 30 * s), (x - 150 * s, y - 84 * s), (x - 84 * s, y - 92 * s), (x - 48 * s, y - 150 * s), (x + 60 * s, y - 150 * s), (x + 96 * s, y - 90 * s), (x + 152 * s, y - 80 * s), (x + 152 * s, y - 30 * s)], c or "#35a0d8")
        for dx in (-88, 90):
            self.round(x + dx * s, y - 26 * s, 34 * s, "#555555")

    def _magnifier(self, x, y, s, c):
        self.round(x, y, 62 * s, "#cfeeff", brush=12)
        self.line([(x + 44 * s, y + 44 * s), (x + 118 * s, y + 122 * s)], "#7a4f2a", int(22 * s))

    def _screen(self, x, y, s, c):
        self.box(x - 150 * s, y - 210 * s, 300 * s, 190 * s, "#10351b")
        for i in range(6):
            self.line([(x - 130 * s, y - (186 - i * 28) * s), (x - 130 * s + self.hand.uniform(60, 240) * s, y - (186 - i * 28) * s)], "#5cff7a", 6)
        self.line([(x, y - 20 * s), (x, y)], brush=16)
        self.line([(x - 60 * s, y), (x + 60 * s, y)], brush=12)

    def _footprints(self, x, y, s, c):
        for i in range(6):
            self.round(x + (i % 2 * 50 - 25) * s, y - i * 66 * s, 20 * s, c or "#7e1212", c or "#7e1212", 5, flat=1.5)

    def _letters(self, text, x, y, size, colour):
        """Every letter a little crooked."""
        font = _font(size)
        for char in text:
            wide = max(int(font.getlength(char)), size // 4)
            tile = Image.new("L", (wide + size, size * 2), 0)
            ImageDraw.Draw(tile).text((size // 2, size // 3), char, font=font, fill=255)
            tile = tile.rotate(self.hand.uniform(-9, 9), resample=Image.Resampling.BICUBIC)
            self.image.paste(Image.new("RGB", tile.size, colour), (int(x) - size // 2, int(y) - size // 3 + self.hand.randint(-5, 5)), tile)
            x += wide + 2

    def title(self, text):
        lines, line = [], ""
        for word in text.split():
            if line and len(line + word) > 12:
                lines.append(line.strip())
                line = ""
            line += word + " "
        lines.append(line.strip())
        size = 84 if len(lines) < 3 else 68
        while max(_font(size).getlength(part) + 2 * len(part) for part in lines) > W - 70:
            size -= 4
        top = H - 34 - len(lines) * (size + 12)
        if top < 700:                                     # a long title: move the drawing up, so the feet stay in the picture
            self.image.paste(self.image.crop((0, 52, W, H)), (0, 0))
        self.draw.rectangle((0, top - 22, W, H), fill="#fffdf5")
        self.line([(0, top - 22), (W, top - 26)], brush=8)
        for i, part in enumerate(lines):
            wide = _font(size).getlength(part) + 2 * len(part)
            self._letters(part, (W - wide) / 2, top + i * (size + 12), size, BLACK)


_fonts: dict[int, ImageFont.FreeTypeFont] = {}


def _font(size: int) -> ImageFont.FreeTypeFont:
    if size not in _fonts:
        import subprocess
        path = subprocess.run(["fc-match", "-f", "%{file}", "Comic Neue,Comic Relief,Comic Sans MS,sans:bold"], capture_output=True, text=True, check=True).stdout
        _fonts[size] = ImageFont.truetype(path, size)
    return _fonts[size]


NIGHT, SPACE, SAND, GRASS, SKY, PINK, GREY, DARK, SEA = "#27365e", "#0e1330", "#e9b872", "#a8dc7c", "#a9dcf7", "#ffc6d9", "#c9ced3", "#2b2b38", "#4aa3d8"

# film: background, ground colour, people (x, feet y, size, shirt, pose, mood), things (what, x, y, size, colour)
SCENES = {
    "Orbit of Glass": (SPACE, None, [(300, 560, 1.1, WHITE, "shrug", "scared")], [("stars", 0, 0, 1), ("planet", 440, 170, 0.9), ("round_glass", 300, 370, 1)]),
    "The Ninth Colony": ("#f3a06a", "#c8643a", [(150, 680, 0.8, WHITE, "point", "smile"), (270, 690, 0.7, "#7fd0ff", "stand", "flat")], [("house", 450, 660, 0.8, "#d5dde3"), ("planet", 130, 150, 0.6, "#8f6bd6")]),
    "Signal Lost": (SPACE, "#3a4163", [(190, 680, 0.95, "#e08a3c", "shrug", "scared")], [("stars", 0, 0, 1), ("screen", 410, 660, 0.95)]),
    "Hollow Moon": (SPACE, None, [(300, 330, 0.7, WHITE, "jump", "scared")], [("stars", 0, 0, 1), ("moon", 300, 520, 1.7)]),
    "Copper Sky": ("#e58e4a", "#b8602c", [(210, 670, 1.0, "#6b4a2b", "point", "flat")], [("cactus", 460, 680, 1.0), ("sun", 440, 170, 1.0, "#ffe9a0")]),
    "Machine Prayer": (NIGHT, "#454f7a", [], [("robot", 300, 680, 1.4), ("stars", 0, 0, 0.6)]),
    "Tide of Stars": (SPACE, SEA, [(180, 690, 0.8, RED, "point", "smile"), (300, 690, 0.8, "#f2c530", "stand", "smile")], [("stars", 0, 0, 2.2), ("heart", 420, 240, 0.8)]),
    "Yesterday Engine": ("#8fd0c0", "#5a9484", [(180, 690, 0.95, "#8f6bd6", "run", "scared")], [("clock", 410, 250, 1.4), ("car", 420, 690, 0.8, "#aab4bd")]),
    "Red Dust Diary": ("#d9764a", "#a84a2a", [(230, 680, 1.0, WHITE, "stand", "flat")], [("letter", 420, 420, 0.9), ("rocket", 480, 620, 0.55)]),
    "Gravity's Orchard": (SPACE, GRASS, [(140, 690, 0.8, "#35a0d8", "jump", "smile")], [("stars", 0, 0, 1), ("tree", 400, 680, 1.4), ("ball", 250, 250, 0.6, RED), ("ball", 510, 160, 0.6, RED), ("ball", 400, 90, 0.6, RED)]),
    "The Last Relay": (SPACE, "#5b6270", [(170, 680, 0.95, "#58b85a", "run", "flat")], [("stars", 0, 0, 1), ("rocket", 440, 560, 1.2)]),
    "Echo Protocol": (DARK, "#454556", [(150, 690, 0.9, "#e9e9e9", "shrug", "scared")], [("robot", 390, 680, 1.05), ("screen", 190, 330, 0.8)]),
    "Hours Before Noon": ("#ffe39a", GRASS, [(300, 690, 1.0, "#c23b2e", "shrug", "flat")], [("clock", 150, 210, 1.0), ("sun", 460, 190, 0.9)]),
    "Tin Heart": (PINK, "#d98aa8", [], [("robot", 300, 690, 1.35), ("heart", 300, 505, 0.7)]),
    "Dust Harbour": (SAND, "#c98f4a", [(130, 690, 0.8, "#4a7bd0", "point", "flat"), (240, 700, 0.75, "#58b85a", "stand", "flat")], [("boat", 430, 660, 0.95), ("sun", 460, 170, 0.8)]),
    "The Long Vault": (GREY, "#8f979e", [(180, 690, 1.0, "#1f1f1f", "sneak", "flat")], [("safe", 410, 680, 1.2), ("footprints", 90, 520, 0.6)]),
    "The Long Vault 2": ("#6b1f2a", "#3a1016", [(150, 690, 0.95, "#1f1f1f", "sneak", "smile"), (290, 690, 0.95, "#1f1f1f", "sneak", "flat")], [("safe", 450, 680, 0.9, "#e8b923"), ("bag", 300, 330, 0.9)]),
    "Silver Tongue": ("#e6dff5", "#a99bd0", [(200, 690, 1.15, "#8f6bd6", "shrug", "smile")], [("bag", 440, 690, 1.3)]),
    "Last Train to Marrow": (NIGHT, "#454f7a", [(120, 690, 0.8, "#6b4a2b", "run", "scared")], [("train", 380, 660, 1.1, "#5d6f92"), ("moon", 460, 170, 0.6)]),
    "Cold Harbour Road": ("#9fb4c4", "#6a7c8a", [(190, 690, 1.0, "#6b4a2b", "stand", "flat")], [("magnifier", 390, 330, 1.2), ("footprints", 460, 680, 0.8)]),
    "Eleven Keys": ("#fff2c9", None, [(300, 700, 0.8, "#1f1f1f", "shrug", "scared")], [("keys", 300, 80, 1.0)]),
    "A Quiet Ledger": ("#dfe7d5", "#9fb08a", [(190, 690, 1.0, "#5d6f92", "stand", "flat")], [("house", 430, 670, 0.9, "#c9ced3"), ("bag", 320, 700, 0.6)]),
    "The Velvet Safe": ("#b03a5b", "#6b1f38", [(140, 690, 0.9, "#1f1f1f", "sneak", "smile")], [("safe", 400, 680, 1.2, "#d65a86")]),
    "Queen of Counterfeits": ("#f4e2a1", "#c9ab4d", [(210, 690, 1.15, "#8f2b8a", "point", "smile")], [("bag", 440, 440, 1.0), ("bag", 470, 690, 0.8), ("crown", 210, 318, 1)]),
    "Blackwater Lane": ("#3d5560", "#1f2d34", [(180, 660, 0.9, "#d8a03a", "point", "scared")], [("moon", 440, 170, 0.7), ("boat", 420, 690, 0.7)]),
    "Five Honest Thieves": ("#ffd9a0", "#d69b52", [(70, 690, 0.62, "#1f1f1f", "sneak", "smile"), (185, 690, 0.7, RED, "sneak", "smile"), (300, 690, 0.8, "#35a0d8", "shrug", "flat"), (425, 690, 0.7, "#58b85a", "stand", "smile"), (535, 690, 0.62, "#f2c530", "stand", "scared")], [("bag", 300, 330, 1.2)]),
    "The Night Cashier": (NIGHT, "#454f7a", [(200, 690, 1.0, "#c23b2e", "stand", "flat")], [("box_till", 420, 680, 1), ("moon", 460, 160, 0.6)]),
    "Paper Umbrella": (SKY, GRASS, [(230, 700, 0.9, "#f2c530", "stand", "smile"), (360, 700, 0.9, RED, "stand", "smile")], [("umbrella", 300, 330, 1.7)]),
    "Two Tickets South": ("#ffe39a", SAND, [], [("car", 300, 680, 1.5, RED), ("sun", 430, 200, 1.2), ("cactus", 90, 560, 0.7)]),
    "The Baker's Letters": ("#fff0dc", "#d9b27c", [(180, 690, 1.0, WHITE, "point", "smile")], [("pancake", 430, 680, 0.8), ("letter", 410, 350, 0.9), ("heart", 450, 200, 0.6)]),
    "Slow Dance": (PINK, "#e08ab0", [(220, 690, 1.0, "#35a0d8", "jump", "smile"), (390, 690, 1.0, RED, "jump", "smile")], [("heart", 300, 170, 1.1)]),
    "Snow on Platform Six": ("#7f9fbe", "#e8eef3", [(140, 690, 0.85, RED, "stand", "flat")], [("train", 390, 660, 1.0), ("snow", 0, 0, 1.4)]),
    "Lemon Season": ("#fff7b0", GRASS, [(190, 690, 1.0, "#58b85a", "jump", "smile")], [("tree", 430, 680, 1.2), ("ball", 390, 440, 0.4, "#ffe93b"), ("ball", 470, 420, 0.4, "#ffe93b"), ("ball", 430, 360, 0.4, "#ffe93b")]),
    "The Attic Below": (DARK, "#454556", [(160, 690, 0.95, "#8f6bd6", "run", "scared")], [("ghost", 410, 600, 1.4)]),
    "Whisper Lake": ("#38505a", SEA, [(150, 640, 0.8, RED, "shrug", "scared")], [("ghost", 410, 680, 1.1), ("moon", 440, 170, 0.7)]),
    "Teeth of Winter": ("#b9d3e6", "#ffffff", [(180, 690, 1.0, "#e08a3c", "run", "scared")], [("animal", 440, 680, 1.0, "#6f7780"), ("snow", 0, 0, 1.6)]),
    "The House on Marrow Hill": ("#4a3a5e", "#2c2238", [(120, 690, 0.7, "#f2c530", "shrug", "scared")], [("house", 390, 640, 1.3, "#7c6a92"), ("ghost", 390, 330, 0.7)]),
    "Moss and the Moon": (NIGHT, GRASS, [], [("moon", 400, 200, 1.1), ("animal", 280, 690, 1.3, "#6fae5c"), ("stars", 0, 0, 0.7)]),
    "Captain Pancake": (SKY, SEA, [(300, 505, 0.8, RED, "point", "smile")], [("boat", 300, 700, 1.4), ("pancake", 480, 230, 0.7)]),
    "The Sleepy Dragon": ("#ffe0b0", GRASS, [], [("dragon", 330, 680, 1.35)]),
    "Little Lighthouse": (SKY, SEA, [], [("lighthouse", 210, 700, 1.3), ("boat", 460, 690, 0.6)]),
    "Button and Bee": ("#d8f5a2", GRASS, [(190, 690, 0.95, "#e75a9b", "jump", "smile")], [("bee", 410, 330, 1.5)]),
    "The Cloud Factory": (SKY, GRASS, [], [("house", 300, 690, 1.3, "#d08a6a"), ("cloud", 160, 170, 1.0), ("cloud", 430, 110, 0.9), ("cloud", 330, 240, 0.8)]),
    "Hedgehog Express": (SKY, GRASS, [], [("train", 300, 690, 1.35), ("animal", 420, 400, 0.6)]),
    "The Star Collector": (NIGHT, "#454f7a", [(230, 700, 1.0, "#f2c530", "jump", "smile")], [("stars", 0, 0, 2.4), ("bag", 450, 700, 0.8)]),
    "Paper Boats": (SKY, SEA, [], [("boat", 180, 640, 0.8, WHITE), ("boat", 420, 700, 1.0, WHITE), ("sun", 450, 160, 0.8)]),
    "Grandpa's Submarine": (SEA, "#2f7fae", [], [("sub", 300, 420, 1.5), ("animal", 180, 700, 0.6, "#f07f26")]),
    "Nothing But Net": ("#f6c98a", "#c98a4a", [(200, 560, 1.15, RED, "jump", "smile")], [("hoop", 450, 230, 1.1), ("ball", 305, 160, 1.1)]),
    "Third String": ("#9fd3f0", "#c98a4a", [(130, 690, 0.8, "#35a0d8", "shrug", "scared"), (290, 690, 1.25, "#35a0d8", "stand", "flat")], [("hoop", 470, 260, 0.9), ("ball", 130, 330, 0.9)]),
    "The Goalkeeper's Cat": (SKY, GRASS, [(180, 690, 0.95, "#f2c530", "shrug", "flat")], [("animal", 420, 600, 1.2, "#f07f26"), ("ball", 330, 250, 0.9, WHITE)]),
    "Station Eleven-B": (SPACE, None, [(300, 640, 0.9, "#58b85a", "shrug", "flat")], [("stars", 0, 0, 1.2), ("sub", 300, 280, 1.2, "#c9ced3")]),
    "Harbour Street": ("#5d6f92", "#38456a", [(180, 690, 1.05, "#6b4a2b", "point", "flat")], [("house", 440, 680, 0.8), ("magnifier", 380, 260, 0.9)]),
    "Robots Anonymous": ("#ffe39a", "#d6b04d", [], [("robot", 130, 690, 0.8, "#7fd0ff"), ("robot", 310, 690, 0.95), ("robot", 490, 690, 0.8, "#e75a9b")]),
    "The Con Room": ("#d8c3a0", "#a98a5a", [(150, 690, 0.95, "#1f1f1f", "shrug", "smile"), (310, 690, 0.95, "#8f2b8a", "point", "smile")], [("safe", 480, 680, 0.6), ("letter", 300, 250, 0.9)]),
}


def _extra(p: Paint, what: str, x: int, y: int) -> bool:
    if what == "round_glass":
        p.round(x, y, 215, None, "#bfe6ff", 7)
    elif what == "crown":
        p.shape([(x - 62, y), (x - 70, y - 72), (x - 30, y - 34), (x, y - 84), (x + 32, y - 34), (x + 70, y - 72), (x + 62, y)], "#e8b923")
    elif what == "box_till":
        p.box(x - 100, y - 130, 200, 130, "#c9ced3")
        p.box(x - 62, y - 200, 124, 66, "#10351b")
        p._letters("$ 9.99", x - 52, y - 186, 34, "#5cff7a")
    else:
        return False
    return True


def poster(name: str, file: Path) -> None:
    background, ground, people, things = SCENES[name]
    p = Paint(name, background)
    if ground:
        p.shape([(-20, 640), (180, 628), (400, 650), (W + 20, 632), (W + 20, H + 20), (-20, H + 20)], ground)
        p.scribble(20, 660, W - 40, 60, ground)
    behind = [t for t in things if t[0] in ("stars", "sun", "moon", "planet", "cloud", "round_glass", "tree", "house", "safe", "hoop", "train", "boat")]
    front = [t for t in things if t not in behind]
    for t in behind:
        _extra(p, t[0], t[1], t[2]) or p.thing(t[0], t[1], t[2], t[3], *t[4:5])
    for x, y, size, shirt, pose, mood in people:
        p.person(x, y, size, shirt, pose, p.hand.choice(["#4a2c17", "#151515", "#d9a033", "#b5442a"]), mood)
    for t in front:
        _extra(p, t[0], t[1], t[2]) or p.thing(t[0], t[1], t[2], t[3], *t[4:5])
    p.title(name)
    p.image.save(file, quality=88)
