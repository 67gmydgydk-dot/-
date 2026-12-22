import math
import time
import tkinter as tk

T = 40
ROWS = 15
COLS = 150
HUD_H = 48
VIEW_W = 960
VIEW_H = ROWS * T
WORLD_W = COLS * T

GRAVITY = 2600.0
JUMP_V = -900.0
RUN_ACCEL = 2400.0
RUN_MAX = 330.0
FRICTION = 2800.0
FALL_MAX = 1100.0
COYOTE = 0.09
JUMP_BUF = 0.12
ENEMY_SPEED = 65.0

DARK = "#2D3436"
YELLOW = "#FFE66D"
CORAL = "#FF6B6B"

KEYS_LEFT = {"Left", "a", "A", "ф", "Ф"}
KEYS_RIGHT = {"Right", "d", "D", "в", "В"}
KEYS_JUMP = {"space", "Up", "w", "W", "ц", "Ц"}
KEYS_RESTART = {"r", "R", "к", "К"}


def build_level():
    W, H = COLS, ROWS
    g = [[" "] * W for _ in range(H)]

    def put(c, r, ch):
        g[r][c] = ch

    def rect(c0, r0, c1, r1, ch):
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                g[r][c] = ch

    def ground(c0, c1):
        rect(c0, 13, c1, 14, "#")

    def coins(c0, c1, r):
        for c in range(c0, c1 + 1):
            put(c, r, "o")

    def pipe(c, top):
        rect(c, top, c, 12, "P")

    ground(0, 15)
    put(2, 12, "S")
    coins(7, 9, 10)
    put(11, 9, "?")

    ground(18, 41)
    put(21, 9, "?")
    put(22, 9, "B")
    put(23, 9, "?")
    put(24, 9, "B")
    put(25, 9, "?")
    coins(22, 22, 8)
    coins(24, 24, 8)
    put(30, 12, "E")
    pipe(34, 11)
    pipe(37, 10)

    coins(42, 44, 9)
    ground(45, 63)
    put(47, 9, "B")
    put(48, 9, "B")
    put(49, 9, "?")
    put(50, 9, "B")
    put(51, 9, "B")
    coins(47, 47, 8)
    coins(51, 51, 8)
    put(54, 12, "E")
    put(59, 12, "E")
    pipe(61, 10)

    ground(68, 95)
    coins(64, 67, 9)
    put(74, 12, "E")
    put(78, 9, "B")
    put(79, 9, "?")
    put(80, 9, "B")
    put(81, 9, "?")
    put(82, 9, "B")
    coins(79, 81, 8)
    pipe(86, 11)
    put(89, 12, "E")
    coins(92, 94, 10)

    coins(96, 98, 9)
    ground(99, 149)
    pipe(103, 10)
    pipe(107, 10)
    put(110, 9, "B")
    put(111, 9, "B")
    put(112, 9, "?")
    put(113, 9, "B")
    put(114, 9, "B")
    coins(110, 110, 8)
    coins(114, 114, 8)
    put(110, 12, "E")
    put(117, 12, "E")
    coins(119, 121, 10)

    for i in range(5):
        rect(126 + i, 12 - i, 126 + i, 12, "#")
    coins(133, 135, 10)
    put(138, 12, "F")
    return ["".join(row) for row in g]


