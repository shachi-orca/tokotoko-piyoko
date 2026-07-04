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
    {"text": "どんぐりを2個とろう！",      "key": "acorn_2",     "check": lambda g: g.acorn_count >= 2},
    {"text": "悪霊鴉を撃破しよう！",       "key": "akuryo_1",    "check": lambda g: g.akuryo_kills >= 1},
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
        self.acorn_count = 0        # ミッション用（どんぐり）
        self.akuryo_kills = 0       # ミッション用（悪霊鴉撃破数）
        self.has_shield = False

        # 加点・撃破のフローティング表示
        self.popups = []            # [x, y, text, color, life]
        self.boss_defeat_flash = 0

        # 取得アイテムのバフ
        self.item_invincible = 0    # 金の羽根：無敵タイマー
        self.jump_boost_timer = 0   # 水滴：段階ジャンプ+1段タイマー

        # 悪霊鴉ボス（不死鳥ステージ）
        self.akuryo_timer = 0       # 出現クールダウン
        self.akuryo_hit_flash = 0   # 被弾フラッシュ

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
        self.flame_target_y = 310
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
        self.eagle_feathers = []      # 着地で舞う羽根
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
                # 進化段階ごとの基本ジャンプ段数
                if   cs >= 9: limit = 3
                elif cs >= 6: limit = 2
                else:         limit = 1
                # 水滴アイテム発動中は段階ジャンプ+1段
                if self.jump_boost_timer > 0:
                    limit += 1
                if self.jump_count < limit:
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
                # 舞い散る羽根
                for _ in range(9):
                    self.eagle_feathers.append([
                        self.dino_x + self.dino_w // 2, ground_y + self.dino_h // 2 - 6,
                        random.uniform(-7, 7), random.uniform(-10, -3), random.uniform(0, 6.28),
                        random.choice(["#5D4037","#3E2723","#8D6E63","#EFEBE9"]), 42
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

        # 取得アイテム（クローバー＋追加5種）
        # バフタイマー消化
        if self.item_invincible > 0:  self.item_invincible -= 1
        if self.jump_boost_timer > 0: self.jump_boost_timer -= 1

        self.item_spawn_timer += 1
        if self.item_spawn_timer > random.randint(150, 250):
            # 出現確率（強アイテムほどレア）
            roll = random.random()
            if   roll < 0.40: itype = "clover"      # +3・ミッション
            elif roll < 0.62: itype = "bug"         # +2 虫
            elif roll < 0.80: itype = "acorn"       # +5 どんぐり
            elif roll < 0.90: itype = "dewdrop"     # 段階ジャンプ+1段
            elif roll < 0.97: itype = "feather"     # 無敵
            else:             itype = "goldclover"  # +10 黄金クローバー
            self.items.append([WIDTH, random.randint(170, 250), itype])
            self.item_spawn_timer = 0
        for item in self.items[:]:
            item[0] -= self.game_speed
            if (self.dino_x < item[0] + self.item_w and self.dino_x + self.dino_w > item[0] and
                    self.dino_y < item[1] + self.item_h and self.dino_y + self.dino_h > item[1]):
                self.items.remove(item)
                itype = item[2] if len(item) > 2 else "clover"
                if   itype == "clover":
                    self.score += 3; self.clover_count += 1
                    ptxt, pcol = "+3", "#4CAF50"
                elif itype == "bug":
                    self.score += 2
                    ptxt, pcol = "+2", "#8BC34A"
                elif itype == "acorn":
                    self.score += 5; self.acorn_count += 1
                    ptxt, pcol = "+5", "#A1724B"
                elif itype == "goldclover":
                    self.score += 10; self.clover_count += 1
                    ptxt, pcol = "+10", "#FFD700"
                elif itype == "feather":
                    self.item_invincible = 300   # 約5秒 無敵
                    ptxt, pcol = "🪶 無敵!", "#FFD700"
                elif itype == "dewdrop":
                    self.jump_boost_timer = 360  # 約6秒 段階ジャンプ+1段
                    ptxt, pcol = "💧 ジャンプ+1!", "#4FC3F7"
                else:
                    ptxt, pcol = "", "#FFFFFF"
                self.popups.append([item[0]+10, item[1], ptxt, pcol, 45])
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
            # 進化段階に応じて出現する敵が増えていく
            # spec: (デビュー段階, y, 幅, 高さ, 速度倍率)
            ENEMY_SPEC = {
                "rock":     (0, 308, 26, 22, 1.0),   # 岩（小・全段階）
                "rock_big": (0, 296, 40, 34, 0.95),  # 岩（大・全段階）
                "snake":    (0, 316, 48, 14, 1.1),   # ヘビ（地を這う・長め）
                "tanuki":   (1, 302, 30, 28, 0.9),   # タヌキ
                "fox":      (3, 306, 34, 24, 1.2),   # キツネ
                "weasel":   (4, 312, 26, 18, 1.5),   # イタチ
                "cat":      (5, 302, 30, 28, 1.15),  # ネコ
                "crow":     (5, 246, 38, 24, 1.25),  # カラス（低空・大きめ）
                "gamecock": (6, 294, 36, 36, 1.1),   # 闘鶏
                "wilddog":  (7, 304, 36, 26, 1.3),   # 野犬
                "raptor":   (8, 238, 34, 20, 1.5),   # 猛禽（高速・低空）
            }
            pool = [name for name, sp in ENEMY_SPEC.items() if cs >= sp[0]]
            if not pool: pool = ["snake"]
            t = random.choice(pool)
            _, ey, ew, eh, espd = ENEMY_SPEC[t]
            self.obstacles.append([WIDTH, ey, t, ew, eh, espd])
            self.spawn_timer = 0

        # 悪霊鴉ボス（不死鳥ステージ）：その場ホバー型・炎攻撃3発で撃破
        if cs == 10:
            has_boss = any(o[2] == "akuryo" for o in self.obstacles)
            if not has_boss:
                self.akuryo_timer += 1
                if self.akuryo_timer > 180:   # 撃破/前回から約3秒で再出現
                    # x=プレイヤー前方310, y=高所でホバー, 速度0で居座る, hp=2
                    self.obstacles.append([self.dino_x + 310, 100, "akuryo", 84, 72, 0.0, 2])
                    self.akuryo_timer = 0
        if self.akuryo_hit_flash > 0: self.akuryo_hit_flash -= 1

        # 鷲固有
        if cs == 6:
            if self.eagle_charge < self.eagle_charge_max: self.eagle_charge += 1
            if self.eagle_impact_timer > 0: self.eagle_impact_timer -= 1
            for p in self.eagle_wind_particles[:]:
                p[0] += p[4]; p[1] += p[5]; p[5] += 0.4
                p[3] -= 1; p[2] = max(0, p[2] - 0.5)
                if p[3] <= 0: self.eagle_wind_particles.remove(p)
            for ftr in self.eagle_feathers[:]:
                ftr[0] += ftr[2]; ftr[1] += ftr[3]; ftr[3] += 0.45
                ftr[2] *= 0.98; ftr[4] += 0.2; ftr[6] -= 1
                if ftr[6] <= 0 or ftr[1] > HEIGHT:
                    self.eagle_feathers.remove(ftr)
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
            # 悪霊鴉が居れば最優先で狙う。なければ射程内の通常敵を1体。
            boss = next((o for o in self.obstacles if o[2] == "akuryo"), None)
            target = boss
            if target is None:
                target = next((o for o in self.obstacles
                               if self.dino_x < o[0] < self.dino_x + 350), None)
            if target is not None:
                self.flame_target_x = target[0] + target[3] // 2
                self.flame_target_y = target[1] + target[4] // 2
                self.flame_effect_timer = 20
                self.flame_charge = 0
                if target[2] == "akuryo":
                    # ボスはHPを1削る。0で撃破＋ボーナス
                    target[6] -= 1
                    self.akuryo_hit_flash = 14
                    if target[6] <= 0:
                        bx = target[0] + target[3] // 2
                        bygc = target[1] + target[4] // 2
                        self.obstacles.remove(target)
                        self.score += 10
                        self.akuryo_kills += 1
                        self.boss_defeat_flash = 26
                        self.popups.append([bx, target[1], "☠ 撃破！ +10", "#FF1744", 70])
                        for _ in range(44):
                            ang = random.uniform(0, 6.28)
                            spd = random.uniform(6, 20)
                            self.flame_particles.append([
                                bx, bygc, random.randint(12, 30), random.randint(16, 32),
                                math.cos(ang)*spd, math.sin(ang)*spd,
                                random.choice(["#FF1744","#FF6D00","#FFEA00","#7B1FA2","#E1BEE7","#9C27B0"])
                            ])
                else:
                    self.obstacles.remove(target)
                fx, fy = self.dino_x + self.dino_w, self.dino_y + self.dino_h // 2
                for _ in range(18):
                    spd = random.uniform(8, 16)
                    ang = random.uniform(-0.4, 0.4)
                    self.flame_particles.append([
                        fx, fy, random.randint(8, 20), random.randint(12, 22),
                        spd, spd * ang,
                        random.choice(["#FF1744","#FF6D00","#FFEA00","#FF3D00","#FF9100"])
                    ])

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
            is_boss = (obs[2] == "akuryo")
            if self.phoenix_invincible > 0:
                pass
            elif self.item_invincible > 0:
                # 金の羽根：無敵中は通常敵を蹴散らす（ボスは消えない）
                if not is_boss:
                    self.obstacles.remove(obs)
            elif cs == 10 and self.phoenix_lives > 0:
                if not is_boss:
                    self.obstacles.remove(obs)   # ボスは衝突しても消えない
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

        # フローティング加点・撃破表示の更新
        for pp in self.popups[:]:
            pp[1] -= 1.3   # 上に浮く
            pp[4] -= 1
            if pp[4] <= 0:
                self.popups.remove(pp)
        if self.boss_defeat_flash > 0: self.boss_defeat_flash -= 1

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

    # ── アイテム描画（クローバー＋追加5種）─────────
    def _draw_item(self, item):
        ix, iy = item[0], item[1]
        itype = item[2] if len(item) > 2 else "clover"
        f = self.frame_count
        cv = self.canvas
        if itype == "clover":
            for dx, dy in [(0,0),(10,0),(0,10),(10,10)]:
                cv.create_oval(ix+dx, iy+dy, ix+dx+10, iy+dy+10, fill="#4CAF50", outline="#2E7D32")
            cv.create_line(ix+10, iy+18, ix+10, iy+26, fill="#2E7D32", width=2)
        elif itype == "goldclover":
            glow = 3 + math.sin(f*0.2)*2
            cv.create_oval(ix-glow, iy-glow, ix+20+glow, iy+20+glow, outline="#FFF59D", width=1)
            for dx, dy in [(0,0),(10,0),(0,10),(10,10)]:
                cv.create_oval(ix+dx, iy+dy, ix+dx+10, iy+dy+10, fill="#FFD700", outline="#FFA000")
            cv.create_line(ix+10, iy+18, ix+10, iy+26, fill="#FFA000", width=2)
            cv.create_text(ix+10, iy+10, text="★", fill="#FFF8E1", font=("Helvetica", self._fs(8), "bold"))
        elif itype == "bug":          # 青虫（加点のみ）
            for seg in (0, 6, 12):
                cv.create_oval(ix+4+seg, iy+8, ix+12+seg, iy+16, fill="#8BC34A", outline="#558B2F")
            cv.create_oval(ix, iy+6, ix+9, iy+15, fill="#689F38", outline="#33691E")
            cv.create_line(ix+3, iy+6, ix+1, iy+1, fill="#33691E", width=1)
            cv.create_line(ix+6, iy+6, ix+8, iy+1, fill="#33691E", width=1)
            cv.create_oval(ix+2, iy+9, ix+4, iy+11, fill="#000", outline="")
        elif itype == "acorn":        # どんぐり
            cv.create_oval(ix+3, iy+8, ix+17, iy+22, fill="#A1724B", outline="#6D4C41")
            cv.create_arc(ix+2, iy+2, ix+18, iy+16, start=0, extent=180,
                          fill="#5D4037", outline="#3E2723", style="chord")
            cv.create_line(ix+10, iy+2, ix+10, iy-3, fill="#3E2723", width=2)
        elif itype == "feather":      # 金の羽根（無敵）
            glow = 3 + math.sin(f*0.25)*2
            cv.create_oval(ix-glow, iy-glow, ix+20+glow, iy+20+glow, outline="#FFE082", width=1)
            cv.create_polygon(ix+2, iy+18, ix+16, iy+2, ix+19, iy+6, ix+8, iy+19,
                              fill="#FFD700", outline="#FF8F00", smooth=True)
            cv.create_line(ix+4, iy+17, ix+17, iy+4, fill="#FFF8E1", width=1)
        elif itype == "dewdrop":      # 水滴（段階ジャンプ+1段）
            glow = 3 + math.sin(f*0.25)*2
            cv.create_oval(ix-glow, iy-glow, ix+20+glow, iy+20+glow, outline="#B3E5FC", width=1)
            cv.create_polygon(ix+10, iy+1, ix+4, iy+12, ix+16, iy+12, fill="#4FC3F7", outline="#0288D1")
            cv.create_oval(ix+3, iy+8, ix+17, iy+20, fill="#4FC3F7", outline="#0288D1")
            cv.create_oval(ix+7, iy+11, ix+11, iy+15, fill="#E1F5FE", outline="")

    # ── 敵キャラ描画（進化段階で出現が変わる10種＋ボス）─
    def _draw_enemy(self, obs):
        x, y, t, w, h = obs[0], obs[1], obs[2], obs[3], obs[4]
        f = self.frame_count
        cv = self.canvas

        if t in ("rock", "rock_big"):  # ゴツゴツした岩
            self._draw_rock(x, y, w, h)

        elif t == "snake":            # ヘビ（地を這う・長め）
            mid = y + h/2
            hx = x + 6
            # 二股の舌（先端を二又に）
            cv.create_line(hx-7, mid, hx-15, mid-3, fill="#E53935", width=2)
            cv.create_line(hx-7, mid, hx-15, mid+3, fill="#E53935", width=2)
            cv.create_line(hx-12, mid-1.5, hx-18, mid-3, fill="#E53935", width=2)
            cv.create_line(hx-12, mid+1.5, hx-18, mid+3, fill="#E53935", width=2)
            # 胴体（後ろほど細くなる長いうねり）
            segs = 8
            for i in range(1, segs):
                sx = hx + i*6
                sy = mid + math.sin(f*0.2 + i*0.8)*5
                r = max(2.5, 6.5 - i*0.45)
                cv.create_oval(sx-r, sy-r, sx+r, sy+r, fill="#43A047", outline="#2E7D32")
                # 背中の斑模様
                if i % 2 == 0:
                    cv.create_oval(sx-r*0.5, sy-r*0.6, sx+r*0.5, sy, fill="#1B5E20", outline="")
            # 頭
            cv.create_oval(hx-7, mid-6, hx+8, mid+6, fill="#43A047", outline="#2E7D32")
            cv.create_oval(hx-3, mid-3, hx, mid, fill="#FFEB3B", outline="")
            cv.create_oval(hx-2.5, mid-2.5, hx-0.5, mid-0.5, fill="#000", outline="")

        elif t == "tanuki":           # タヌキ（派手＝縞しっぽ・頬毛・濃淡）
            # ふさふさ縞しっぽ（右後方・先端は黒）
            cv.create_oval(x+w-8, y+h-16, x+w+12, y+h+4, fill="#6D4C41", outline="#3E2723", width=2)
            cv.create_arc(x+w-2, y+h-14, x+w+12, y+h+2, start=200, extent=140,
                          style="chord", fill="#3E2723", outline="")  # しっぽの黒い縞
            cv.create_oval(x+w+5, y+h-8, x+w+12, y+h-1, fill="#212121", outline="")  # 先端
            # 体（背は濃く腹は明るい二色）
            cv.create_oval(x+2, y+6, x+w-2, y+h, fill="#8D6E63", outline="#3E2723", width=2)
            cv.create_oval(x+4, y+5, x+w-6, y+16, fill="#6D4C41", outline="")        # 背中の濃い部分
            cv.create_oval(x+7, y+14, x+w-7, y+h, fill="#F5EFE6", outline="")        # 明るい腹
            # 耳（内側ピンク）
            cv.create_oval(x+2, y, x+11, y+11, fill="#5D4037", outline="#3E2723")
            cv.create_oval(x+14, y, x+23, y+11, fill="#5D4037", outline="#3E2723")
            cv.create_oval(x+5, y+3, x+9, y+8, fill="#A1887F", outline="")
            cv.create_oval(x+17, y+3, x+21, y+8, fill="#A1887F", outline="")
            # 頬のふさ毛
            cv.create_polygon(x-2, y+18, x+6, y+14, x+5, y+22, fill="#EFEBE9", outline="")
            # 目の周りの黒マスク（タヌキらしさ強調）
            cv.create_polygon(x+2, y+11, x+13, y+10, x+12, y+20, x+3, y+21,
                              fill="#212121", outline="")
            cv.create_oval(x+5, y+13, x+10, y+18, fill="#FFF", outline="")
            cv.create_oval(x+6.5, y+14.5, x+9, y+17, fill="#000", outline="")
            cv.create_oval(x+6, y+14.5, x+7.5, y+16, fill="#FFF", outline="")        # 目のハイライト
            # 鼻先
            cv.create_oval(x-1, y+16, x+5, y+22, fill="#3E2723", outline="#000")

        elif t == "fox":              # キツネ
            cv.create_polygon(x+w-4, y+6, x+w+10, y+2, x+w+12, y+14, x+w-4, y+18,
                              fill="#FF7043", outline="#E64A19", smooth=True)
            cv.create_oval(x+w+5, y+2, x+w+12, y+10, fill="#FFF", outline="")
            cv.create_oval(x+6, y+6, x+w-2, y+h, fill="#FF7043", outline="#E64A19")
            cv.create_rectangle(x+10, y+h-4, x+13, y+h+2, fill="#4E342E", outline="")
            cv.create_rectangle(x+20, y+h-4, x+23, y+h+2, fill="#4E342E", outline="")
            cv.create_oval(x+2, y+4, x+16, y+18, fill="#FF7043", outline="#E64A19")
            cv.create_polygon(x+3, y+6, x+1, y-4, x+9, y+3, fill="#E64A19", outline="")
            cv.create_polygon(x+10, y+4, x+12, y-4, x+16, y+5, fill="#E64A19", outline="")
            cv.create_polygon(x+2, y+10, x-8, y+13, x+2, y+16, fill="#FF8A65", outline="#E64A19")
            cv.create_oval(x-9, y+12, x-5, y+16, fill="#000", outline="")
            cv.create_oval(x+6, y+8, x+10, y+12, fill="#FFF", outline="")
            cv.create_oval(x+7, y+9, x+9, y+11, fill="#000", outline="")

        elif t == "weasel":           # イタチ
            cv.create_line(x+w-2, y+8, x+w+10, y+2, fill="#A1724B", width=4)
            cv.create_oval(x+2, y+4, x+w, y+h, fill="#C8A063", outline="#A1724B")
            cv.create_oval(x+6, y+10, x+w-2, y+h, fill="#F5E9C8", outline="")
            cv.create_oval(x-2, y+2, x+10, y+14, fill="#C8A063", outline="#A1724B")
            cv.create_oval(x+1, y, x+6, y+5, fill="#A1724B", outline="")
            cv.create_oval(x-3, y+8, x+1, y+12, fill="#000", outline="")
            cv.create_oval(x+3, y+5, x+6, y+8, fill="#000", outline="")
            cv.create_rectangle(x+8, y+h-3, x+11, y+h+2, fill="#A1724B", outline="")
            cv.create_rectangle(x+17, y+h-3, x+20, y+h+2, fill="#A1724B", outline="")

        elif t == "cat":              # ネコ
            cv.create_line(x+w-4, y+h-6, x+w+4, y+10, x+w-2, y+2,
                           fill="#607D8B", width=5, smooth=True)
            cv.create_oval(x+4, y+8, x+w-2, y+h, fill="#78909C", outline="#455A64")
            for sxx in (x+10, x+16, x+22):
                cv.create_line(sxx, y+10, sxx, y+h-2, fill="#546E7A", width=2)
            cv.create_rectangle(x+8, y+h-4, x+11, y+h+2, fill="#455A64", outline="")
            cv.create_rectangle(x+18, y+h-4, x+21, y+h+2, fill="#455A64", outline="")
            cv.create_oval(x, y+6, x+16, y+22, fill="#78909C", outline="#455A64")
            cv.create_polygon(x+1, y+8, x-1, y-2, x+8, y+6, fill="#78909C", outline="#455A64")
            cv.create_polygon(x+9, y+6, x+12, y-2, x+16, y+8, fill="#78909C", outline="#455A64")
            cv.create_polygon(x+3, y+6, x+2, y+1, x+7, y+5, fill="#F8BBD0", outline="")
            cv.create_oval(x+3, y+11, x+7, y+16, fill="#AEEA00", outline="")
            cv.create_oval(x+4.5, y+12, x+6, y+15.5, fill="#000", outline="")
            cv.create_oval(x-1, y+15, x+3, y+18, fill="#F48FB1", outline="")
            cv.create_line(x, y+16, x-8, y+14, fill="#FFF", width=1)
            cv.create_line(x, y+17, x-8, y+19, fill="#FFF", width=1)

        elif t == "crow":             # カラス（低空・大きめ）
            flap = math.sin(f*0.3)*9
            # 広げた翼（上下に大きく・羽先がギザギザ）
            cv.create_polygon(x+10, y+11, x+30, y-2-flap, x+34, y+6, x+26, y+5, x+30, y+11,
                              fill="#212121", outline="#000")
            cv.create_polygon(x+10, y+13, x+30, y+24+flap, x+34, y+16, x+26, y+15, x+30, y+11,
                              fill="#37474F", outline="#000")
            # 胴体
            cv.create_oval(x+3, y+5, x+22, y+22, fill="#212121", outline="#000", width=2)
            # 尾羽
            cv.create_polygon(x+18, y+10, x+34, y+12, x+18, y+18, fill="#1A1A1A", outline="#000")
            # 頭
            cv.create_oval(x-3, y+3, x+12, y+18, fill="#212121", outline="#000")
            # くちばし（左・大きめ）
            cv.create_polygon(x-3, y+7, x-15, y+10, x-3, y+14, fill="#FFB300", outline="#FF8F00")
            cv.create_line(x-13, y+10, x-4, y+10, fill="#FF8F00", width=1)
            # 鋭い赤目
            cv.create_oval(x+1, y+6, x+6, y+11, fill="#FFF", outline="")
            cv.create_oval(x+2.5, y+7.5, x+5, y+10, fill="#D50000", outline="")
            cv.create_line(x-1, y+5, x+6, y+6, fill="#000", width=2)   # 鋭い眉
            # 脚
            cv.create_line(x+8, y+20, x+7, y+25, fill="#FFB300", width=2)
            cv.create_line(x+14, y+20, x+15, y+25, fill="#FFB300", width=2)

        elif t == "gamecock":         # 闘鶏
            for col, dx, dy in [("#1B5E20",0,0),("#2E7D32",4,-4),("#FBC02D",8,-2)]:
                cv.create_polygon(x+w-8, y+h-6, x+w+8+dx, y+6+dy, x+w+2, y+h-2,
                                  fill=col, outline="", smooth=True)
            cv.create_oval(x+4, y+12, x+w-4, y+h-2, fill="#6D4C41", outline="#4E342E", width=2)
            cv.create_arc(x+8, y+16, x+w-8, y+h-4, start=20, extent=120, style="chord",
                          fill="#8D6E63", outline="#4E342E")
            cv.create_line(x+12, y+h-2, x+12, y+h+6, fill="#FFB300", width=3)
            cv.create_line(x+20, y+h-2, x+20, y+h+6, fill="#FFB300", width=3)
            cv.create_line(x+12, y+h+2, x+7, y+h+5, fill="#FFB300", width=2)
            cv.create_oval(x+2, y+4, x+16, y+20, fill="#8D6E63", outline="#4E342E")
            cv.create_polygon(x+3, y+4, x+1, y-3, x+6, y+2, x+9, y-3, x+12, y+2, x+14, y-2, x+14, y+6,
                              fill="#E53935", outline="#B71C1C")
            cv.create_oval(x+2, y+16, x+8, y+24, fill="#E53935", outline="#B71C1C")
            cv.create_polygon(x+2, y+10, x-7, y+12, x+2, y+15, fill="#FFB300", outline="#FF8F00")
            cv.create_oval(x+6, y+8, x+11, y+13, fill="#FFF", outline="#000")
            cv.create_oval(x+7, y+9, x+10, y+12, fill="#000", outline="")
            cv.create_line(x+5, y+7, x+11, y+9, fill="#B71C1C", width=2)

        elif t == "wilddog":          # 野犬
            run = (f//5) % 2
            cv.create_line(x+w-2, y+8, x+w+10, y+4, fill="#5D4037", width=4)
            cv.create_oval(x+6, y+6, x+w-2, y+h-2, fill="#8D6E63", outline="#5D4037")
            cv.create_line(x+12, y+h-4, x+9+run*4, y+h+4, fill="#5D4037", width=3)
            cv.create_line(x+24, y+h-4, x+27-run*4, y+h+4, fill="#5D4037", width=3)
            cv.create_oval(x-2, y+8, x+14, y+22, fill="#8D6E63", outline="#5D4037")
            cv.create_polygon(x+8, y+8, x+16, y+2, x+12, y+12, fill="#5D4037", outline="")
            cv.create_polygon(x, y+14, x-10, y+16, x, y+19, fill="#6D4C41", outline="#5D4037")
            cv.create_oval(x-11, y+15, x-7, y+19, fill="#000", outline="")
            cv.create_polygon(x-6, y+18, x-4, y+22, x-2, y+18, fill="#FFF", outline="")
            cv.create_oval(x+3, y+11, x+7, y+15, fill="#FF1744", outline="")
            cv.create_line(x+2, y+10, x+8, y+12, fill="#3E2723", width=2)

        elif t == "raptor":           # 猛禽（高速・低空）
            flap = math.sin(f*0.35)*5
            cv.create_polygon(x+10, y+8, x+30, y-2-flap, x+34, y+4, x+16, y+12,
                              fill="#546E7A", outline="#37474F")
            cv.create_polygon(x+10, y+10, x+30, y+18+flap, x+34, y+14, x+16, y+10,
                              fill="#455A64", outline="#37474F")
            cv.create_oval(x+2, y+5, x+18, y+17, fill="#607D8B", outline="#37474F")
            cv.create_line(x+6, y+12, x+16, y+12, fill="#ECEFF1", width=1)
            cv.create_line(x+6, y+14, x+16, y+14, fill="#ECEFF1", width=1)
            cv.create_oval(x-3, y+3, x+9, y+14, fill="#455A64", outline="#37474F")
            cv.create_polygon(x-3, y+7, x-11, y+8, x-7, y+12, x-3, y+11, fill="#FFC107", outline="#FF8F00")
            cv.create_oval(x+1, y+5, x+5, y+9, fill="#FFEB3B", outline="#000")
            cv.create_oval(x+2, y+6, x+4, y+8, fill="#000", outline="")
            cv.create_line(x+8, y+16, x+6, y+20, fill="#FFC107", width=2)
            cv.create_line(x+12, y+16, x+13, y+20, fill="#FFC107", width=2)

        elif t == "akuryo":           # 悪霊鴉ボス（炎攻撃3発で撃破）
            self._draw_akuryo(obs)

        else:                         # 万一の未知タイプは赤い卵で
            cv.create_oval(x, y, x+w, y+h, fill="#FF5252", outline="#D32F2F", width=2)

    def _draw_rock(self, x, y, w, h):
        cv = self.canvas
        # 本体（ゴツゴツした多角形）
        cv.create_polygon(
            x, y+h, x+w*0.10, y+h*0.50, x+w*0.30, y+h*0.20, x+w*0.50, y+h*0.06,
            x+w*0.72, y+h*0.18, x+w*0.92, y+h*0.48, x+w, y+h*0.78, x+w*0.88, y+h,
            fill="#7D7D7D", outline="#4E4E4E", width=2)
        # 上面の明るいファセット
        cv.create_polygon(
            x+w*0.30, y+h*0.20, x+w*0.50, y+h*0.06, x+w*0.72, y+h*0.18,
            x+w*0.58, y+h*0.42, x+w*0.40, y+h*0.42,
            fill="#9E9E9E", outline="")
        # 下部の濃いファセット
        cv.create_polygon(
            x, y+h, x+w*0.10, y+h*0.50, x+w*0.42, y+h*0.62, x+w*0.42, y+h,
            fill="#5E5E5E", outline="")
        # ひび割れ
        cv.create_line(x+w*0.44, y+h*0.22, x+w*0.50, y+h*0.6, x+w*0.40, y+h*0.92,
                       fill="#3E3E3E", width=1)
        cv.create_line(x+w*0.56, y+h*0.46, x+w*0.78, y+h*0.6, fill="#3E3E3E", width=1)
        # ハイライト
        cv.create_oval(x+w*0.46, y+h*0.16, x+w*0.56, y+h*0.28, fill="#BDBDBD", outline="")

    def _draw_akuryo(self, obs):
        x, y, w, h = obs[0], obs[1], obs[3], obs[4]
        hp = obs[6] if len(obs) > 6 else 2
        max_hp = 2
        f = self.frame_count
        cv = self.canvas
        bob = math.sin(f*0.09)*9
        by = y + bob
        cx, cy = x + w/2, by + h/2

        # ⓪ 地面の召喚魔法陣（影＋紫のリング）
        sig_y = 320
        sr = 56 + math.sin(f*0.09)*5
        cv.create_oval(cx-sr, sig_y-12, cx+sr, sig_y+12, fill="#1A0033", outline="#4A148C", width=2)
        cv.create_oval(cx-sr*0.66, sig_y-8, cx+sr*0.66, sig_y+8, outline="#7B1FA2", width=1)
        for i in range(6):
            ang = f*0.03 + i*1.047
            cv.create_line(cx, sig_y, cx+math.cos(ang)*sr, sig_y+math.sin(ang)*12,
                           fill="#311B92", width=1)

        # ① 巨大な禍々しいオーラ（多重リング＋脈動）
        pulse = 14 + math.sin(f*0.16)*9
        for rr, col, wd in [(60+pulse, "#1A0033", 2), (52+pulse, "#311B92", 2),
                            (44+pulse, "#4A148C", 3), (34+pulse, "#7B1FA2", 4),
                            (26+pulse, "#9C27B0", 2)]:
            cv.create_oval(cx-rr, cy-rr*0.92, cx+rr, cy+rr*0.92, outline=col, width=wd)

        # ② 取り巻く黒紫の鬼火（多数・揺らめき）
        for i in range(14):
            ang = f*0.04 + i*0.45
            rad = 44 + math.sin(f*0.1 + i)*7
            fx = cx + math.cos(ang)*rad
            fy = cy + math.sin(ang)*rad*0.85
            fl = 11 + (i % 3)*4
            cv.create_polygon(fx, fy-fl, fx-6, fy+6, fx+6, fy+6,
                              fill=["#7B1FA2","#9C27B0","#4A148C","#6A1B9A"][i % 4], outline="")
        # 舞い上がる残り火（ランダムなちらつき）
        for _ in range(6):
            ex = cx + random.uniform(-w*0.5, w*0.5)
            ey = cy + random.uniform(-h*0.4, h*0.5)
            es = random.uniform(2, 5)
            cv.create_oval(ex-es, ey-es, ex+es, ey+es,
                           fill=random.choice(["#CE93D8","#E1BEE7","#9C27B0"]), outline="")
        # 立ち昇る黒紫の炎
        for i in range(7):
            fx = cx - 36 + i*12 + math.sin(f*0.2 + i)*4
            cv.create_polygon(fx, by+h+8, fx-7, by+h-10, fx+7, by+h-10,
                              fill=["#4A148C","#7B1FA2","#311B92"][i % 3], outline="")

        # ③ ぼろぼろの影のマント（胴の後ろに大きく広がる）
        cv.create_polygon(cx-6, by+8, x+w+10, by+24, x+w-4, by+h+18,
                          cx+6, by+h+6, x-2, by+h+18, x-14, by+24,
                          fill="#0A0A0A", outline="#311B92", width=1)

        # ④ 巨大な裂けた翼（二段の鋭い羽根・羽ばたき）
        flap = math.sin(f*0.2)*16
        # 右翼
        cv.create_polygon(cx, cy-12, x+w+44, by-14-flap, x+w+34, by+8,
                          x+w+46, by+18, x+w+28, by+24, x+w+40, by+34,
                          x+w+18, by+34, cx+12, cy+14,
                          fill="#0D0D0D", outline="#7B1FA2", width=2)
        # 左翼
        cv.create_polygon(cx, cy-12, x-44, by-14-flap, x-34, by+8,
                          x-46, by+18, x-28, by+24, x-40, by+34,
                          x-18, by+34, cx-12, cy+14,
                          fill="#0D0D0D", outline="#7B1FA2", width=2)

        # ⑤ 胴体（黒・縁に紫の燐光）＋肋骨状の骸骨模様
        cv.create_oval(x+18, by+14, x+w-18, by+h, fill="#141414", outline="#7B1FA2", width=2)
        for ry in range(3):
            yy = by + 26 + ry*9
            cv.create_line(cx-12, yy, cx+12, yy, fill="#4A148C", width=2)
        # 胸の燐光紋（逆三角の魔印）
        cv.create_polygon(cx, by+22, cx-9, by+36, cx, by+46, cx+9, by+36,
                          fill="#7B1FA2", outline="#CE93D8")
        # 鉤爪の脚
        for lx in (cx-12, cx+12):
            cv.create_line(lx, by+h-4, lx-3, by+h+12, fill="#263238", width=3)
            cv.create_line(lx-3, by+h+12, lx-8, by+h+18, fill="#263238", width=2)
            cv.create_line(lx-3, by+h+12, lx+2, by+h+18, fill="#263238", width=2)
        # 裂けた尾羽
        for tdx in (-12, 0, 12):
            cv.create_polygon(cx+tdx, by+h-4, cx+tdx-5, by+h+20, cx+tdx+5, by+h+20,
                              fill="#0D0D0D", outline="#4A148C")

        # ⑥ 頭部
        hx0 = x + 16
        cv.create_oval(hx0, by+2, hx0+30, by+32, fill="#141414", outline="#7B1FA2", width=2)
        # 鋭く長い角（6本・王冠状）
        horns = [(hx0+2, by+6, hx0-6, by-20, hx0+10),
                 (hx0+9, by+2, hx0+6, by-26, hx0+16),
                 (hx0+16, by, hx0+18, by-30, hx0+23),
                 (hx0+23, by+2, hx0+28, by-26, hx0+28),
                 (hx0+29, by+6, hx0+38, by-18, hx0+33)]
        for a, b, c, d, e in horns:
            cv.create_polygon(a, b, c, d, e, b+2, fill="#1A1A1A", outline="#9C27B0", width=1)
        # 開いた牙の口（あぎと）
        cv.create_polygon(hx0+2, by+18, hx0-16, by+20, hx0-4, by+30, hx0+8, by+28,
                          fill="#1A0000", outline="#000")
        for tx in (hx0-12, hx0-6, hx0, hx0+4):
            cv.create_polygon(tx, by+20, tx+2, by+26, tx+4, by+20, fill="#FFEBEE", outline="")
        for tx in (hx0-9, hx0-3, hx0+2):
            cv.create_polygon(tx, by+29, tx+2, by+23, tx+4, by+29, fill="#FFEBEE", outline="")

        # ⑦ 巨大な赤い光る目（グロー＋瞳）＋額の第三の目
        eye_glow = "#FF5252" if (f//6) % 2 == 0 else "#FF1744"
        for ex in (hx0+6, hx0+19):
            cv.create_oval(ex-3, by+7, ex+11, by+21, fill="#3E0000", outline="")
            cv.create_oval(ex, by+9, ex+9, by+19, fill=eye_glow, outline="#FFCDD2", width=2)
            cv.create_oval(ex+3, by+12, ex+6, by+16, fill="#FFF59D", outline="")
        # 怒りの眉
        cv.create_line(hx0+2, by+4, hx0+13, by+9, fill="#9C27B0", width=3)
        cv.create_line(hx0+30, by+4, hx0+19, by+9, fill="#9C27B0", width=3)
        # 第三の目（額）
        teye = "#FFEA00" if (f//8) % 2 == 0 else "#FF6D00"
        cv.create_polygon(hx0+13, by-2, hx0+9, by+4, hx0+13, by+8, hx0+17, by+4,
                          fill=teye, outline="#000")
        cv.create_oval(hx0+12, by+2, hx0+14, by+5, fill="#000", outline="")

        # ⑧ 被弾フラッシュ
        if self.akuryo_hit_flash > 0:
            cv.create_oval(cx-62, cy-56, cx+62, cy+56, outline="#FFFFFF", width=5)
            cv.create_oval(cx-52, cy-46, cx+52, cy+46, outline="#E1BEE7", width=3)

        # ⑨ HPゲージ＋名札
        for i in range(max_hp):
            pc = "#FF1744" if i < hp else "#424242"
            cv.create_oval(cx-15+i*18, by-30, cx-1+i*18, by-16, fill=pc, outline="#FFF59D", width=1)
        cv.create_text(cx, by-42, text="☠ 悪 霊 鴉 ☠", fill="#CE93D8",
                       font=("Helvetica", self._fs(12), "bold"))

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
            # 鋭いカギ爪（黄色いフック）
            for cx_, cy_ in [(x+2,y+60+leg_o1),(x+8,y+62+leg_o1),(x+14,y+60+leg_o1),
                             (x+30,y+60+leg_o2),(x+36,y+62+leg_o2),(x+42,y+60+leg_o2)]:
                self.canvas.create_line(cx_,cy_,cx_-2,cy_+5,cx_+1,cy_+6,fill="#FFB300",width=2,tags=tag)
            # 鋭い眼光（鋭角の眉＋ハイライト）
            self.canvas.create_line(x+8,y+1,x+22,y-2,fill="#2E1B12",width=2,tags=tag)
            self.canvas.create_line(x+22,y-2,x+24,y+2,fill="#2E1B12",width=2,tags=tag)
            self.canvas.create_oval(x+12,y+3,x+14.5,y+5.5,fill="#FFFFFF",outline="",tags=tag)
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
            # 短く丸い羽角（🦉絵文字風・白っぽい）
            self.canvas.create_polygon(x+5,y+0,x+11,y-15,x+21,y-1,
                                       fill="#ECEFF1",outline="#B0BEC5",width=1,smooth=True,tags=tag)
            self.canvas.create_polygon(x+23,y-1,x+33,y-15,x+39,y+0,
                                       fill="#ECEFF1",outline="#B0BEC5",width=1,smooth=True,tags=tag)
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

            # アイテム（クローバー＋追加5種）
            for item in self.items:
                self._draw_item(item)

            for p in self.eagle_wind_particles:
                px, py, ps = p[0], p[1], p[2]
                if ps > 0:
                    self.canvas.create_oval(px-ps//2, py-ps//2, px+ps//2, py+ps//2, fill=p[6], outline="")

            for ftr in self.eagle_feathers:
                fx, fy, fa = ftr[0], ftr[1], ftr[4]
                dx, dy = math.cos(fa)*4, math.sin(fa)*7
                self.canvas.create_polygon(fx-dx, fy-dy, fx-dy*0.4, fy+dx*0.4,
                                           fx+dx, fy+dy, fx+dy*0.4, fy-dx*0.4,
                                           fill=ftr[5], outline="#2E1B12", smooth=True)
                self.canvas.create_line(fx-dx, fy-dy, fx+dx, fy+dy, fill="#2E1B12", width=1)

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

            # 障害物（敵キャラ）
            charm_on = (cs == 7 and self.owl_charm_timer > 0)
            for obs in self.obstacles:
                invisible = (len(obs) > 6 and obs[6] is True)
                # 幻惑時：敵が幽霊色になって流れるトレイル（夜の狩人）
                if charm_on and not invisible and obs[2] != "akuryo":
                    for k in range(3, 0, -1):
                        gx = obs[0] + k*9
                        gcol = ["#7C4DFF","#B388FF","#E1BEE7"][k-1]
                        self.canvas.create_oval(gx, obs[1]+2, gx+obs[3], obs[1]+obs[4]+2,
                                                outline=gcol, width=1)
                if invisible:
                    # フクロウの墨で見えにくくなった敵は淡い青シルエット
                    self.canvas.create_oval(obs[0], obs[1], obs[0]+obs[3], obs[1]+obs[4],
                                            fill="#90CAF9", outline="#42A5F5", width=2)
                else:
                    self._draw_enemy(obs)
                    if charm_on and obs[2] != "akuryo":
                        # 幽霊色の縁取り
                        self.canvas.create_oval(obs[0]-2, obs[1]-2, obs[0]+obs[3]+2, obs[1]+obs[4]+2,
                                                outline="#7C4DFF", width=2)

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
                # 金色の集中線（狩りの鋭さ）
                gcx = self.dino_x + self.dino_w//2
                gcy = self.dino_y + self.dino_h//2
                for li in range(12):
                    ang = li*(math.pi*2/12) + self.frame_count*0.12
                    self.canvas.create_line(gcx+math.cos(ang)*78, gcy+math.sin(ang)*78,
                                            gcx+math.cos(ang)*44, gcy+math.sin(ang)*44,
                                            fill="#FFD54F", width=2)

            if cs == 6 and self.eagle_impact_timer > 0:
                elapsed = 25 - self.eagle_impact_timer; r = elapsed*8
                self.canvas.create_oval(self.dino_x+22-r, self.eagle_landing_y-r//2,
                                        self.dino_x+22+r, self.eagle_landing_y+r//2,
                                        outline="#FFCC02", width=max(1, 3-elapsed//8))

            if self.flame_effect_timer > 0:
                fx1,fy1 = self.dino_x+self.dino_w, self.dino_y+self.dino_h//2
                fx2,fy2 = self.flame_target_x, self.flame_target_y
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

            # 悪霊鴉撃破の画面フラッシュ
            if self.boss_defeat_flash > 0:
                self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="",
                                             outline="#FFFFFF", width=int(self.boss_defeat_flash))
                if self.boss_defeat_flash > 18:
                    self.canvas.create_text(WIDTH//2, 150, text="☠ 悪霊鴉 撃破！ ☠",
                                            fill="#FF1744", font=("Helvetica", self._fs(24), "bold"))

            # フローティング加点・撃破表示
            for pp in self.popups:
                px, py, ptxt, pcol, plife = pp
                if ptxt:
                    fsz = 15 if "撃破" in ptxt else 13
                    self.canvas.create_text(px, py, text=ptxt, fill=pcol,
                                            font=("Helvetica", self._fs(fsz), "bold"))

            # HUD
            tc = "#FFFFFF" if (s >= 50 or cs == 9) else "#535353"
            self.canvas.create_text(700, 20, text=f"SCORE: {s}",
                                    fill=tc, font=("Arial", self._fs(16), "bold"))
            self.canvas.create_text(110, 20, text=f"DIST: {int(self.distance)}m",
                                    fill=tc, font=("Arial", self._fs(16), "bold"))
            self.canvas.create_text(WIDTH//2, 20,
                                    text=f"【{self.get_stage_name(cs)}】",
                                    fill=tc, font=("Arial", self._fs(13), "bold"))

            # アイテムバフのインジケーター
            buff_y = 44
            if self.item_invincible > 0:
                self.canvas.create_text(700, buff_y, anchor="e",
                    text=f"🪶 無敵 {self.item_invincible//60 + 1}s",
                    fill="#FFD700", font=("Helvetica", self._fs(12), "bold"))
                buff_y += 20
            if self.jump_boost_timer > 0:
                self.canvas.create_text(700, buff_y, anchor="e",
                    text=f"💧 ジャンプ+1 {self.jump_boost_timer//60 + 1}s",
                    fill="#4FC3F7", font=("Helvetica", self._fs(12), "bold"))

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
                ("たまご〜にわとり", "1回ジャンプ／鷲25〜2段・雷鳥40〜3段ジャンプ"),
                ("不死鳥（45〜）",   "炎ビーム＋2回復活。悪霊鴉は炎2発で撃破！"),
                ("障害物",           "岩は全段階に出現。進化で敵も変化（ヘビ・タヌキ・闘鶏など）"),
                ("飛ぶ敵",           "カラス・猛禽はジャンプし過ぎると当たる！"),
                ("クローバー/どんぐり", "スコア+3 / +5。黄金クローバーは+10"),
                ("虫",               "スコア+2"),
                ("金の羽根🪶",        "一定時間 無敵（敵を蹴散らす）"),
                ("水滴💧",           "一定時間 段階ジャンプ+1段"),
                ("ミッション",       "毎プレイ3つのお題を達成しよう！"),
                ("難易度／スキン",    "タイトルで選択して決定"),
            ]
            for i, (title, desc) in enumerate(guide):
                self.canvas.create_text(100, 95+i*26, text=f"【{title}】",
                                        anchor="w", fill="#00838F",
                                        font=("Helvetica", self._fs(9), "bold"))
                self.canvas.create_text(300, 95+i*26, text=desc,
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
