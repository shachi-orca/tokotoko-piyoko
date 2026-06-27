"""
トコトコひよこ散歩 - グレードアップ版 v2.0
新機能:
  - かんたん / ふつう / むずかしい モード
  - ミッションシステム（毎プレイ3つ）
  - 進化ファンファーレ演出（フラッシュ＋テキスト）
  - BGM・SE（pygame があれば自動有効、なければ無音で動作）
  - スキン選択（無料3種）
  - 設定画面（フォントサイズ・音量）
"""

import random
import math
import tkinter as tk
import json
import os
from datetime import datetime

# ── pygame（任意）──────────────────────────────
try:
    import pygame
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    SOUND_OK = True
except Exception:
    SOUND_OK = False

# ── 定数 ──────────────────────────────────────
WIDTH, HEIGHT = 800, 400
FPS = 60
SAVE_FILE = "high_score.json"

# 難易度プリセット
DIFFICULTY = {
    "かんたん":  {"speed": 4,  "gravity": 0.45, "spawn_min": 130, "spawn_max": 200, "label_color": "#43A047"},
    "ふつう":    {"speed": 6,  "gravity": 0.65, "spawn_min": 80,  "spawn_max": 160, "label_color": "#FF9800"},
    "むずかしい":{"speed": 8,  "gravity": 0.80, "spawn_min": 50,  "spawn_max": 100, "label_color": "#E53935"},
}

# ミッション定義（condition は lambda(game) -> bool）
MISSION_POOL = [
    {"text": "100m 走り切ろう！",         "key": "dist_100",    "check": lambda g: g.distance >= 100},
    {"text": "クローバーを3個とろう！",    "key": "clover_3",    "check": lambda g: g.clover_count >= 3},
    {"text": "クローバーを5個とろう！",    "key": "clover_5",    "check": lambda g: g.clover_count >= 5},
    {"text": "スコア10点を超えよう！",     "key": "score_10",    "check": lambda g: g.score >= 10},
    {"text": "スコア20点を超えよう！",     "key": "score_20",    "check": lambda g: g.score >= 20},
    {"text": "スコア30点を超えよう！",     "key": "score_30",    "check": lambda g: g.score >= 30},
    {"text": "ひよこまで進化しよう！",     "key": "stage_3",     "check": lambda g: g.get_current_stage() >= 3},
    {"text": "鷲まで進化しよう！",         "key": "stage_6",     "check": lambda g: g.get_current_stage() >= 6},
    {"text": "不死鳥になろう！",           "key": "stage_10",    "check": lambda g: g.get_current_stage() >= 10},
    {"text": "200m 走り切ろう！",          "key": "dist_200",    "check": lambda g: g.distance >= 200},
    {"text": "10回ジャンプしよう！",       "key": "jump_10",     "check": lambda g: g.jump_total >= 10},
    {"text": "30回ジャンプしよう！",       "key": "jump_30",     "check": lambda g: g.jump_total >= 30},
]

# スキン定義（ボディカラーだけ変える簡易版）
SKINS = {
    "ノーマル": {"body": "#FFEB3B", "accent": "#FF9800", "eye": "#000000"},
    "くろひよこ": {"body": "#263238", "accent": "#546E7A", "eye": "#FFFFFF"},
    "さくらひよこ": {"body": "#F8BBD0", "accent": "#E91E63", "eye": "#880E4F"},
}


# ── 描画ヘルパー（流麗なフェザー/フレーム・稲妻ライン）──
def _blade(cv, sx, sy, ang, length, width, fill, outline="", bow=0.0, tag="c"):
    """付け根(sx,sy)から伸びる、しなやかな葉/炎状のブレードを描く。"""
    tx = sx + math.cos(ang) * length
    ty = sy + math.sin(ang) * length
    pax = math.cos(ang + math.pi / 2)
    pay = math.sin(ang + math.pi / 2)
    px, py = pax * width, pay * width
    mx = sx + math.cos(ang) * length * 0.5 + pax * bow
    my = sy + math.sin(ang) * length * 0.5 + pay * bow
    cv.create_polygon(sx + px, sy + py, mx + px * 0.45, my + py * 0.45, tx, ty,
                      mx - px * 0.45, my - py * 0.45, sx - px, sy - py,
                      fill=fill, outline=outline, width=1, smooth=True, tags=tag)


def _bolt(cv, x1, y1, x2, y2, col, w, tag="c"):
    """ジグザグに折れる稲妻ラインを描く。"""
    mx = (x1 + x2) / 2 + (y2 - y1) * 0.12
    my = (y1 + y2) / 2 + (x1 - x2) * 0.12
    cv.create_line(x1, y1, mx, my, x2, y2, fill=col, width=w, tags=tag)


def _glowbolt(cv, x1, y1, x2, y2, glow, core, tag="c"):
    """発光（太）＋芯（細）の二重稲妻。"""
    _bolt(cv, x1, y1, x2, y2, glow, 5, tag)
    _bolt(cv, x1, y1, x2, y2, core, 2, tag)


def _zigbolt(cv, x1, y1, x2, y2, glow, core, seed=0, segs=4, jag=5, tag="c"):
    """複数折れの本物寄りギザギザ稲妻（発光＋芯の二重）。"""
    pts = [(x1, y1)]
    for i in range(1, segs):
        t = i / segs
        px = x1 + (x2 - x1) * t
        py = y1 + (y2 - y1) * t
        side = 1 if (seed + i) % 2 == 0 else -1
        off = jag * side * (0.6 + 0.4 * math.sin(seed + i * 1.7))
        nx = -(y2 - y1)
        ny = (x2 - x1)
        nlen = math.hypot(nx, ny) or 1
        pts.append((px + nx / nlen * off, py + ny / nlen * off))
    pts.append((x2, y2))
    flat = [c for p in pts for c in p]
    cv.create_line(*flat, fill=glow, width=5, tags=tag)
    cv.create_line(*flat, fill=core, width=2, tags=tag)


# 雷鳥パレット（通常＝青 / フルチャージ＝締まった金）
THUNDER_BLUE = dict(wd="#0D47A1", wm="#1E88E5", wl="#64B5F6", body="#0A2472",
                    belly="#E1F5FE", edge="#00E5FF", glow="#7FDBFF", elec="#FFF200",
                    rim="#05173A", core="#1565C0", head="#1565C0")
THUNDER_GOLD = dict(wd="#FF8C00", wm="#FFD700", wl="#FFF8DC", body="#FFC400",
                    belly="#FFFDE7", edge="#FFFFFF", glow="#FFE57F", elec="#FFFFFF",
                    rim="#9A4D00", core="#FF8C00", head="#FFD700")


# ── サウンドヘルパー ──────────────────────────
class SoundManager:
    def __init__(self, volume: float = 0.5):
        self.enabled = SOUND_OK
        self.volume = volume
        self._sounds: dict = {}
        if self.enabled:
            self._generate_sounds()

    def _make_tone(self, freq: float, duration_ms: int, vol: float = 0.5, wave: str = "sine"):
        if not self.enabled:
            return None
        try:
            import numpy as np
            sr = 44100
            n = int(sr * duration_ms / 1000)
            t = np.linspace(0, duration_ms / 1000, n, endpoint=False)
            if wave == "square":
                data = np.sign(np.sin(2 * math.pi * freq * t))
            else:
                data = np.sin(2 * math.pi * freq * t)
            fade = np.linspace(1, 0, n)
            mono = (data * fade * vol * 32767).astype(np.int16)
            # shape と dtype を明示的に保証
            stereo = np.ascontiguousarray(
                np.stack([mono, mono], axis=1), dtype=np.int16
            )
            sound = pygame.sndarray.make_sound(stereo)
            return sound
        except Exception as e:
            print(f"[SoundManager] トーン生成失敗 freq={freq}: {e}")
            return None

    def _generate_sounds(self):
        self._sounds["jump"]     = self._make_tone(440, 80,  0.3)
        self._sounds["evolve"]   = self._make_tone(880, 300, 0.5)
        self._sounds["clover"]   = self._make_tone(660, 100, 0.3)
        self._sounds["gameover"] = self._make_tone(220, 400, 0.4, "square")
        self._sounds["mission"]  = self._make_tone(990, 200, 0.4)
        # 起動時に失敗したものをログ表示
        for name, s in self._sounds.items():
            if s is None:
                print(f"[SoundManager] '{name}' の生成に失敗しました")

    def play(self, name: str):
        if not self.enabled:
            return
        s = self._sounds.get(name)
        if s:
            try:
                s.set_volume(self.volume)
                s.play()
            except Exception as e:
                print(f"[SoundManager] 再生失敗 '{name}': {e}")

    def set_volume(self, v: float):
        self.volume = max(0.0, min(1.0, v))

    # pygame を使って純粋トーンの Sound を生成（外部ファイル不要）
    def _make_tone(self, freq: float, duration_ms: int, vol: float = 0.5, wave: str = "sine") -> "pygame.mixer.Sound | None":
        if not self.enabled:
            return None
        try:
            import numpy as np
            sr = 44100
            n = int(sr * duration_ms / 1000)
            t = np.linspace(0, duration_ms / 1000, n, endpoint=False)
            if wave == "sine":
                data = np.sin(2 * math.pi * freq * t)
            elif wave == "square":
                data = np.sign(np.sin(2 * math.pi * freq * t))
            else:
                data = np.sin(2 * math.pi * freq * t)
            fade = np.linspace(1, 0, n)
            data = (data * fade * vol * 32767).astype(np.int16)
            stereo = np.column_stack([data, data])
            return pygame.sndarray.make_sound(stereo)
        except Exception:
            return None

    def _generate_sounds(self):
        # ジャンプ：短い上昇音
        self._sounds["jump"] = self._make_tone(440, 80, 0.3)
        # 進化：ファンファーレ風（高い音）
        self._sounds["evolve"] = self._make_tone(880, 300, 0.5)
        # クローバー取得
        self._sounds["clover"] = self._make_tone(660, 100, 0.3)
        # ゲームオーバー
        self._sounds["gameover"] = self._make_tone(220, 400, 0.4, "square")
        # ミッション達成
        self._sounds["mission"] = self._make_tone(990, 200, 0.4)

    def play(self, name: str):
        if not self.enabled:
            return
        s = self._sounds.get(name)
        if s:
            try:
                s.set_volume(self.volume)
                s.play()
            except Exception:
                pass

    def set_volume(self, v: float):
        self.volume = max(0.0, min(1.0, v))