class Game:
    def __init__(self, root):
        self.root = root
        root.title("Приключения Кочья")
        root.geometry(f"{VIEW_W}x{VIEW_H + HUD_H}")
        root.resizable(False, False)

        hud = tk.Frame(root, bg="#2D1B69", height=HUD_H)
        hud.pack(fill="x")
        hud.pack_propagate(False)
        self.score_var = tk.StringVar(value="Очки: 0")
        self.coin_var = tk.StringVar(value="Монеты: 0")
        self.lives_var = tk.StringVar(value="Жизни: ♥♥♥")
        tk.Label(hud, textvariable=self.score_var, bg="#2D1B69", fg=YELLOW,
                 font=("Helvetica", 16, "bold")).pack(side="left", padx=16)
        tk.Label(hud, textvariable=self.coin_var, bg="#2D1B69", fg="#FFD32A",
                 font=("Helvetica", 16, "bold")).pack(side="left", padx=16)
        tk.Label(hud, text="← → бег    Пробел — прыжок", bg="#2D1B69", fg="#B2BEC3",
                 font=("Helvetica", 12, "bold")).pack(side="right", padx=16)
        tk.Label(hud, textvariable=self.lives_var, bg="#2D1B69", fg=CORAL,
                 font=("Helvetica", 16, "bold")).pack(side="right", padx=16)

        self.canvas = tk.Canvas(root, width=VIEW_W, height=VIEW_H, bg="#8FD3FF",
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self.canvas.configure(scrollregion=(0, 0, WORLD_W, VIEW_H))

        self.keys = {"left": False, "right": False}
        self.space_down = False
        self.state = "start"
        self.score = 0
        self.coins_total = 0
        self.lives = 3
        self.t = 0.0
        self.cam_x = 0.0
        self.flag_x = 0.0
        self.pw = 26
        self.ph = 34
        self.px = 0.0
        self.py = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.facing = 1
        self.coyote = 0.0
        self.jump_buf = 0.0
        self.jump_held = False
        self.run_phase = 0.0
        self.base_grid = build_level()

        root.bind("<KeyPress>", self.on_key_press)
        root.bind("<KeyRelease>", self.on_key_release)

        self.load_level()
        self.update_hud()
        self.show_overlay("Приключения Кочья", [
            "Помоги Кочье добраться до флага!",
            "← → — бежать     Пробел — прыжок",
            "Прыгай на врагов сверху и собирай монеты",
            "Нажми ПРОБЕЛ, чтобы начать",
        ])
        self.last_time = time.monotonic()
        self.root.after(16, self._frame)

    def on_key_press(self, e):
        k = e.keysym
        if k == "Escape":
            self.root.destroy()
            return
        if k in KEYS_LEFT:
            self.keys["left"] = True
        if k in KEYS_RIGHT:
            self.keys["right"] = True
        if k in KEYS_JUMP:
            if self.state == "start":
                self.start_game()
            elif self.state == "play":
                if not self.space_down:
                    self.jump_buf = JUMP_BUF
                    self.jump_held = True
                self.space_down = True
            elif self.state in ("gameover", "win"):
                self.restart()
            return
        if k in KEYS_RESTART and self.state in ("gameover", "win"):
            self.restart()

    def on_key_release(self, e):
        k = e.keysym
        if k in KEYS_LEFT:
            self.keys["left"] = False
        if k in KEYS_RIGHT:
            self.keys["right"] = False
        if k in KEYS_JUMP:
            self.space_down = False
            self.jump_held = False

    def start_game(self):
        self.state = "play"
        self.clear_overlay()
        self.update_hud()

    def restart(self):
        self.score = 0
        self.coins_total = 0
        self.lives = 3
        self.keys = {"left": False, "right": False}
        self.clear_overlay()
        self.load_level()
        self.update_hud()
        self.state = "play"
        self.last_time = time.monotonic()

    def update_hud(self):
        self.score_var.set(f"Очки: {self.score}")
        self.coin_var.set(f"Монеты: {self.coins_total}")
        self.lives_var.set("Жизни: " + "♥" * max(0, self.lives))

    def load_level(self):
        self.canvas.delete("all")
        self.solid = set()
        self.qblocks = {}
        self.coins = []
        self.enemies = []
        self.floaters = []
        self.overlay_ids = []
        self.grid = [list(row) for row in self.base_grid]
        self._draw_background()
        for r in range(ROWS):
            for c in range(COLS):
                ch = self.grid[r][c]
                if ch == "#":
                    self.canvas.create_rectangle(c * T, r * T, c * T + T, r * T + T,
                                                 fill="#D08C4A", outline="#A86A33", width=2)
                    if r > 0 and self.grid[r - 1][c] != "#":
                        self.canvas.create_rectangle(c * T + 1, r * T + 1, c * T + T - 1, r * T + 14,
                                                     fill="#57CC5B", outline="")
                    self.solid.add((c, r))
                elif ch == "B":
                    self.canvas.create_rectangle(c * T, r * T, c * T + T, r * T + T,
                                                 fill="#E17055", outline="#9C3D22", width=2)
                    self.canvas.create_line(c * T + 2, r * T + 20, c * T + T - 2, r * T + 20,
                                            fill="#9C3D22", width=2)
                    self.canvas.create_line(c * T + 13, r * T + 2, c * T + 13, r * T + 20,
                                            fill="#9C3D22", width=2)
                    self.canvas.create_line(c * T + 27, r * T + 20, c * T + 27, r * T + T - 2,
                                            fill="#9C3D22", width=2)
                    self.solid.add((c, r))
                elif ch == "?":
                    rid = self.canvas.create_rectangle(c * T + 2, r * T + 2, c * T + T - 2, r * T + T - 2,
                                                       fill="#FFC312", outline="#B06A00", width=3)
                    tid = self.canvas.create_text(c * T + T / 2, r * T + T / 2, text="?",
                                                  fill="#7A4A00", font=("Arial Rounded MT Bold", 18, "bold"))
                    self.qblocks[(c, r)] = (rid, tid)
                    self.solid.add((c, r))
                elif ch == "P":
                    self.canvas.create_rectangle(c * T + 2, r * T, c * T + T - 2, r * T + T,
                                                 fill="#2ECC71", outline="#157F3C", width=2)
                    self.canvas.create_rectangle(c * T + 8, r * T + 2, c * T + 15, r * T + T,
                                                 fill="#7BED9F", outline="")
                    if r == 0 or self.grid[r - 1][c] != "P":
                        self.canvas.create_rectangle(c * T - 3, r * T, c * T + T + 3, r * T + 14,
                                                     fill="#2ECC71", outline="#157F3C", width=2)
                        self.canvas.create_rectangle(c * T + 6, r * T + 2, c * T + 13, r * T + 12,
                                                     fill="#7BED9F", outline="")
                    self.solid.add((c, r))
                elif ch == "o":
                    cx, cy = c * T + T / 2, r * T + T / 2
                    o1 = self.canvas.create_oval(cx - 8, cy - 11, cx + 8, cy + 11,
                                                 fill="#FFD32A", outline="#D89B00", width=2)
                    o2 = self.canvas.create_line(cx - 3, cy - 6, cx - 3, cy + 6,
                                                 fill="#FFF3B0", width=2)
                    self.coins.append({"x": cx, "y": cy, "items": (o1, o2),
                                       "phase": c * 0.7, "bob": 0.0, "taken": False})
                elif ch == "E":
                    self._spawn_enemy(c, r)
                elif ch == "S":
                    self.px = c * T + (T - self.pw) / 2
                    self.py = (r + 1) * T - self.ph
                elif ch == "F":
                    self.flag_x = c * T + 18
                    self._draw_flag(c, r)
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.facing = 1
        self.coyote = 0.0
        self.jump_buf = 0.0
        self.jump_held = False
        self.run_phase = 0.0
        self._create_hero()
        self.cam_x = 0.0

    def _draw_background(self):
        c = self.canvas
        top = (79, 195, 247)
        bot = (196, 238, 255)
        bands = 12
        bh = VIEW_H / bands
        for i in range(bands):
            f = i / (bands - 1)
            col = "#%02x%02x%02x" % tuple(int(top[k] + (bot[k] - top[k]) * f) for k in range(3))
            c.create_rectangle(0, i * bh, WORLD_W, (i + 1) * bh + 1, fill=col, outline="")
        for hx, hw, hh in ((260, 140, 100), (900, 170, 120), (1650, 130, 85), (2400, 175, 125),
                           (3150, 140, 95), (3800, 170, 115), (4500, 140, 100), (5150, 180, 125),
                           (5800, 140, 95)):
            c.create_oval(hx - hw, 520 - hh, hx + hw, 520 + hh, fill="#B8E6C8", outline="")
        c.create_oval(2992, 47, 3108, 163, fill="#FFF3B0", outline="")
        c.create_oval(3010, 65, 3090, 145, fill="#FFE66D", outline="")
        for x, y, s in ((90, 85, 1.0), (520, 150, 0.75), (900, 70, 1.1), (1400, 130, 0.9),
                        (1850, 80, 0.7), (2350, 140, 1.0), (2800, 75, 0.85), (3300, 135, 1.05),
                        (3800, 70, 0.8), (4250, 145, 0.95), (4750, 80, 1.0), (5300, 140, 0.8),
                        (5800, 75, 1.0)):
            self._cloud(x, y, s)

    def _cloud(self, cx, cy, s):
        c = self.canvas
        c.create_oval(cx - 46 * s, cy, cx - 4 * s, cy + 27 * s, fill="white", outline="")
        c.create_oval(cx - 18 * s, cy - 15 * s, cx + 26 * s, cy + 27 * s, fill="white", outline="")
        c.create_oval(cx + 6 * s, cy, cx + 46 * s, cy + 27 * s, fill="white", outline="")
        c.create_rectangle(cx - 44 * s, cy + 12 * s, cx + 44 * s, cy + 27 * s, fill="white", outline="")

    def _draw_flag(self, col, r):
        x = col * T + 18
        top = 5 * T
        bottom = (r + 1) * T
        c = self.canvas
        c.create_rectangle(x - 2, top, x + 2, bottom, fill="#ECF0F1", outline=DARK, width=1)
        c.create_oval(x - 6, top - 10, x + 6, top + 2, fill="#FFD32A", outline=DARK, width=2)
        c.create_polygon(x + 2, top + 6, x + 46, top + 20, x + 2, top + 34, fill=CORAL, outline=DARK, width=2)

    def _spawn_enemy(self, c, r):
        ex = c * T + 5
        ey = (r + 1) * T - 28
        ew, eh = 30, 28
        c_ = self.canvas
        body = c_.create_oval(ex, ey, ex + ew, ey + eh, fill="#9B59B6", outline=DARK, width=3)
        eye1 = c_.create_oval(ex + 6, ey + 7, ex + 14, ey + 17, fill="white", outline=DARK, width=1)
        eye2 = c_.create_oval(ex + 16, ey + 7, ex + 24, ey + 17, fill="white", outline=DARK, width=1)
        pup1 = c_.create_oval(ex + 9, ey + 10, ex + 14, ey + 16, fill=DARK, outline="")
        pup2 = c_.create_oval(ex + 19, ey + 10, ex + 24, ey + 16, fill=DARK, outline="")
        foot1 = c_.create_oval(ex + 2, ey + 22, ex + 14, ey + 30, fill=DARK, outline="")
        foot2 = c_.create_oval(ex + 16, ey + 22, ex + 28, ey + 30, fill=DARK, outline="")
        self.enemies.append({"x": float(ex), "rx": float(ex), "y": ey, "w": ew, "h": eh, "dir": -1,
                             "alive": True, "t": 0.0,
                             "items": [body, eye1, eye2, pup1, pup2, foot1, foot2]})

    def _create_hero(self):
        c = self.canvas
        self.h_feet1 = c.create_oval(0, 0, 1, 1, fill=DARK, outline="")
        self.h_feet2 = c.create_oval(0, 0, 1, 1, fill=DARK, outline="")
        self.h_body = c.create_oval(0, 0, 1, 1, fill=YELLOW, outline=DARK, width=3)
        self.h_cheek1 = c.create_oval(0, 0, 1, 1, fill=CORAL, outline="")
        self.h_cheek2 = c.create_oval(0, 0, 1, 1, fill=CORAL, outline="")
        self.h_smile = c.create_arc(0, 0, 1, 1, start=200, extent=140, style="arc", outline=DARK, width=2)
        self.h_eye1 = c.create_oval(0, 0, 1, 1, fill="white", outline=DARK, width=2)
        self.h_eye2 = c.create_oval(0, 0, 1, 1, fill="white", outline=DARK, width=2)
        self.h_pup1 = c.create_oval(0, 0, 1, 1, fill=DARK, outline="")
        self.h_pup2 = c.create_oval(0, 0, 1, 1, fill=DARK, outline="")
        self.h_ant = c.create_line(0, 0, 1, 1, fill=DARK, width=3)
        self.h_ball = c.create_oval(0, 0, 1, 1, fill=CORAL, outline=DARK, width=2)

    def show_overlay(self, title, lines):
        self.clear_overlay()
        c = self.canvas
        x = self.cam_x
        self.overlay_ids.append(c.create_rectangle(x + 110, 110, x + VIEW_W - 110, 480,
                                                   fill="#2D1B69", outline=YELLOW, width=4))
        self.overlay_ids.append(c.create_text(x + VIEW_W / 2, 175, text=title, fill=YELLOW,
                                              font=("Arial Rounded MT Bold", 34, "bold")))
        y = 245
        for line in lines:
            self.overlay_ids.append(c.create_text(x + VIEW_W / 2, y, text=line, fill="white",
                                                  font=("Helvetica", 17, "bold")))
            y += 42

    def clear_overlay(self):
        for i in self.overlay_ids:
            self.canvas.delete(i)
        self.overlay_ids = []

    def _frame(self):
        now = time.monotonic()
        dt = min(0.033, now - self.last_time)
        self.last_time = now
        self.update(dt)
        self.render()
        self.root.after(16, self._frame)

    def update(self, dt):
        self.t += dt
        if self.state != "play":
            return
        if not self._update_player(dt):
            return
        self._update_enemies(dt)
        if self.state != "play":
            return
        self._update_floaters(dt)
        self._check_coins()
        target = self.px + self.pw / 2 - VIEW_W * 0.38
        self.cam_x = max(0.0, min(WORLD_W - VIEW_W, target))
        if self.px + self.pw >= self.flag_x:
            self.win()

    def _update_player(self, dt):
        ax = 0.0
        if self.keys["left"]:
            ax -= RUN_ACCEL
        if self.keys["right"]:
            ax += RUN_ACCEL
        if ax:
            self.vx = max(-RUN_MAX, min(RUN_MAX, self.vx + ax * dt))
            self.facing = 1 if ax > 0 else -1
        else:
            if self.vx > 0:
                self.vx = max(0.0, self.vx - FRICTION * dt)
            elif self.vx < 0:
                self.vx = min(0.0, self.vx + FRICTION * dt)

        if self.on_ground:
            self.coyote = COYOTE
        else:
            self.coyote = max(0.0, self.coyote - dt)
        self.jump_buf = max(0.0, self.jump_buf - dt)

        if self.jump_buf > 0 and (self.on_ground or self.coyote > 0):
            self.vy = JUMP_V
            self.on_ground = False
            self.coyote = 0.0
            self.jump_buf = 0.0

        g = GRAVITY
        if self.vy < 0 and not self.jump_held:
            g *= 2.2
        self.vy = min(FALL_MAX, self.vy + g * dt)

        self._move_x(self.vx * dt)
        self.on_ground = False
        self._move_y(self.vy * dt)

        if self.on_ground and abs(self.vx) > 25:
            self.run_phase += abs(self.vx) * dt / 22.0
        if self.py > VIEW_H + 80:
            self.die()
            return False
        return True

    def _move_x(self, dx):
        self.px += dx
        if self.px < 0:
            self.px = 0.0
            self.vx = 0.0
        elif self.px + self.pw > WORLD_W:
            self.px = WORLD_W - self.pw
            self.vx = 0.0
        r0 = int(self.py // T)
        r1 = int((self.py + self.ph - 0.01) // T)
        c0 = int(self.px // T)
        c1 = int((self.px + self.pw - 0.01) // T)
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                if (c, r) in self.solid:
                    if dx > 0:
                        self.px = c * T - self.pw
                    elif dx < 0:
                        self.px = (c + 1) * T
                    self.vx = 0.0
                    return

    def _move_y(self, dy):
        self.py += dy
        r0 = int(self.py // T)
        r1 = int((self.py + self.ph - 0.01) // T)
        c0 = int(self.px // T)
        c1 = int((self.px + self.pw - 0.01) // T)
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                if (c, r) in self.solid:
                    if dy > 0:
                        self.py = r * T - self.ph
                        self.on_ground = True
                    elif dy < 0:
                        self.py = (r + 1) * T
                        self._bump_block(c, r)
                    self.vy = 0.0
                    return

    def _bump_block(self, c, r):
        block = self.qblocks.pop((c, r), None)
        if block is None:
            return
        rid, tid = block
        self.canvas.delete(tid)
        self.canvas.itemconfigure(rid, fill="#C9B79C", outline="#8A775C")
        cx, cy = c * T + T / 2, r * T - 6
        o = self.canvas.create_oval(cx - 9, cy - 11, cx + 9, cy + 11,
                                    fill="#FFD32A", outline="#D89B00", width=2)
        self.floaters.append([o, 0.38])
        self.coins_total += 1
        self.score += 100
        self.update_hud()

    def _update_floaters(self, dt):
        for f in self.floaters[:]:
            self.canvas.move(f[0], 0, -260 * dt)
            f[1] -= dt
            if f[1] <= 0:
                self.canvas.delete(f[0])
                self.floaters.remove(f)

    def _check_coins(self):
        for coin in self.coins:
            if coin["taken"]:
                continue
            if (self.px < coin["x"] + 9 and self.px + self.pw > coin["x"] - 9
                    and self.py < coin["y"] + 11 and self.py + self.ph > coin["y"] - 11):
                coin["taken"] = True
                for it in coin["items"]:
                    self.canvas.delete(it)
                self.coins_total += 1
                self.score += 100
                self.update_hud()

    def _update_enemies(self, dt):
        expired = []
        for e in self.enemies:
            if not e["alive"]:
                e["t"] -= dt
                if e["t"] <= 0:
                    self.canvas.delete(e["items"][0])
                    expired.append(e)
                continue
            ex, ey, ew, eh = e["x"], e["y"], e["w"], e["h"]
            nx = ex + e["dir"] * ENEMY_SPEED * dt
            probe_x = nx + ew + 1 if e["dir"] > 0 else nx - 1
            if (int(probe_x // T), int((ey + eh * 0.5) // T)) in self.solid:
                e["dir"] *= -1
            else:
                foot_x = nx + ew + 1 if e["dir"] > 0 else nx - 1
                if (int(foot_x // T), int((ey + eh + 2) // T)) not in self.solid:
                    e["dir"] *= -1
                else:
                    e["x"] = nx
            e["x"] = max(0.0, min(e["x"], WORLD_W - ew))
            if (self.px < e["x"] + ew and self.px + self.pw > e["x"]
                    and self.py < ey + eh and self.py + self.ph > ey):
                if self.vy > 0 and (self.py + self.ph) - ey < 24:
                    e["alive"] = False
                    e["t"] = 0.4
                    for it in e["items"][1:]:
                        self.canvas.delete(it)
                    self.canvas.coords(e["items"][0], e["x"], ey + eh - 10, e["x"] + ew, ey + eh)
                    self.score += 200
                    self.vy = -580.0
                    self.on_ground = False
                    self.update_hud()
                else:
                    self.die()
                    return
        for e in expired:
            self.enemies.remove(e)

    def die(self):
        if self.state != "play":
            return
        self.lives -= 1
        if self.lives <= 0:
            self.update_hud()
            self.state = "gameover"
            self.show_overlay("Игра окончена", [
                f"Очки: {self.score}",
                "Нажми R или Пробел, чтобы попробовать снова",
            ])
        else:
            self.load_level()
            self.update_hud()

    def win(self):
        if self.state != "play":
            return
        self.score += 1000
        self.update_hud()
        self.state = "win"
        self.show_overlay("Ура! Победа!", [
            "Кочья добрался до флага!",
            f"Очки: {self.score}     Монеты: {self.coins_total}",
            "Нажми R или Пробел, чтобы сыграть ещё раз",
        ])

    def render(self):
        self.canvas.xview_moveto(self.cam_x / WORLD_W)
        self._render_hero()
        for e in self.enemies:
            if e["alive"]:
                d = e["x"] - e["rx"]
                if d:
                    for it in e["items"]:
                        self.canvas.move(it, d, 0)
                    e["rx"] = e["x"]
        for coin in self.coins:
            if coin["taken"]:
                continue
            bob = math.sin(self.t * 4.0 + coin["phase"]) * 3.0
            d = bob - coin["bob"]
            if d:
                for it in coin["items"]:
                    self.canvas.move(it, 0, d)
                coin["bob"] = bob

    def _render_hero(self):
        x, y, w, h = self.px, self.py, self.pw, self.ph
        cx = x + w / 2
        f = self.facing
        c = self.canvas
        if not self.on_ground:
            off1, off2 = -4.0, 4.0
        elif abs(self.vx) > 25:
            off1 = math.sin(self.run_phase) * 6.0
            off2 = -off1
        else:
            off1 = off2 = 0.0
        fy = y + h - 4
        c.coords(self.h_feet1, cx - 9 + off1, fy - 3, cx - 1 + off1, fy + 4)
        c.coords(self.h_feet2, cx + 1 + off2, fy - 3, cx + 9 + off2, fy + 4)
        c.coords(self.h_body, x - 4, y, x + w + 4, y + h)
        ax, ay = cx - f * 4, y - 12
        c.coords(self.h_ant, cx, y + 2, ax, ay)
        c.coords(self.h_ball, ax - 5, ay - 5, ax + 5, ay + 5)
        ex_c = cx + f * 4
        ey_c = y + 12
        if self.t % 3.4 > 3.24:
            c.coords(self.h_eye1, ex_c - 11, ey_c - 1, ex_c - 1, ey_c + 1)
            c.coords(self.h_eye2, ex_c + 1, ey_c - 1, ex_c + 11, ey_c + 1)
            c.coords(self.h_pup1, ex_c - 8, ey_c - 1, ex_c - 6, ey_c + 1)
            c.coords(self.h_pup2, ex_c + 6, ey_c - 1, ex_c + 8, ey_c + 1)
        else:
            c.coords(self.h_eye1, ex_c - 11, ey_c - 7, ex_c - 1, ey_c + 7)
            c.coords(self.h_eye2, ex_c + 1, ey_c - 7, ex_c + 11, ey_c + 7)
            c.coords(self.h_pup1, ex_c - 8 + f * 2, ey_c - 3, ex_c - 3 + f * 2, ey_c + 4)
            c.coords(self.h_pup2, ex_c + 4 + f * 2, ey_c - 3, ex_c + 9 + f * 2, ey_c + 4)
        c.coords(self.h_cheek1, cx - 16 + f * 2, y + 20, cx - 8 + f * 2, y + 27)
        c.coords(self.h_cheek2, cx + 8 + f * 2, y + 20, cx + 16 + f * 2, y + 27)
        c.coords(self.h_smile, cx - 6 + f * 3, y + 19, cx + 6 + f * 3, y + 29)


def main():
    root = tk.Tk()
    Game(root)
    root.lift()
    root.focus_force()
    root.mainloop()


if __name__ == "__main__":
    main()