# ── メインゲームクラス ────────────────────────
class PiyokoGame:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("トコトコひよこ散歩 v2.0")
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT,
                                bg="#f7f7f7", highlightthickness=0)
        self.canvas.pack()

        # 設定
        self.difficulty_key = "ふつう"
        self.skin_key = "ノーマル"
        self.font_scale = 1        # 1 or 1.3（大きい文字）
        self.sound = SoundManager(volume=0.5)

        # 背景オブジェクト
        self.item_w, self.item_h = 20, 20
        self.clouds = [[200, 80], [600, 50], [900, 100]]
        self.grasses = [[100, 330], [300, 330], [500, 330], [700, 330], [900, 330]]
        self.frame_count = 0
        self.game_speed = 6

        # ミッション
        self.active_missions: list[dict] = []
        self.mission_done_flash = 0      # ミッション達成フラッシュタイマー
        self.mission_done_text = ""

        # 進化演出
        self.evolve_timer = 0
        self.evolve_stage = 0

        self.load_ranking()
        self.reset_game_variables()   # 全ゲーム変数を初期化しておく
        self.game_state = "title"
        self.menu_index = 0

        self.root.bind("<KeyPress>",   self.handle_key_press)
        self.root.bind("<KeyRelease>", self.handle_key_release)

        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=3)
        self.reset_btn = tk.Button(btn_frame, text="ランキングをリセット",
                                   command=self.reset_ranking,
                                   bg="#d9534f", fg="white", relief="flat", padx=8)
        self.reset_btn.pack(side="left", padx=6)

        self.game_loop()

    # ── ランキング ──────────────────────────────
    def load_ranking(self):
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.ranking = data.get("ranking", [])
            except Exception:
                self.ranking = []
        else:
            self.ranking = []
        self.fill_empty_slots()

    def fill_empty_slots(self):
        while len(self.ranking) < 5:
            self.ranking.append({"high_score": 0, "distance": 0, "score": 0,
                                  "char_stage": 0, "date": "----/--/--",
                                  "difficulty": "ふつう"})

    def save_ranking(self):
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump({"ranking": self.ranking}, f, ensure_ascii=False, indent=4)

    def reset_ranking(self):
        self.ranking = []
        self.fill_empty_slots()
        self.save_ranking()

    # ── ステージ名 ─────────────────────────────
    def get_stage_name(self, n):
        names = ["たまご","ひび割れ卵","半たま","ひよこ","羽ひよこ","にわとり",
                 "鷲","フクロウ","七色鳥","雷鳥","不死鳥"]
        return names[n] if 0 <= n < len(names) else "未知の鳥"

    def get_current_stage(self):
        s = self.score
        thresholds = [(45,10),(40,9),(35,8),(30,7),(25,6),(20,5),(15,4),(10,3),(5,2),(1,1)]
        for t, st in thresholds:
            if s >= t:
                return st
        return 0

    # ── ミッション ──────────────────────────────
    def pick_missions(self):
        pool = [m for m in MISSION_POOL]
        random.shuffle(pool)
        self.active_missions = [dict(m, done=False) for m in pool[:3]]

    def check_missions(self):
        for m in self.active_missions:
            if not m["done"] and m["check"](self):
                m["done"] = True
                self.mission_done_text = f"✔ {m['text']}"
                self.mission_done_flash = 90
                self.sound.play("mission")

    # ── ゲーム変数リセット ──────────────────────
    def reset_game_variables(self):
        diff = DIFFICULTY[self.difficulty_key]
        self.game_speed = diff["speed"]
        self.base_gravity = diff["gravity"]

        self.dino_x = 60
        self.dino_y = 300
        self.dino_w, self.dino_h = 24, 30
        self.is_jumping = False
        self.jump_speed = 12
        self.current_jump_speed = 0
        self.gravity = self.base_gravity
        self.jump_count = 0
        self.jump_total = 0         # ミッション用
        self.space_pressed = False
        self.down_pressed = False

        self.obstacles = []
        self.items = []
        self.item_spawn_timer = 0
        self.spawn_timer = 0
        self.score = 0
        self.distance = 0
        self.clover_count = 0       # ミッション用
        self.has_shield = False

        # 進化演出
        self.evolve_timer = 0
        self.evolve_stage = -1
        self.prev_stage = 0

        # 不死鳥
        self.phoenix_lives = 2
        self.phoenix_invincible = 0
        self.phoenix_revive_effect = 0
        self.flame_charge = 0
        self.flame_max = 180
        self.flame_effect_timer = 0
        self.flame_target_x = 0
        self.flame_particles = []

        # 雷鳥
        self.thunder_charge = 0
        self.thunder_max = 200
        self.thunder_effect_timer = 0
        self.thunder_target_x = 0
        self.lightning_flash = 0
        self.static_sparks = []

        # 鷲
        self.eagle_charge = 0
        self.eagle_charge_max = 220
        self.eagle_strike_timer = 0
        self.eagle_dive_active = False
        self.eagle_dive_speed = 0
        self.eagle_impact_timer = 0
        self.eagle_wind_particles = []
        self.eagle_landing_y = 0

        # フクロウ
        self.owl_charge = 0
        self.owl_charge_max = 200
        self.owl_slowmo_timer = 0
        self.owl_warning_obs = None
        self.owl_ink_timer = 0
        self.owl_charm_timer = 0
        self.owl_eye_flash = 0
        self.owl_predict_timer = 0

        self.stars = [[random.randint(0, WIDTH), random.randint(20, 150)] for _ in range(15)]
        self.shooting_stars = [[random.randint(WIDTH, WIDTH+400), random.randint(10, 120),
                                 random.randint(12, 20)] for _ in range(3)]

        self.pick_missions()

    # ── キー入力 ───────────────────────────────
    def handle_key_press(self, event):
        key = event.keysym

        if self.game_state == "title":
            menu_len = 5  # スタート・難易度・スキン・遊び方・ランキング
            if key in ["Up", "KP_Up"]:   self.menu_index = (self.menu_index - 1) % menu_len
            elif key in ["Down", "KP_Down"]: self.menu_index = (self.menu_index + 1) % menu_len
            elif key in ["Return", "space"]:
                if self.menu_index == 0:
                    self.reset_game_variables()
                    self.game_state = "playing"
                    self.space_pressed = False   # スタートキーをジャンプに誤認させない
                elif self.menu_index == 1:
                    keys = list(DIFFICULTY.keys())
                    idx = keys.index(self.difficulty_key)
                    self.difficulty_key = keys[(idx + 1) % len(keys)]
                elif self.menu_index == 2:
                    keys = list(SKINS.keys())
                    idx = keys.index(self.skin_key)
                    self.skin_key = keys[(idx + 1) % len(keys)]
                elif self.menu_index == 3:
                    self.game_state = "how_to_play"
                elif self.menu_index == 4:
                    self.game_state = "leaderboard"

        # 修正後
        elif self.game_state == "playing":
            if key == "space":
                self.space_pressed = True
                cs = self.get_current_stage()
                if cs >= 9:
                    if self.jump_count < 3:
                        self._do_jump()
                elif cs >= 6:
                    if self.jump_count < 2:
                        self._do_jump()
                else:
                    if self.jump_count == 0:
                        self._do_jump()
            elif key in ["Down", "s", "S"]:
                self.down_pressed = True
                if self.get_current_stage() == 6 and self.is_jumping and not self.eagle_dive_active:
                    self.eagle_dive_active = True
                    self.eagle_dive_speed = 18

        elif self.game_state == "gameover":
            if key in ["r", "R"]:   self.reset_game_variables(); self.game_state = "playing"
            elif key in ["b", "B"]: self.game_state = "title"
        elif self.game_state in ["how_to_play", "leaderboard"]:
            if key in ["b", "B", "Escape"]: self.game_state = "title"

    def _do_jump(self):
        self.is_jumping = True
        self.current_jump_speed = self.jump_speed
        self.jump_count += 1
        self.jump_total += 1
        self.sound.play("jump")

    def handle_key_release(self, event):
        if event.keysym == "space" and self.game_state == "playing":
            self.space_pressed = False
        if event.keysym in ["Down", "s", "S"]:
            self.down_pressed = False

    # ── ゲームループ ────────────────────────────
    def game_loop(self):
        self.frame_count += 1
        if self.game_state == "playing":
            self.update_playing_logic()
        else:
            self.update_background_only()
        self.draw_screen()
        self.root.after(int(1000 / FPS), self.game_loop)

    # ── 背景のみ更新 ────────────────────────────
    def update_background_only(self):
        for cloud in self.clouds:
            cloud[0] -= self.game_speed * 0.2
            if cloud[0] < -80: cloud[0] = WIDTH + 50; cloud[1] = random.randint(40, 120)
        for grass in self.grasses:
            grass[0] -= self.game_speed
            if grass[0] < -40: grass[0] = WIDTH + random.randint(10, 50)

    # ── プレイ中の更新 ──────────────────────────
    # 修正後
    def update_playing_logic(self):
        # 進化演出中もカウントダウンだけして処理は続行
        if self.evolve_timer > 0:
            self.evolve_timer -= 1

        diff = DIFFICULTY[self.difficulty_key]
        self.distance += self.game_speed / 10
        self.gravity = self.base_gravity
        cs = self.get_current_stage()

        # 進化検知
        if cs > self.prev_stage:
            self.prev_stage = cs
            self.evolve_timer = 48  # 0.8 秒止める
            self.evolve_stage = cs
            self.sound.play("evolve")

        size_map = {
            10:(52,52,278), 9:(46,46,284), 8:(46,46,284),
            7:(44,44,286),  6:(44,44,286), 5:(40,40,290),
            4:(38,38,292),  3:(24,30,300), 2:(26,32,298),
            1:(24,30,300),  0:(24,30,300)
        }
        self.dino_w, self.dino_h, ground_y = size_map.get(cs, (24, 30, 300))
        if cs == 4: self.gravity = self.base_gravity * 0.92

        # 鷲の急降下
        if cs == 6 and self.eagle_dive_active:
            self.dino_y += self.eagle_dive_speed
            self.eagle_dive_speed = min(self.eagle_dive_speed + 2, 30)
            if self.dino_y >= ground_y:
                self.dino_y = ground_y
                self.eagle_dive_active = False
                self.is_jumping = False
                self.jump_count = 0
                self.eagle_landing_y = ground_y
                self.eagle_impact_timer = 25
                for obs in self.obstacles[:]:
                    if abs(obs[0] - self.dino_x) < 120:
                        self.obstacles.remove(obs)
                for _ in range(16):
                    angle = random.uniform(0, math.pi * 2)
                    spd = random.uniform(5, 14)
                    self.eagle_wind_particles.append([
                        self.dino_x + self.dino_w // 2, ground_y + self.dino_h // 2,
                        random.uniform(6, 14), random.randint(12, 22),
                        math.cos(angle) * spd, math.sin(angle) * spd,
                        random.choice(["#B0BEC5","#ECEFF1","#78909C","#CFD8DC"])
                    ])
        elif self.is_jumping:
            if cs == 6 and self.jump_count == 2 and self.space_pressed and self.current_jump_speed < 0:
                self.dino_y -= self.current_jump_speed * 0.3
            else:
                self.dino_y -= self.current_jump_speed
            self.current_jump_speed -= self.gravity
            if self.dino_y >= ground_y:
                self.dino_y = ground_y
                self.is_jumping = False
                self.jump_count = 0
        else:
            self.dino_y = ground_y

        self.update_background_only()

        # 星（高スコア帯）
        if self.score >= 50:
            for star in self.stars:
                star[0] -= self.game_speed * 0.1
                if star[0] < -10: star[0], star[1] = WIDTH + 10, random.randint(20, 150)
        if self.score >= 100:
            for s in self.shooting_stars:
                s[0] -= s[2]; s[1] -= s[2] * 0.2
                if s[0] < -50: s[0], s[1] = WIDTH + random.randint(50, 300), random.randint(100, HEIGHT)

        # クローバー（アイテム）
        self.item_spawn_timer += 1
        if self.item_spawn_timer > random.randint(150, 250):
            self.items.append([WIDTH, random.randint(180, 240)])
            self.item_spawn_timer = 0
        for item in self.items[:]:
            item[0] -= self.game_speed
            if (self.dino_x < item[0] + self.item_w and self.dino_x + self.dino_w > item[0] and
                    self.dino_y < item[1] + self.item_h and self.dino_y + self.dino_h > item[1]):
                self.items.remove(item)
                self.score += 3
                self.clover_count += 1
                self.sound.play("clover")
                continue
            if item[0] < -20:
                self.items.remove(item)

        # 障害物スポーン
        self.spawn_timer += 1
        diff_d = DIFFICULTY[self.difficulty_key]
        if cs < 5:
            spawn_interval = max(diff_d["spawn_min"],
                                 random.randint(diff_d["spawn_min"], diff_d["spawn_max"]) - int(self.game_speed))
        else:
            spawn_interval = max(diff_d["spawn_min"] // 2,
                                 random.randint(diff_d["spawn_min"] // 2, diff_d["spawn_max"] // 2) - int(self.game_speed))
        if self.spawn_timer > spawn_interval:
            pool = ["normal"]
            if self.score >= 30: pool.append("boiled")
            if self.score >= 40: pool.append("uzura")
            if self.score >= 60: pool.append("flying")
            t = random.choice(pool)
            if   t == "normal":  self.obstacles.append([WIDTH, 304, "normal",  20, 26, 1.0])
            elif t == "boiled":  self.obstacles.append([WIDTH, 290, "boiled",  32, 40, 0.8])
            elif t == "uzura":   self.obstacles.append([WIDTH, 314, "uzura",   14, 16, 1.6])
            elif t == "flying":  self.obstacles.append([WIDTH, 220, "flying",  20, 20, 1.1])
            self.spawn_timer = 0

        # 鷲固有
        if cs == 6:
            if self.eagle_charge < self.eagle_charge_max: self.eagle_charge += 1
            if self.eagle_impact_timer > 0: self.eagle_impact_timer -= 1
            for p in self.eagle_wind_particles[:]:
                p[0] += p[4]; p[1] += p[5]; p[5] += 0.4
                p[3] -= 1; p[2] = max(0, p[2] - 0.5)
                if p[3] <= 0: self.eagle_wind_particles.remove(p)
            for obs in self.obstacles:
                if self.dino_x + self.dino_w < obs[0] < self.dino_x + 180:
                    obs[5] = max(0.4, obs[5] - 0.01)
            if self.eagle_charge >= self.eagle_charge_max:
                for obs in self.obstacles[:]:
                    if self.dino_x < obs[0] < self.dino_x + 400:
                        self.obstacles.remove(obs)
                self.eagle_charge = 0
                self.eagle_strike_timer = 30
            if self.eagle_strike_timer > 0: self.eagle_strike_timer -= 1

        # フクロウ固有
        if cs == 7:
            if self.owl_charge < self.owl_charge_max: self.owl_charge += 1
            visible = [o for o in self.obstacles if o[0] > self.dino_x]
            self.owl_warning_obs = min(visible, key=lambda o: o[0]) if visible else None
            self.owl_predict_timer = (self.owl_predict_timer + 1) % 20
            self.owl_ink_timer += 1
            if self.owl_ink_timer > 160:
                self.owl_ink_timer = 0
                for obs in self.obstacles:
                    if obs[0] > self.dino_x and len(obs) == 6:
                        obs.append(True); break
            if self.owl_charge >= self.owl_charge_max:
                self.owl_slowmo_timer = 120
                self.owl_charm_timer = 90
                self.owl_charge = 0
                self.owl_eye_flash = 20
            if self.owl_slowmo_timer > 0: self.owl_slowmo_timer -= 1
            if self.owl_charm_timer > 0:
                for obs in self.obstacles:
                    obs[5] = max(-2.0, obs[5] - 0.15)
                self.owl_charm_timer -= 1
            if self.owl_eye_flash > 0: self.owl_eye_flash -= 1

        # 雷鳥固有
        if cs == 9:
            if self.thunder_charge < self.thunder_max: self.thunder_charge += 1
            charge_ratio = self.thunder_charge / self.thunder_max
            if random.random() < charge_ratio * 0.35:
                angle = random.uniform(0, math.pi * 2)
                r = random.uniform(20, 34)
                cx = self.dino_x + self.dino_w // 2
                cy = self.dino_y + self.dino_h // 2
                self.static_sparks.append([
                    cx + math.cos(angle) * r, cy + math.sin(angle) * r,
                    random.randint(6, 14),
                    random.choice(["#00E5FF","#40C4FF","#E0F7FA","#B2EBF2","#FFFFFF"]),
                    random.uniform(-2.5, 2.5), random.uniform(-3.0, 0.5)
                ])
            for sp in self.static_sparks[:]:
                sp[0] += sp[4]; sp[1] += sp[5]; sp[2] -= 1
                if sp[2] <= 0: self.static_sparks.remove(sp)
            if self.thunder_charge >= self.thunder_max:
                for obs in self.obstacles:
                    if self.dino_x < obs[0] < self.dino_x + 300:
                        self.thunder_target_x = obs[0] + obs[3] // 2
                        self.thunder_effect_timer = 15
                        self.lightning_flash = 3
                        self.obstacles.remove(obs)
                        self.thunder_charge = 0
                        self.static_sparks.clear()
                        break
        else:
            self.static_sparks.clear()

        if self.thunder_effect_timer > 0: self.thunder_effect_timer -= 1

        # 不死鳥固有
        if cs == 10:
            if self.flame_charge < self.flame_max: self.flame_charge += 1
        if self.flame_effect_timer > 0: self.flame_effect_timer -= 1
        for p in self.flame_particles[:]:
            p[0] += p[4]; p[1] += p[5]; p[5] -= 0.3; p[3] -= 1; p[2] = max(0, p[2] - 8)
            if p[3] <= 0: self.flame_particles.remove(p)
        if cs == 10 and self.flame_charge >= self.flame_max:
            for obs in self.obstacles:
                if self.dino_x < obs[0] < self.dino_x + 350:
                    self.flame_target_x = obs[0] + obs[3] // 2
                    self.flame_effect_timer = 20
                    self.obstacles.remove(obs)
                    self.flame_charge = 0
                    fx, fy = self.dino_x + self.dino_w, self.dino_y + self.dino_h // 2
                    for _ in range(18):
                        spd = random.uniform(8, 16)
                        ang = random.uniform(-0.4, 0.4)
                        self.flame_particles.append([
                            fx, fy, random.randint(8, 20), random.randint(12, 22),
                            spd, spd * ang,
                            random.choice(["#FF1744","#FF6D00","#FFEA00","#FF3D00","#FF9100"])
                        ])
                    break

        if self.phoenix_invincible > 0: self.phoenix_invincible -= 1
        if self.phoenix_revive_effect > 0: self.phoenix_revive_effect -= 1

        # 障害物移動・衝突判定
        slow_factor = 0.4 if (cs == 7 and self.owl_slowmo_timer > 0) else 1.0
        for obs in self.obstacles[:]:
            obs[0] -= self.game_speed * obs[5] * slow_factor
            if obs[0] + obs[3] < 0:
                self.obstacles.remove(obs)
                self.score += 1
                if self.score % 5 == 0: self.game_speed += 0.4
                continue
            if len(obs) > 6 and obs[6] is True:
                continue
            hit = (self.dino_x < obs[0] + obs[3] and self.dino_x + self.dino_w > obs[0] and
                   self.dino_y < obs[1] + obs[4] and self.dino_y + self.dino_h > obs[1])
            if not hit: continue
            if self.phoenix_invincible > 0:
                pass
            elif cs == 10 and self.phoenix_lives > 0:
                self.obstacles.remove(obs)
                self.phoenix_lives -= 1
                self.phoenix_invincible = 90
                self.phoenix_revive_effect = 60
                for _ in range(24):
                    angle = random.uniform(0, 6.28)
                    spd = random.uniform(4, 12)
                    self.flame_particles.append([
                        self.dino_x + self.dino_w // 2, self.dino_y + self.dino_h // 2,
                        random.randint(10, 24), random.randint(15, 28),
                        math.cos(angle) * spd, math.sin(angle) * spd,
                        random.choice(["#FF1744","#FF6D00","#FFEA00","#FF3D00","#FF9100"])
                    ])
            elif self.has_shield:
                self.obstacles.remove(obs)
                self.score = 75
                self.has_shield = False
            else:
                self._do_gameover(cs)
                return

        # ミッションチェック
        self.check_missions()
        if self.mission_done_flash > 0: self.mission_done_flash -= 1

    def _do_gameover(self, cs):
        self.sound.play("gameover")
        self.game_state = "gameover"
        result = int(self.distance) * self.score
        recs = [r for r in self.ranking if r["high_score"] > 0]
        recs.append({
            "high_score": result, "distance": int(self.distance),
            "score": self.score, "char_stage": cs,
            "date": datetime.now().strftime("%m/%d %H:%M"),
            "difficulty": self.difficulty_key
        })
        recs.sort(key=lambda x: x["high_score"], reverse=True)
        self.ranking = recs[:5]
        self.fill_empty_slots()
        self.save_ranking()

    # ════════════════════════════════════════════
    #  描画ヘルパー
    # ════════════════════════════════════════════
    def _fs(self, base: int) -> int:
        """フォントスケール適用"""
        return int(base * self.font_scale)

    def draw_character(self, x, y, stage, frame, is_jumping,
                       space_pressed, current_jump_speed, has_shield,
                       is_background=False):
        tag = "bg_char" if is_background else "char"
        leg_o1 = 4 if not is_jumping and (frame // 6) % 2 == 0 else 0
        leg_o2 = 4 if not is_jumping and (frame // 6) % 2 != 0 else 0

        sk = SKINS[self.skin_key]
        c_white  = "#E0E0E0"  if is_background else "#FFFFFF"
        c_gray   = "#B0BEC5"  if is_background else "#757575"
        c_yellow = "#FFF9C4"  if is_background else sk["body"]
        c_orange = "#FFE0B2"  if is_background else sk["accent"]
        c_red    = "#FFCDD2"  if is_background else "#E53935"
        c_eye    = "#757575"  if is_background else sk["eye"]

        if stage == 0:
            self.canvas.create_oval(x,y,x+24,y+30,fill=c_white,outline=c_gray,width=3,tags=tag)
        elif stage == 1:
            self.canvas.create_oval(x,y,x+24,y+30,fill=c_white,outline=c_gray,width=3,tags=tag)
            self.canvas.create_line(x,y+17,x+5,y+14,x+10,y+19,x+15,y+14,x+20,y+19,x+24,y+16,
                                    fill=c_gray,width=2,tags=tag)
        elif stage == 2:
            self.canvas.create_oval(x,y+12,x+26,y+32,fill=c_white,outline=c_gray,width=2,tags=tag)
            self.canvas.create_oval(x+2,y,x+24,y+20,fill=c_yellow,outline=c_orange,width=1,tags=tag)
            self.canvas.create_oval(x+14,y+6,x+17,y+9,fill=c_eye,outline="",tags=tag)
            self.canvas.create_polygon(x+20,y+8,x+25,y+11,x+20,y+14,fill=c_orange,outline="",tags=tag)
        elif stage == 3:
            self.canvas.create_line(x+10,y+28,x+10,y+34+leg_o1,fill=c_orange,width=2,tags=tag)
            self.canvas.create_line(x+20,y+28,x+20,y+34+leg_o2,fill=c_orange,width=2,tags=tag)
            self.canvas.create_oval(x,y,x+30,y+30,fill=c_yellow,outline=c_orange,width=1,tags=tag)
            self.canvas.create_oval(x+18,y+8,x+22,y+12,fill=c_eye,outline="",tags=tag)
            self.canvas.create_polygon(x+24,y+10,x+30,y+13,x+24,y+16,fill=c_orange,outline="",tags=tag)
        elif stage == 4:
            wing_offset = 3 if (frame // 4) % 2 == 0 else -3
            self.canvas.create_oval(x-4,y+14+wing_offset,x+6,y+24+wing_offset,
                                    fill=c_yellow,outline=c_orange,width=1,tags=tag)
            self.canvas.create_line(x+13,y+35,x+13,y+43+leg_o1,fill=c_orange,width=3,tags=tag)
            self.canvas.create_line(x+25,y+35,x+25,y+43+leg_o2,fill=c_orange,width=3,tags=tag)
            self.canvas.create_oval(x,y,x+38,y+38,fill=c_yellow,outline=c_orange,width=1,tags=tag)
            self.canvas.create_oval(x+23,y+10,x+28,y+15,fill=c_eye,outline="",tags=tag)
            self.canvas.create_polygon(x+30,y+13,x+38,y+17,x+30,y+21,fill=c_orange,outline="",tags=tag)
        elif stage == 5:
            self.canvas.create_oval(x+16,y-6,x+24,y+2,fill=c_red,outline="",tags=tag)
            self.canvas.create_line(x+14,y+38,x+14,y+45+leg_o1,fill=c_orange,width=2,tags=tag)
            self.canvas.create_line(x+26,y+38,x+26,y+45+leg_o2,fill=c_orange,width=2,tags=tag)
            self.canvas.create_oval(x,y,x+40,y+40,fill=c_white,outline=c_gray,width=1,tags=tag)
            self.canvas.create_oval(x+26,y+10,x+30,y+14,fill=c_eye,outline="",tags=tag)
            self.canvas.create_polygon(x+36,y+12,x+43,y+16,x+36,y+20,fill=c_orange,outline="",tags=tag)
        elif stage == 6:
            wb = math.sin(frame * 0.18) * 9
            dive = self.eagle_dive_active if not is_background else False
            wing_spread = 0 if dive else 1
            lwy = int(wb * wing_spread); rwy = -int(wb * wing_spread)
            self.canvas.create_polygon(x+14,y+42,x+8,y+62,x+15,y+56,x+22,y+66,x+23,y+42,
                                       fill="#3E2723",outline="",tags=tag)
            self.canvas.create_polygon(x+21,y+42,x+22,y+66,x+29,y+56,x+36,y+62,x+30,y+42,
                                       fill="#4E342E",outline="",tags=tag)
            self.canvas.create_polygon(x+19,y+44,x+17,y+70,x+22,y+60,x+27,y+70,x+25,y+44,
                                       fill="#5D4037",outline="",tags=tag)
            self.canvas.create_polygon(x+6,y+24,x-60,y-4+lwy,x-68,y+8+lwy,x-50,y+28+lwy,
                                       x-24,y+40,x+4,y+38,fill="#3E2723",outline="#2E1B12",width=1,tags=tag)
            self.canvas.create_polygon(x+6,y+24,x-38,y+2+lwy,x-52,y+18+lwy,x-30,y+38,x+4,y+36,
                                       fill="#4E342E",outline="",tags=tag)
            self.canvas.create_polygon(x+6,y+22,x-16,y+10+lwy,x-26,y+24+lwy,x-10,y+36,
                                       fill="#6D4C41",outline="",tags=tag)
            for fi in range(4):
                fx = x-42-fi*6; fy = y+4+fi*5+lwy
                self.canvas.create_polygon(fx,fy,fx-6,fy+10,fx+2,fy+8,fill="#2E1B12",outline="",tags=tag)
            self.canvas.create_polygon(x+38,y+24,x+104,y-4+rwy,x+112,y+8+rwy,x+94,y+28+rwy,
                                       x+68,y+40,x+40,y+38,fill="#3E2723",outline="#2E1B12",width=1,tags=tag)
            self.canvas.create_polygon(x+38,y+24,x+82,y+2+rwy,x+96,y+18+rwy,x+74,y+38,x+40,y+36,
                                       fill="#4E342E",outline="",tags=tag)
            self.canvas.create_polygon(x+38,y+22,x+60,y+10+rwy,x+70,y+24+rwy,x+54,y+36,
                                       fill="#6D4C41",outline="",tags=tag)
            for fi in range(4):
                fx = x+86+fi*6; fy = y+4+fi*5+rwy
                self.canvas.create_polygon(fx,fy,fx+6,fy+10,fx-2,fy+8,fill="#2E1B12",outline="",tags=tag)
            self.canvas.create_polygon(x+6,y+2,x+38,y+2,x+44,y+20,x+42,y+42,
                                       x+22,y+46,x+2,y+42,x+0,y+20,
                                       fill="#4E342E",outline="#2E1B12",width=1,smooth=True,tags=tag)
            self.canvas.create_polygon(x+22,y+10,x+8,y+42,x+36,y+42,fill="#EFEBE9",outline="",tags=tag)
            self.canvas.create_polygon(x+22,y+16,x+13,y+40,x+31,y+40,fill="#FFFFFF",outline="",tags=tag)
            self.canvas.create_line(x+16,y+14,x+12,y+38,fill="#8D6E63",width=1,tags=tag)
            self.canvas.create_line(x+28,y+14,x+32,y+38,fill="#8D6E63",width=1,tags=tag)
            self.canvas.create_polygon(x+12,y-2,x+36,y-2,x+38,y+14,x+28,y+18,x+16,y+18,x+6,y+14,
                                       fill="#5D4037",outline="#3E2723",width=1,smooth=True,tags=tag)
            self.canvas.create_polygon(x+24,y-2,x+18,y-20,x+26,y-14,x+30,y-22,x+28,y-2,
                                       fill="#3E2723",outline="",tags=tag)
            self.canvas.create_line(x+10,y+4,x+20,y+2,fill="#2E1B12",width=2,tags=tag)
            self.canvas.create_polygon(x+10,y+2,x+22,y+0,x+22,y+10,x+10,y+12,
                                       fill="#3E2723",outline="",tags=tag)
            self.canvas.create_oval(x+11,y+2,x+21,y+12,fill="#FFB300",outline="#E65100",width=1,tags=tag)
            self.canvas.create_oval(x+14,y+3,x+18,y+11,fill="#1A0A00",outline="",tags=tag)
            self.canvas.create_oval(x+14,y+3,x+16,y+6,fill="#FFFFFF",outline="",tags=tag)
            self.canvas.create_polygon(x+22,y+2,x+40,y+5,x+38,y+9,x+28,y+10,x+22,y+8,
                                       fill="#E65100",outline="#BF360C",width=1,tags=tag)
            self.canvas.create_polygon(x+36,y+8,x+42,y+12,x+34,y+12,fill="#BF360C",outline="",tags=tag)
            self.canvas.create_polygon(x+22,y+8,x+34,y+10,x+22,y+13,fill="#FF8F00",outline="",tags=tag)
            self.canvas.create_line(x+12,y+44,x+8,y+54+leg_o1,fill="#5D4037",width=3,tags=tag)
            self.canvas.create_line(x+8,y+54+leg_o1,x+2,y+60+leg_o1,fill="#4E342E",width=2,tags=tag)
            self.canvas.create_line(x+8,y+54+leg_o1,x+8,y+62+leg_o1,fill="#4E342E",width=2,tags=tag)
            self.canvas.create_line(x+8,y+54+leg_o1,x+14,y+60+leg_o1,fill="#4E342E",width=2,tags=tag)
            self.canvas.create_line(x+32,y+44,x+36,y+54+leg_o2,fill="#5D4037",width=3,tags=tag)
            self.canvas.create_line(x+36,y+54+leg_o2,x+30,y+60+leg_o2,fill="#4E342E",width=2,tags=tag)
            self.canvas.create_line(x+36,y+54+leg_o2,x+36,y+62+leg_o2,fill="#4E342E",width=2,tags=tag)
            self.canvas.create_line(x+36,y+54+leg_o2,x+42,y+60+leg_o2,fill="#4E342E",width=2,tags=tag)
            if not is_background:
                cw = (self.eagle_charge / self.eagle_charge_max) * 44
                self.canvas.create_rectangle(x,y-16,x+44,y-12,fill="#1A0800",outline="#E65100",width=1)
                gc = "#FFCC02" if self.eagle_charge / self.eagle_charge_max > 0.8 else "#FF8F00"
                self.canvas.create_rectangle(x+1,y-15,x+1+int(cw),y-13,fill=gc,outline="")
            if not is_background and self.eagle_strike_timer > 0:
                r_spread = (30 - self.eagle_strike_timer) * 6
                alpha = self.eagle_strike_timer / 30
                w = max(1, int(alpha * 5))
                self.canvas.create_oval(x+22-r_spread,y+22-r_spread//2,
                                        x+22+r_spread,y+22+r_spread//2,outline="#FFCC02",width=w,tags=tag)
                if self.eagle_strike_timer > 20:
                    for si in range(6):
                        angle = si * math.pi / 3
                        ex = x+22+int(math.cos(angle)*r_spread)
                        ey = y+22+int(math.sin(angle)*r_spread*0.5)
                        self.canvas.create_line(x+22,y+22,ex,ey,fill="#FFB300",width=max(1,w-1),tags=tag)

        elif stage == 7:
            eye_pulse = int(math.sin(frame*0.1)*2)
            wb = math.sin(frame*0.14)*5
            self.canvas.create_polygon(x+4,y+22,x-40,y+5+int(wb),x-55,y+28+int(wb),x-30,y+44,x+2,y+40,
                                       fill="#ECEFF1",outline="#CFD8DC",width=1,smooth=True,tags=tag)
            self.canvas.create_polygon(x+4,y+22,x-24,y+8+int(wb),x-36,y+24+int(wb),x-18,y+40,
                                       fill="#B0BEC5",outline="",smooth=True,tags=tag)
            self.canvas.create_polygon(x+40,y+22,x+84,y+5-int(wb),x+99,y+28-int(wb),x+74,y+44,x+42,y+40,
                                       fill="#ECEFF1",outline="#CFD8DC",width=1,smooth=True,tags=tag)
            self.canvas.create_polygon(x+40,y+22,x+68,y+8-int(wb),x+80,y+24-int(wb),x+62,y+40,
                                       fill="#B0BEC5",outline="",smooth=True,tags=tag)
            self.canvas.create_oval(x,y,x+44,y+44,fill="#ECEFF1",outline="#B0BEC5",width=2,tags=tag)
            self.canvas.create_oval(x+3,y+3,x+41,y+41,fill="#F5F5F5",outline="",tags=tag)
            for si in range(3):
                self.canvas.create_arc(x+6,y+20+si*7,x+38,y+30+si*7,start=0,extent=180,
                                       style="arc",outline="#CFD8DC",width=1,tags=tag)
            self.canvas.create_oval(x+6,y-12,x+38,y+16,fill="#ECEFF1",outline="#B0BEC5",width=1,tags=tag)
            self.canvas.create_polygon(x+8,y-8,x+4,y-28,x+16,y-6,fill="#B0BEC5",tags=tag)
            self.canvas.create_polygon(x+36,y-8,x+40,y-28,x+28,y-6,fill="#B0BEC5",tags=tag)
            eye_r = 8+eye_pulse
            self.canvas.create_oval(x+9,y-9,x+9+eye_r*2,y-9+eye_r*2,fill="#FFD54F",outline="#E65100",width=2,tags=tag)
            self.canvas.create_oval(x+26,y-9,x+26+eye_r*2,y-9+eye_r*2,fill="#FFD54F",outline="#E65100",width=2,tags=tag)
            pupil_col = "#7B1FA2" if (not is_background and self.owl_slowmo_timer > 0) else "#1A237E"
            self.canvas.create_oval(x+13,y-5,x+21,y+3,fill=pupil_col,outline="",tags=tag)
            self.canvas.create_oval(x+30,y-5,x+38,y+3,fill=pupil_col,outline="",tags=tag)
            self.canvas.create_oval(x+13,y-5,x+16,y-2,fill="#FFFFFF",outline="",tags=tag)
            self.canvas.create_oval(x+30,y-5,x+33,y-2,fill="#FFFFFF",outline="",tags=tag)
            self.canvas.create_polygon(x+19,y+2,x+22,y+7,x+25,y+2,fill="#FF8F00",outline="",tags=tag)
            self.canvas.create_line(x+14,y+42,x+12,y+52+leg_o1,fill="#CFD8DC",width=2,tags=tag)
            self.canvas.create_line(x+30,y+42,x+32,y+52+leg_o2,fill="#CFD8DC",width=2,tags=tag)
            if not is_background:
                cw = (self.owl_charge/self.owl_charge_max)*44
                gc = "#7B1FA2" if self.owl_slowmo_timer > 0 else "#5C6BC0"
                self.canvas.create_rectangle(x,y-22,x+44,y-18,fill="#263238",outline="#546E7A",width=1)
                self.canvas.create_rectangle(x+1,y-21,x+1+int(cw),y-19,fill=gc,outline="")
            if not is_background and self.owl_eye_flash > 0:
                fsize = self.owl_eye_flash*3
                self.canvas.create_oval(x+11-fsize,y-11-fsize,x+23+fsize,y+1+fsize,outline="#7B1FA2",width=3,tags=tag)
                self.canvas.create_oval(x+28-fsize,y-11-fsize,x+40+fsize,y+1+fsize,outline="#7B1FA2",width=3,tags=tag)

        elif stage == 8:
            rainbow_colors = ["#FF1744","#FF9100","#FFEA00","#00E676","#00B0FF","#651FFF","#D500F9"]
            wing_color = rainbow_colors[(frame//4)%len(rainbow_colors)]
            self.canvas.create_polygon(x-12,y+20,x-2,y+10,x-2,y+25,fill="#FF4081",outline="",tags=tag)
            self.canvas.create_polygon(x-16,y+26,x-2,y+18,x-2,y+32,fill="#00E5FF",outline="",tags=tag)
            self.canvas.create_polygon(x-10,y+34,x-2,y+26,x-2,y+38,fill="#AA00FF",outline="",tags=tag)
            self.canvas.create_line(x+15,y+40,x+15,y+48+leg_o1,fill="#FF9100",width=3,tags=tag)
            self.canvas.create_line(x+28,y+40,x+28,y+48+leg_o2,fill="#FF9100",width=3,tags=tag)
            self.canvas.create_oval(x,y,x+46,y+46,fill="#00E676",outline="#004D40",width=2,tags=tag)
            self.canvas.create_oval(x+20,y-6,x+28,y+2,fill="#E040FB",outline="",tags=tag)
            self.canvas.create_oval(x+28,y-4,x+34,y+4,fill="#FF4081",outline="",tags=tag)
            self.canvas.create_oval(x+4,y+12,x+26,y+34,fill=wing_color,outline="#FFFFFF",width=1,tags=tag)
            self.canvas.create_oval(x+32,y+12,x+37,y+17,fill="#000000",outline="",tags=tag)
            self.canvas.create_polygon(x+42,y+14,x+50,y+20,x+42,y+24,fill="#FFEA00",outline="",tags=tag)

        elif stage == 9:
            # ── 雷鳥（案B：横向きダッシュ）──
            cx = x + 23
            wb = math.sin(frame * 0.18)
            charge_ratio = 0.0 if is_background else (self.thunder_charge / self.thunder_max)
            full = charge_ratio >= 1.0
            blink = (frame // 5) % 2 == 0
            P = THUNDER_GOLD if (full and blink) else THUNDER_BLUE
            flick = (frame // 3) % 2 == 0

            # スピード稲妻（後方へ流れる帯電オーラ）
            if not is_background:
                reach = 30 + charge_ratio * 18
                for k, yy in enumerate((y + 12, y + 24, y + 34)):
                    x1 = cx - 6 - k * 2
                    col = P["elec"] if (flick or full) else P["glow"]
                    if k < 2:
                        _zigbolt(self.canvas, x1, yy, x1 - reach, yy - 4 + k * 3,
                                 "#7FDBFF", "#FFF200", seed=frame + k * 3, segs=4, jag=5 - k, tag=tag)
                    else:
                        _glowbolt(self.canvas, x1, yy, x1 - reach, yy - 4 + k * 3, P["glow"], col, tag)

                # フルチャージ：威風リング（淡い1枚）
                if full:
                    rr = 38 + 3 * math.sin(frame * 0.2)
                    self.canvas.create_oval(cx - rr, y + 25 - rr, cx + rr, y + 25 + rr,
                                            outline=P["wl"], width=2, tags=tag)

            # 奥の翼（体の後ろ・下後方へ）
            _blade(self.canvas, cx + 2, y + 22, math.radians(150), 44, 8, P["rim"], "", 7, tag)
            _blade(self.canvas, cx + 2, y + 22, math.radians(158), 36, 6, P["wd"], "", 6, tag)

            # 胴（前傾ティアドロップ：頭=右上 / 尾=左下）
            self.canvas.create_polygon(cx + 12, y + 2, x + 40, y + 18, cx + 4, y + 44, cx - 8, y + 52,
                                       x + 2, y + 30, x + 5, y + 12,
                                       fill=P["body"], outline=P["edge"], width=2, smooth=True, tags=tag)
            self.canvas.create_polygon(cx + 8, y + 14, cx - 2, y + 46, x + 12, y + 30,
                                       fill=P["belly"], outline="", smooth=True, tags=tag)
            self.canvas.create_line(cx + 6, y + 12, cx, y + 26, cx + 5, y + 30, cx - 1, y + 44,
                                    fill=P["elec"], width=2, tags=tag)
            if full and blink:
                self.canvas.create_oval(cx, y + 16, cx + 12, y + 30, fill=P["wl"], outline="", tags=tag)

            # 尾（二又の電撃が左下へ・やや長め）
            for ti in range(2):
                a = math.radians(122 + ti * 16)
                _blade(self.canvas, cx - 6, y + 46, a, 38, 5, [P["wm"], P["wd"]][ti], P["rim"], 5, tag)
                tx = (cx - 6) + math.cos(a) * 38
                ty2 = (y + 46) + math.sin(a) * 38
                self.canvas.create_polygon(tx, ty2, tx - 6, ty2 + 4, tx - 2, ty2 + 9,
                                           fill=P["elec"], outline="", tags=tag)

            # 脚（後方へ蹴り出し・3本指）
            for lx, ly, lw, toelen in ((cx - 1, y + 44, 3, 7), (cx + 5, y + 44, 2, 5)):
                ex = lx - (10 if lw == 3 else 7)
                ey = ly + (9 if lw == 3 else 11)
                self.canvas.create_line(lx, ly, ex, ey, fill=P["core"], width=lw, tags=tag)
                for ta in (-28, 0, 28):
                    arad = math.radians(160 + ta)
                    tx2 = ex + math.cos(arad) * toelen
                    ty3 = ey + math.sin(arad) * toelen
                    self.canvas.create_line(ex, ey, tx2, ty3, fill=P["core"], width=max(1, lw - 1), tags=tag)

            # 主翼（上後方へ大きくスイープ・層状の風切り羽＋膜）
            sx, sy = cx + 4, y + 12
            wf = wb * 0.10
            m0x = sx + math.cos(math.radians(204) + wf) * 80
            m0y = sy + math.sin(math.radians(204) + wf) * 80
            m1x = sx + math.cos(math.radians(227) + wf) * 58
            m1y = sy + math.sin(math.radians(227) + wf) * 58
            m3x = sx + math.cos(math.radians(240) + wf) * 46
            m3y = sy + math.sin(math.radians(240) + wf) * 46
            self.canvas.create_polygon(sx + 3, sy + 5, m0x, m0y, m1x, m1y, m3x, m3y, sx - 3, sy + 4,
                                       fill=P["wd"], outline="", smooth=True, tags=tag)
            for deg, ln, wd, col in ((204, 78, 9, P["wd"]), (215, 68, 8, P["wm"]),
                                     (227, 56, 7, P["wl"]), (240, 44, 6, P["wm"])):
                _blade(self.canvas, sx, sy, math.radians(deg) + wf, ln, wd, col, P["rim"], -8, tag)

            # 頭（右上・前方ピーク）＋稲妻クレスト
            self.canvas.create_polygon(cx + 8, y - 2, cx + 18, y - 12, cx + 25, y - 1, cx + 20, y + 9, cx + 9, y + 8,
                                       fill=P["head"], outline=P["edge"], width=1, smooth=True, tags=tag)
            self.canvas.create_polygon(cx + 13, y - 7, cx + 4, y - 24, cx + 12, y - 14, cx + 6, y - 30,
                                       cx + 16, y - 14, cx + 14, y - 4,
                                       fill=P["elec"], outline=P["edge"], width=1, tags=tag)
            self.canvas.create_polygon(cx + 23, y - 1, cx + 37, y + 2, cx + 23, y + 6,
                                       fill="#FFB300", outline="#E65100", width=1, tags=tag)
            self.canvas.create_polygon(cx + 23, y + 2, cx + 32, y + 3, cx + 23, y + 6,
                                       fill="#FF8F00", outline="", tags=tag)
            self.canvas.create_oval(cx + 13, y - 3, cx + 21, y + 5, fill="#FFD600", outline="#E65100", width=1, tags=tag)
            self.canvas.create_oval(cx + 16, y - 1, cx + 20, y + 3, fill="#1A0A00", outline="", tags=tag)
            self.canvas.create_oval(cx + 16, y - 1, cx + 18, y + 1, fill="#FFFFFF", outline="", tags=tag)

            # 帯電スパーク＋電撃チャージゲージ
            if not is_background:
                for sp in self.static_sparks:
                    r = max(1, int(sp[2] * 0.8))
                    self.canvas.create_oval(sp[0] - r, sp[1] - r, sp[0] + r, sp[1] + r,
                                            fill=sp[3], outline="", tags=tag)
                bw = 46
                yb = y - 40
                self.canvas.create_rectangle(x, yb, x + bw, yb + 4, fill="#050D1A", outline=P["edge"], width=1, tags=tag)
                if charge_ratio >= 1.0:
                    fc = "#FFFFFF" if blink else "#FFD600"
                elif charge_ratio > 0.8:
                    fc = "#FFD600"
                elif charge_ratio > 0.5:
                    fc = "#40C4FF"
                else:
                    fc = "#00E5FF"
                self.canvas.create_rectangle(x + 1, yb + 1, x + 1 + int(charge_ratio * bw), yb + 3, fill=fc, outline="", tags=tag)
                if charge_ratio >= 1.0 and blink:
                    self.canvas.create_rectangle(x, yb, x + bw, yb + 4, outline="#FFFFFF", width=2, tags=tag)

        else:  # 不死鳥 stage 10
            # ── 不死鳥（スタイリッシュ改）──
            cx = x + 26
            pulse = math.sin(frame * 0.16) * 4
            c_red, c_org, c_amb, c_gold = "#FF3D00", "#FF6D00", "#FF9100", "#FFEA00"
            c_white_hot = "#FFFDE7"

            # ライフが減るほど炎が薄く・小さくなる（フル=1.0 / 残1=0.55）
            lr = 1.0 if is_background else max(0.55, self.phoenix_lives / 2)
            aura_n = 6 if lr > 0.7 else 4

            # 立ち昇る炎オーラ（ライフで本数・大きさが変化）
            for i in range(aura_n):
                a = -math.pi / 2 + (i - (aura_n - 1) / 2) * 0.34
                r = 30 * lr + pulse + (i % 2) * 6
                ex = cx + math.cos(a) * r
                ey = (y + 22) + math.sin(a) * r
                _blade(self.canvas, ex, ey, a, (16 + (i % 2) * 8) * lr, 4,
                       [c_gold, c_amb, c_org][i % 3], "", 2, tag)

            # 長い流れる尾羽
            for ti in range(4):
                off = (ti - 1.5) * 9
                a = math.radians(90 + (ti - 1.5) * 10)
                bend = math.sin(frame * 0.13 + ti) * 0.06
                _blade(self.canvas, cx + off, y + 48, a + bend, 64 + ti * 6, 6,
                       [c_red, c_org, c_amb, c_gold][ti % 4], "", 10, tag)
            for ti in range(4):
                off = (ti - 1.5) * 9
                a = math.radians(90 + (ti - 1.5) * 10)
                ex = cx + off + math.cos(a) * (64 + ti * 6)
                ey = (y + 48) + math.sin(a) * (64 + ti * 6)
                _blade(self.canvas, ex, ey, a, 14, 3, c_gold, "", 3, tag)

            # 翼（上方へ伸びる炎フェザー＋燃える羽先）
            tip_col = c_white_hot if lr > 0.85 else c_gold
            lsx, lsy = x + 12, y + 26
            Lp = [(200, 92 * lr, 9, c_red), (210, 80 * lr, 8, c_org),
                  (221, 66 * lr, 7, c_amb), (233, 52 * lr, 6, c_gold)]
            for deg, ln, wd, col in Lp:
                _blade(self.canvas, lsx, lsy, math.radians(deg), ln, wd, col, "", -10, tag)
                if lr > 0.6:
                    tx = lsx + math.cos(math.radians(deg)) * ln
                    ty2 = lsy + math.sin(math.radians(deg)) * ln
                    self.canvas.create_oval(tx - 4, ty2 - 4, tx + 4, ty2 + 4, fill=tip_col, outline="", tags=tag)
            rsx, rsy = x + 40, y + 26
            Rp = [(340, 92 * lr, 9, c_red), (330, 80 * lr, 8, c_org),
                  (319, 66 * lr, 7, c_amb), (307, 52 * lr, 6, c_gold)]
            for deg, ln, wd, col in Rp:
                _blade(self.canvas, rsx, rsy, math.radians(deg), ln, wd, col, "", 10, tag)
                if lr > 0.6:
                    tx = rsx + math.cos(math.radians(deg)) * ln
                    ty2 = rsy + math.sin(math.radians(deg)) * ln
                    self.canvas.create_oval(tx - 4, ty2 - 4, tx + 4, ty2 + 4, fill=tip_col, outline="", tags=tag)

            # 舞う火の粉（フェザー周りに数粒・ライフで量が変わる）
            ember_n = 5 if lr > 0.7 else 2
            for ei in range(ember_n):
                ea = (frame * 0.05 + ei * 1.7) % (2 * math.pi)
                er = 26 + 14 * ((frame * 0.7 + ei * 13) % 10) / 10
                eex = cx + math.cos(ea) * er
                eey = (y + 10) - ((frame * 1.3 + ei * 17) % 40)
                esize = max(1, 3 - int((40 - ((frame * 1.3 + ei * 17) % 40)) / 20))
                self.canvas.create_oval(eex - esize, eey - esize, eex + esize, eey + esize,
                                        fill=[c_gold, c_amb][ei % 2], outline="", tags=tag)

            # 胴（ティアドロップ＋炎グラデ）
            self.canvas.create_polygon(cx, y - 2, x + 48, y + 26, cx + 4, y + 54, cx - 4, y + 54, x + 4, y + 26,
                                       fill=c_red, outline=c_org, width=2, smooth=True, tags=tag)
            self.canvas.create_polygon(cx, y + 6, x + 42, y + 28, cx + 3, y + 50, cx - 3, y + 50, x + 10, y + 28,
                                       fill=c_org, outline="", smooth=True, tags=tag)
            self.canvas.create_polygon(cx, y + 14, x + 38, y + 30, cx, y + 46, x + 14, y + 30,
                                       fill=c_amb, outline="", smooth=True, tags=tag)
            self.canvas.create_oval(cx - 7, y + 22, cx + 7, y + 38, fill=c_gold, outline="", tags=tag)

            # 炎のフレアスカート（腰回り〜後方へ大きく広がる扇状の炎ブレード・ライフで枚数/長さが変化）
            skirt_n = 10 if lr > 0.85 else 7 if lr > 0.6 else 4
            sx0, sy0 = cx, y + 38
            skirt_cols = [c_red, c_org, c_amb, c_gold, c_amb, c_org, c_red, c_org, c_amb, c_gold]
            for i in range(skirt_n):
                t = i / (skirt_n - 1) if skirt_n > 1 else 0.5
                sway = math.sin(frame * 0.13 + i * 0.6) * 6
                deg = 55 + t * 160 + sway
                arch = math.sin(t * math.pi)
                ln = (60 + arch * 48) * lr
                wd = max(3, 8 - abs(t - 0.5) * 6)
                bow = (t - 0.5) * -28
                col = skirt_cols[i % len(skirt_cols)]
                _blade(self.canvas, sx0, sy0, math.radians(deg), ln, wd, col, "", bow, tag)
                if lr > 0.6:
                    tx = sx0 + math.cos(math.radians(deg)) * ln
                    ty2 = sy0 + math.sin(math.radians(deg)) * ln
                    self.canvas.create_oval(tx - 3, ty2 - 3, tx + 3, ty2 + 3, fill=c_gold, outline="", tags=tag)
            # 後方へ流れる外周の長い炎リボン（裾の華やかさを強調）
            if lr > 0.5:
                for ri in range(3):
                    rdeg = 140 + ri * 18 + math.sin(frame * 0.1 + ri) * 8
                    rln = (100 + ri * 20) * lr
                    _blade(self.canvas, sx0 - 4, sy0 + 4, math.radians(rdeg), rln, 4,
                           [c_gold, c_amb, c_org][ri], "", -32, tag)

            # 脚（炎を纏う鉤爪・ライフで火勢が変わる）
            for lxo, llen in ((-4, 1.0), (4, 0.85)):
                lx0, ly0 = cx + lxo, y + 53
                ly1 = ly0 + 13 * llen
                self.canvas.create_line(lx0, ly0, lx0, ly1, fill=c_amb, width=3, tags=tag)
                flick = math.sin(frame * 0.3 + lxo) * 2
                _blade(self.canvas, lx0, (ly0 + ly1) / 2, math.radians(270 + flick), 10 * lr, 3,
                       c_gold, "", 4, tag)
                for ta in (-30, 0, 30):
                    arad = math.radians(110 + ta)
                    tx2 = lx0 + math.cos(arad) * 7
                    ty3 = ly1 + math.sin(arad) * 5
                    self.canvas.create_line(lx0, ly1, tx2, ty3, fill="#3E0A00", width=2, tags=tag)
                    if lr > 0.6:
                        self.canvas.create_oval(tx2 - 2, ty3 - 2, tx2 + 2, ty3 + 2, fill=c_gold, outline="", tags=tag)

            # 首・頭・炎の冠
            self.canvas.create_polygon(cx + 2, y + 2, cx + 12, y - 14, cx + 8, y - 2,
                                       fill=c_org, outline="", smooth=True, tags=tag)
            self.canvas.create_oval(cx + 1, y - 20, cx + 19, y - 2, fill=c_org, outline=c_amb, width=1, tags=tag)
            for ci in range(3):
                cxo = (ci - 1) * 6
                sway = math.sin(frame * 0.22 + ci) * 0.08
                _blade(self.canvas, cx + 10 + cxo, y - 16, math.radians(270) + sway, 22 + ci * 2, 4,
                       [c_gold, c_amb, c_red][ci], "", 3, tag)
            self.canvas.create_polygon(cx + 17, y - 13, cx + 30, y - 9, cx + 17, y - 5,
                                       fill=c_gold, outline=c_org, width=1, tags=tag)
            self.canvas.create_oval(cx + 9, y - 14, cx + 15, y - 8, fill="#3E0A00", outline="", tags=tag)
            self.canvas.create_oval(cx + 10, y - 13, cx + 12, y - 11, fill="#FFFFFF", outline="", tags=tag)

            # 無敵リング
            if not is_background and self.phoenix_invincible > 0 and (self.phoenix_invincible // 5) % 2 == 0:
                fs = 30 + int(abs(pulse) * 2)
                self.canvas.create_oval(cx - 26 - fs, y + 22 - 26 - fs, cx + 26 + fs, y + 22 + 26 + fs,
                                        outline=c_gold, width=3, tags=tag)

            # フルチャージ閃光（発射直前の予告）
            if not is_background and self.flame_charge >= self.flame_max:
                blink2 = (frame // 4) % 2 == 0
                flash_col = "#FFFFFF" if blink2 else c_gold
                for fi in range(8):
                    a = (frame * 0.15) + fi * (math.pi / 4)
                    fr = 22 + (frame * 1.5) % 14
                    fex = cx + math.cos(a) * fr
                    fey = (y + 22) + math.sin(a) * fr
                    self.canvas.create_line(cx, y + 22, fex, fey, fill=flash_col, width=2, tags=tag)

            # ゲージ（ハート＋炎チャージ＋ライフ）
            if not is_background:
                bw = 52
                for li in range(2):
                    hc = "#FF1744" if li < self.phoenix_lives else "#5A0000"
                    self.canvas.create_text(x + 8 + li * 13, y - 62, text="♥", fill=hc,
                                            font=("Arial", 9, "bold"), tags=tag)
                yf = y - 54
                self.canvas.create_rectangle(x, yf, x + bw, yf + 4, fill="#330000", outline="#FF6D00", width=1, tags=tag)
                self.canvas.create_rectangle(x + 1, yf + 1, x + 1 + int((self.flame_charge / self.flame_max) * bw), yf + 3,
                                             fill="#FF9100", outline="", tags=tag)
                yl = y - 47
                lr = self.phoenix_lives / 2
                lc = "#FF1744" if self.phoenix_lives == 1 else "#FF6D00"
                self.canvas.create_rectangle(x, yl, x + bw, yl + 5, fill="#550000", outline="#FF3D00", width=1, tags=tag)
                self.canvas.create_rectangle(x + 1, yl + 1, x + 1 + int((bw - 2) * lr), yl + 4, fill=lc, outline="", tags=tag)

    # ════════════════════════════════════════════
    #  メイン描画
    # ════════════════════════════════════════════
    def draw_screen(self):
        self.canvas.delete("all")
        cs = self.get_current_stage() if self.game_state == "playing" else 0
        s  = self.score              if self.game_state == "playing" else 0

        # 背景色
        if self.game_state == "playing":
            if cs == 7 and self.owl_slowmo_timer > 0: bg = "#0D1B2A"
            elif cs == 9:                              bg = "#0A1929"
            else:
                bg = ("#f7f7f7" if s < 15 else
                      "#ffcc80" if s < 50 else
                      "#1a237e" if s < 75 else
                      "#212121" if s < 100 else "#3e0000")
            if s >= 75 and s < 100 and self.lightning_flash > 0:
                bg = "#FFFFFF"; self.lightning_flash -= 1
        else:
            bg = "#f7f7f7"
        self.canvas.config(bg=bg)

        # 雲
        if self.game_state != "playing" or s < 50:
            c_col = "#FFFFFF" if (self.game_state != "playing" or s < 15) else "#ffab91"
            for c in self.clouds:
                self.canvas.create_oval(c[0],c[1],c[0]+60,c[1]+30,fill=c_col,outline="")
                self.canvas.create_oval(c[0]+20,c[1]-10,c[0]+70,c[1]+25,fill=c_col,outline="")
        elif self.game_state == "playing":
            if cs == 9:
                for c in self.clouds:
                    self.canvas.create_oval(c[0],c[1],c[0]+70,c[1]+35,fill="#263238",outline="")
                    self.canvas.create_oval(c[0]+20,c[1]-12,c[0]+80,c[1]+28,fill="#37474F",outline="")
                    if (self.frame_count//20+int(c[0]))%7==0:
                        bx=c[0]+30
                        self.canvas.create_line(bx,c[1]+30,bx-6,c[1]+46,bx+2,c[1]+42,bx-4,c[1]+58,
                                                fill="#00E5FF",width=2)
            else:
                for star in self.stars:
                    self.canvas.create_text(star[0],star[1],text="★",fill="#fff59d",font=("Arial",10))

        # 地面・草
        lc = ("#263238" if (self.game_state=="playing" and cs==9) else
              "#b6b6b6" if self.game_state!="playing" or s<50 else "#5c6bc0")
        gc = ("#1B5E20" if (self.game_state=="playing" and cs==9) else
              "#81C784" if self.game_state!="playing" or s<50 else "#2e7d32")
        self.canvas.create_line(0,330,WIDTH,330,fill=lc,width=2)
        for g in self.grasses:
            self.canvas.create_polygon(g[0],g[1],g[0]+5,g[1]-12,g[0]+10,g[1],
                                       g[0]+15,g[1]-15,g[0]+20,g[1],fill=gc,outline="")

        # ── タイトル画面 ─────────────────────────
        if self.game_state == "title":
            self.canvas.create_text(WIDTH//2, 70, text="🐣 トコトコひよこ散歩",
                                    fill="#333333", font=("Helvetica", self._fs(28), "bold"))
            self.canvas.create_text(WIDTH//2, 105, text="〜 紅蓮の不死鳥DX版 v2.0 〜",
                                    fill="#888888", font=("Helvetica", self._fs(12)))

            diff_col = DIFFICULTY[self.difficulty_key]["label_color"]
            menu_items = [
                ("ゲームスタート",              "green"),
                (f"難易度：{self.difficulty_key}", diff_col),
                (f"スキン：{self.skin_key}",     "#7B1FA2"),
                ("遊び方解説",                   "#555555"),
                ("歴代ランキング",               "#555555"),
            ]
            for i, (label, col) in enumerate(menu_items):
                selected = (i == self.menu_index)
                fnt = ("Helvetica", self._fs(15), "bold") if selected else ("Helvetica", self._fs(13))
                text = f"▶  {label}  ◀" if selected else label
                self.canvas.create_text(WIDTH//2, 170 + i * 36, text=text,
                                        fill=col if not selected else "#FF9800", font=fnt)

            # スキンプレビュー（右下）※ is_background=True でゲージ参照を回避
            self.draw_character(600, 220, 3, self.frame_count, False, False, 0, False, is_background=True)
            self.canvas.create_text(WIDTH//2, 360,
                                    text="↑↓ で選択　Enter / Space で決定",
                                    fill="#AAAAAA", font=("Helvetica", self._fs(11)))

        # ── プレイ中 ─────────────────────────────
        elif self.game_state == "playing":

            # 進化演出オーバーレイ（ゲーム画面の上に重ねて表示）
            if self.evolve_timer > 0:
                stage_name = self.get_stage_name(self.evolve_stage)
                self.canvas.create_rectangle(0, HEIGHT//2 - 50, WIDTH, HEIGHT//2 + 45,
                                             fill="#000000", outline="")
                self.canvas.create_text(WIDTH//2, HEIGHT//2 - 25,
                                        text=f"✨ {stage_name} に進化！ ✨",
                                        fill="#FFD600", font=("Helvetica", self._fs(26), "bold"))
                self.canvas.create_text(WIDTH//2, HEIGHT//2 + 18,
                                        text=self._evolve_description(self.evolve_stage),
                                        fill="#FFFFFF", font=("Helvetica", self._fs(13)))

            # アイテム（クローバー）
            for item in self.items:
                ix, iy = item[0], item[1]
                self.canvas.create_oval(ix,    iy,    ix+10, iy+10, fill="#4CAF50", outline="")
                self.canvas.create_oval(ix+10, iy,    ix+20, iy+10, fill="#4CAF50", outline="")
                self.canvas.create_oval(ix,    iy+10, ix+10, iy+20, fill="#4CAF50", outline="")
                self.canvas.create_oval(ix+10, iy+10, ix+20, iy+20, fill="#4CAF50", outline="")

            for p in self.eagle_wind_particles:
                px, py, ps = p[0], p[1], p[2]
                if ps > 0:
                    self.canvas.create_oval(px-ps//2, py-ps//2, px+ps//2, py+ps//2, fill=p[6], outline="")

            for p in self.flame_particles:
                px, py, ps = p[0], p[1], p[2]
                if ps > 0:
                    self.canvas.create_oval(px-ps//2, py-ps//2, px+ps//2, py+ps//2, fill=p[6], outline="")

            if cs == 7 and self.owl_slowmo_timer > 0:
                alpha_r = self.owl_slowmo_timer / 120
                overlay_col = "#1A237E" if alpha_r > 0.5 else "#283593"
                self.canvas.create_rectangle(0,0,WIDTH,HEIGHT,fill="",outline=overlay_col,
                                             width=max(2, int(alpha_r*8)))
                self.canvas.create_text(WIDTH//2, 60, text="⏱ SLOW TIME ⏱",
                                        fill="#7C4DFF", font=("Helvetica", self._fs(16), "bold"))
            if cs == 7 and self.owl_charm_timer > 0:
                self.canvas.create_text(WIDTH//2, 85, text="✦ 幻惑の眼光！ ✦",
                                        fill="#E040FB", font=("Helvetica", self._fs(14), "bold"))

            if cs == 9 and self.thunder_charge >= self.thunder_max:
                if (self.frame_count // 3) % 2 == 0:
                    self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="", outline="#00E5FF", width=4)

            # 障害物
            for obs in self.obstacles:
                invisible = (len(obs) > 6 and obs[6] is True)
                fill_col    = "#90CAF9" if invisible else "#FF5252"
                outline_col = "#42A5F5" if invisible else "#D32F2F"
                self.canvas.create_oval(obs[0], obs[1], obs[0]+obs[3], obs[1]+obs[4],
                                        fill=fill_col, outline=outline_col, width=2)

            if cs == 7 and self.owl_warning_obs is not None and self.owl_predict_timer < 10:
                wo = self.owl_warning_obs
                mx = wo[0]+wo[3]//2
                self.canvas.create_text(mx, wo[1]-18, text="⚠", fill="#FFEA00", font=("Arial",self._fs(16),"bold"))
                self.canvas.create_rectangle(wo[0]-3, wo[1]-3, wo[0]+wo[3]+3, wo[1]+wo[4]+3,
                                             outline="#FF4444", width=2)

            self.draw_character(self.dino_x, self.dino_y, cs, self.frame_count,
                                self.is_jumping, self.space_pressed,
                                self.current_jump_speed, self.has_shield)

            if self.thunder_effect_timer > 0:
                lx1, ly1 = self.dino_x+self.dino_w, self.dino_y+self.dino_h//2
                lx2, ly2 = self.thunder_target_x, 310
                mx = (lx1+lx2)//2
                for offset in [(-4,0),(4,0),(0,0)]:
                    ox, oy = offset
                    col = ["#00E5FF","#40C4FF","#FFFFFF"][offset[0]//4+1]
                    w_val = [2,2,5][offset[0]//4+1]
                    self.canvas.create_line(lx1+ox,ly1+oy,mx+ox,ly1-50+oy,mx-12+ox,ly1+25+oy,lx2+ox,ly2+oy,
                                            fill=col, width=w_val, smooth=False)
                flash_r = (15-self.thunder_effect_timer)*5
                self.canvas.create_oval(lx2-flash_r, ly2-flash_r//2, lx2+flash_r, ly2+flash_r//2,
                                        outline="#00E5FF", width=3)

            if cs == 6 and self.eagle_dive_active:
                for ti in range(5):
                    ty = self.dino_y - ti*12
                    self.canvas.create_oval(self.dino_x+10, ty, self.dino_x+34, ty+10, outline="#FFCC02", width=1)

            if cs == 6 and self.eagle_impact_timer > 0:
                elapsed = 25 - self.eagle_impact_timer; r = elapsed*8
                self.canvas.create_oval(self.dino_x+22-r, self.eagle_landing_y-r//2,
                                        self.dino_x+22+r, self.eagle_landing_y+r//2,
                                        outline="#FFCC02", width=max(1, 3-elapsed//8))

            if self.flame_effect_timer > 0:
                fx1,fy1 = self.dino_x+self.dino_w, self.dino_y+self.dino_h//2
                fx2,fy2 = self.flame_target_x, 310
                alpha = self.flame_effect_timer/20
                bw = max(2, int(10*alpha))
                mfx = (fx1+fx2)//2
                twist = math.sin(self.frame_count * 0.6) * 14 * alpha
                self.canvas.create_line(fx1,fy1,mfx,fy1-20-twist,fx2,fy2,fill="#FF3D00",width=bw+6,smooth=True)
                self.canvas.create_line(fx1,fy1,mfx,fy1-20+twist,fx2,fy2,fill="#FF6D00",width=bw+4,smooth=True)
                self.canvas.create_line(fx1,fy1,mfx,fy1-20-twist*0.5,fx2,fy2,fill="#FF9100",width=bw+2,smooth=True)
                self.canvas.create_line(fx1,fy1,mfx,fy1-20+twist*0.5,fx2,fy2,fill="#FFEA00",width=bw,smooth=True)
                self.canvas.create_line(fx1,fy1,mfx,fy1-20,fx2,fy2,fill="#FFFDE7",width=max(1,bw-3),smooth=True)

                # 着弾の大爆発（放射状の火花＋炎柱）
                er = (20 - self.flame_effect_timer) * 4
                self.canvas.create_oval(fx2-er, fy2-er*0.6, fx2+er, fy2+er*0.6,
                                        outline="#FFEA00", width=3)
                for bi in range(10):
                    ba = bi * (math.pi / 5) + self.frame_count * 0.05
                    blen = er * 0.9
                    bex = fx2 + math.cos(ba) * blen
                    bey = fy2 + math.sin(ba) * blen * 0.6
                    self.canvas.create_line(fx2, fy2, bex, bey,
                                            fill=["#FF3D00", "#FF9100", "#FFEA00"][bi % 3], width=3)
                if self.flame_effect_timer > 14:
                    self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="", outline="#FF3D00",
                                                 width=int(6 * alpha))

            if self.phoenix_revive_effect > 0:
                txt = "不死鳥、蘇る！" if self.phoenix_lives > 0 else "最後の炎！"
                self.canvas.create_text(WIDTH//2, 150, text=txt,
                                        fill="#FFEA00", font=("Helvetica", self._fs(20), "bold"))

            # HUD
            tc = "#FFFFFF" if (s >= 50 or cs == 9) else "#535353"
            self.canvas.create_text(700, 20, text=f"SCORE: {s}",
                                    fill=tc, font=("Arial", self._fs(16), "bold"))
            self.canvas.create_text(110, 20, text=f"DIST: {int(self.distance)}m",
                                    fill=tc, font=("Arial", self._fs(16), "bold"))
            self.canvas.create_text(WIDTH//2, 20,
                                    text=f"【{self.get_stage_name(cs)}】",
                                    fill=tc, font=("Arial", self._fs(13), "bold"))

            # ミッションパネル
            self._draw_missions(tc)

            # ミッション達成フラッシュ
            if self.mission_done_flash > 0:
                alpha = self.mission_done_flash / 90
                self.canvas.create_text(WIDTH//2, 355,
                                        text=self.mission_done_text,
                                        fill="#FFD600",
                                        font=("Helvetica", self._fs(16), "bold"))

        # ── ゲームオーバー ────────────────────────
        elif self.game_state == "gameover":
            self.canvas.create_rectangle(70, 30, 730, 358, fill="#FFFFFF", outline="#333333", width=3)
            self.canvas.create_text(WIDTH//2, 65,
                                    text="📊 リザルト ＆ ランキング 📊",
                                    fill="#333333", font=("Helvetica", self._fs(18), "bold"))

            # ミッション達成表示
            done = sum(1 for m in self.active_missions if m.get("done"))
            for i, m in enumerate(self.active_missions):
                icon = "✔" if m.get("done") else "○"
                col  = "#43A047" if m.get("done") else "#AAAAAA"
                self.canvas.create_text(WIDTH//2, 115 + i*22,
                                        text=f"{icon} {m['text']}",
                                        fill=col, font=("Helvetica", self._fs(11)))
            self.canvas.create_text(WIDTH//2, 185,
                                    text=f"ミッション達成：{done} / 3",
                                    fill="#FF9800", font=("Helvetica", self._fs(13), "bold"))

            # ランキング
            self.canvas.create_text(WIDTH//2, 215,
                                    text="─── ランキング ───",
                                    fill="#555555", font=("Helvetica", self._fs(11)))
            for i in range(5):
                r = self.ranking[i]
                diff_tag = f"[{r.get('difficulty','ふつう')}]" if r["high_score"] > 0 else ""
                if r["high_score"] > 0:
                    txt = (f"【{i+1}位】 {r['high_score']}点 "
                           f"[{self.get_stage_name(r.get('char_stage',0))}] "
                           f"{diff_tag} ({r['date']})")
                else:
                    txt = f"【{i+1}位】 ----点"
                self.canvas.create_text(WIDTH//2, 240 + i*22,
                                        text=txt, font=("Courier", self._fs(11), "bold"))
            self.canvas.create_text(WIDTH//2, 343,
                                    text="【 R 】リトライ   【 B 】タイトルへ",
                                    fill="#333333", font=("Helvetica", self._fs(11), "bold"))

        # ── 遊び方 ───────────────────────────────
        elif self.game_state == "how_to_play":
            self.canvas.create_rectangle(80, 30, 720, 375, fill="#FFFFFF", outline="#00bcd4", width=3)
            self.canvas.create_text(WIDTH//2, 58, text="📖 遊び方解説 📖",
                                    fill="#00bcd4", font=("Helvetica", self._fs(17), "bold"))
            guide = [
                ("たまご〜にわとり", "1回ジャンプのみ"),
                ("鷲（スコア25〜）", "2段ジャンプ ＋ ↓キーで急降下→着地衝撃！"),
                ("鷲",               "チャージで全障害物を薙ぎ倒す一撃"),
                ("フクロウ（30〜）", "危険予知＋スローモーション＋幻惑Uターン"),
                ("雷鳥（40〜）",     "3段ジャンプ ＋ 電撃で障害物破壊"),
                ("不死鳥（45〜）",   "炎ビーム ＋ 2回まで復活"),
                ("クローバー",       "取るとスコア+3・ミッション達成に使う"),
                ("ミッション",       "毎プレイ3つのお題を達成しよう！"),
                ("難易度切替",       "タイトルで 難易度：〇〇 を選択して決定"),
                ("スキン切替",       "タイトルで スキン：〇〇 を選択して決定"),
            ]
            for i, (title, desc) in enumerate(guide):
                self.canvas.create_text(100, 95+i*25, text=f"【{title}】",
                                        anchor="w", fill="#00838F",
                                        font=("Helvetica", self._fs(9), "bold"))
                self.canvas.create_text(280, 95+i*25, text=desc,
                                        anchor="w", font=("Helvetica", self._fs(9)))
            self.canvas.create_text(WIDTH//2, 360, text="【 B 】キーで戻る",
                                    font=("Helvetica", self._fs(12), "bold"))

        # ── ランキング ───────────────────────────
        elif self.game_state == "leaderboard":
            self.canvas.create_rectangle(80, 30, 720, 330, fill="#FFFFFF", outline="#FF9800", width=3)
            self.canvas.create_text(WIDTH//2, 70, text="🏆 歴代ランキング 🏆",
                                    fill="#FF9800", font=("Helvetica", self._fs(20), "bold"))
            for i in range(5):
                r = self.ranking[i]
                diff_tag = f"[{r.get('difficulty','ふつう')}]" if r["high_score"] > 0 else ""
                if r["high_score"] > 0:
                    txt = (f"【{i+1}位】 {r['high_score']}点 "
                           f"[{self.get_stage_name(r.get('char_stage',0))}] "
                           f"{diff_tag} ({r['date']})")
                else:
                    txt = f"【{i+1}位】 空席"
                self.canvas.create_text(WIDTH//2, 130+i*32,
                                        text=txt, font=("Courier", self._fs(13), "bold"))
            self.canvas.create_text(WIDTH//2, 305, text="【 B 】キーで戻る",
                                    font=("Helvetica", self._fs(12), "bold"))

    # ── ミッション描画（右上パネル）──────────────
    def _draw_missions(self, tc: str):
        px, py = WIDTH - 5, 40
        self.canvas.create_rectangle(px-175, py-10, px, py+60,
                                     fill="#222222", outline="#FFFFFF")
        self.canvas.create_text(px-87, py, text="📋 ミッション",
                                fill="#FFEB3B", font=("Arial", self._fs(9), "bold"), anchor="n")
        for i, m in enumerate(self.active_missions):
            icon = "✔" if m.get("done") else "●"
            col  = "#69F0AE" if m.get("done") else "#EEEEEE"
            self.canvas.create_text(px-168, py+16+i*16,
                                    text=f"{icon} {m['text']}",
                                    fill=col, font=("Arial", self._fs(8)), anchor="w")

    # ── 進化説明文 ────────────────────────────
    def _evolve_description(self, stage: int) -> str:
        desc = {
            1: "ひびが入ってきた…もうすぐ孵化！",
            2: "卵から顔が出た！くちばしが生えたよ",
            3: "ひよこになったよ！走り回ろう！",
            4: "小さな羽が生えた！ふわっと浮けるよ",
            5: "にわとりになった！立派なトサカが自慢",
            6: "鷲に進化！急降下アタックが使える！",
            7: "フクロウになった！時間を操る神秘の目",
            8: "七色鳥！全身が虹色に輝く！",
            9: "雷鳥！嵐を呼ぶ電撃の覇者！",
            10: "🔥 不死鳥！炎の翼で空を支配せよ！ 🔥",
        }
        return desc.get(stage, "")


if __name__ == "__main__":
    root = tk.Tk()
    root.resizable(False, False)
    game = PiyokoGame(root)
    root.mainloop()
