# -*- coding: utf-8 -*-
"""
新デザイン試作（雷鳥・不死鳥）。
上段=現行 / 下段=新デザイン を並べて比較キャプチャする。
使い方: python preview2.py [frame] [out.png]
"""
import sys, time, math, ctypes, tkinter as tk
from PIL import ImageGrab

# プロセスをDPI対応にして tk描画とImageGrabを物理px 1:1 に揃える（Tk生成前に実行）
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

import hiyoko_max as H

# ─────────────────────────────────────────────
#  共通ヘルパー：流麗なフェザー/フレームのブレード
# ─────────────────────────────────────────────
def blade(cv, sx, sy, ang, length, width, fill, outline="", bow=0.0, tag="c"):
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

def bolt(cv, x1, y1, x2, y2, col, w, tag="c"):
    """ジグザグの稲妻ライン"""
    mx = (x1 + x2) / 2 + (y2 - y1) * 0.12
    my = (y1 + y2) / 2 + (x1 - x2) * 0.12
    cv.create_line(x1, y1, mx, my, x2, y2, fill=col, width=w, tags=tag)

# ─────────────────────────────────────────────
#  雷鳥 NEW
# ─────────────────────────────────────────────
def draw_thunderbird_new(cv, x, y, frame, charge=0.0, full=False, show_gauge=True, tag="c"):
    cx = x + 23
    wb = math.sin(frame * 0.18)
    flap = wb * 0.12 + 0.10          # 常に少し上げ気味で力強く
    if full:
        c_wd, c_wm, c_wl = "#FF8F00", "#FFC107", "#FFE082"   # 濃→淡の金グラデ
        c_body, c_belly, c_edge = "#FFB300", "#FFF8E1", "#FFFFFF"
        c_elec, c_head = "#FFFFFF", "#FFCA28"
        c_out = "#7A3B00"
    else:
        c_wd, c_wm, c_wl = "#0D47A1", "#1E88E5", "#64B5F6"
        c_body, c_belly, c_edge = "#0A2472", "#E1F5FE", "#00E5FF"
        c_elec, c_head = "#40C4FF", "#1565C0"
        c_out = "#05173A"

    # 稲妻オーラ（同心円をやめ、放射する骨太の稲妻）
    n_bolt = 6
    reach = 34 + charge * 32
    for i in range(n_bolt):
        a = i * (2 * math.pi / n_bolt) + frame * 0.05
        r0 = 28
        bx1 = cx + math.cos(a) * r0;       by1 = (y + 24) + math.sin(a) * r0
        bx2 = cx + math.cos(a) * reach;    by2 = (y + 24) + math.sin(a) * reach
        bolt(cv, bx1, by1, bx2, by2, "#FFFFFF" if full else c_edge, 3 if full else 2, tag)
        if full:  # フルチャージは二重で眩しく
            bolt(cv, bx1, by1, bx2, by2, "#FFF176", 1, tag)

    # 尾（太い稲妻状の尾羽・下後方へ）
    for ti in range(3):
        off = (ti - 1) * 11
        a = math.radians(90 + (ti - 1) * 16)
        sway = math.sin(frame * 0.14 + ti) * 0.05
        blade(cv, cx + off, y + 46, a + sway, 34, 7,
              [c_wm, c_wd, c_wm][ti], outline=c_out, bow=5, tag=tag)
        # 先端のスパーク
        tx = cx + off + math.cos(a) * 34; ty2 = (y + 46) + math.sin(a) * 34
        cv.create_polygon(tx, ty2, tx - 4, ty2 + 9, tx + 1, ty2 + 5, tx + 5, ty2 + 11,
                          fill=c_elec, outline="", tags=tag)

    # ── 翼（上方へ力強くスイープ：膜＋風切り羽で一枚の翼に）──
    def wtip(sx, sy, deg, ln, fl):
        a = math.radians(deg) + fl
        return sx + math.cos(a) * ln, sy + math.sin(a) * ln

    lsx, lsy = x + 10, y + 21
    rsx, rsy = x + 36, y + 21
    L = [(196, 46, 7, c_wd), (210, 62, 8, c_wm), (224, 78, 10, c_wd),
         (238, 70, 8, c_wl), (252, 56, 7, c_wm)]
    R = [(344, 46, 7, c_wd), (330, 62, 8, c_wm), (316, 78, 10, c_wd),
         (302, 70, 8, c_wl), (288, 56, 7, c_wm)]
    # 翼の土台（羽先の外周をなぞった膜）で隙間を埋める
    lt0 = wtip(lsx, lsy, 196, 50, flap); lt2 = wtip(lsx, lsy, 224, 82, flap); lt4 = wtip(lsx, lsy, 252, 60, flap)
    cv.create_polygon(lsx + 4, lsy + 6, lt0[0], lt0[1], lt2[0], lt2[1], lt4[0], lt4[1], lsx - 2, lsy + 8,
                      fill=c_wd, outline="", smooth=True, tags=tag)
    rt0 = wtip(rsx, rsy, 344, 50, -flap); rt2 = wtip(rsx, rsy, 316, 82, -flap); rt4 = wtip(rsx, rsy, 288, 60, -flap)
    cv.create_polygon(rsx - 4, rsy + 6, rt0[0], rt0[1], rt2[0], rt2[1], rt4[0], rt4[1], rsx + 2, rsy + 8,
                      fill=c_wd, outline="", smooth=True, tags=tag)
    # 風切り羽（土台の上に重ねてディテール）
    for deg, ln, wd, col in L:
        blade(cv, lsx, lsy, math.radians(deg) + flap, ln, wd, col, outline=c_out, bow=-4, tag=tag)
    for deg, ln, wd, col in R:
        blade(cv, rsx, rsy, math.radians(deg) - flap, ln, wd, col, outline=c_out, bow=4, tag=tag)

    # ── 胴（流線型のダイヤ/リーフ）──
    cv.create_polygon(cx, y - 2, x + 43, y + 21, cx + 3, y + 51, cx - 3, y + 51, x + 3, y + 21,
                      fill=c_body, outline=c_edge, width=2, smooth=True, tags=tag)
    # 腹のハイライト（小さめにして胴色を残す）
    cv.create_polygon(cx, y + 12, x + 14, y + 46, x + 32, y + 46,
                      fill=c_belly, outline="", smooth=True, tags=tag)
    # 胸の電気ベイン
    cv.create_line(cx + 1, y + 10, cx - 5, y + 24, cx + 4, y + 28, cx - 2, y + 44,
                   fill=c_elec, width=2, tags=tag)

    # ── 頭（角張ったシャープな頭）──
    cv.create_polygon(cx - 9, y + 3, cx, y - 12, cx + 9, y + 3, cx + 6, y + 11, cx - 6, y + 11,
                      fill=c_head, outline=c_edge, width=1, smooth=True, tags=tag)
    # 稲妻クレスト（後方へ跳ねる）
    cv.create_polygon(cx - 1, y - 8, cx - 10, y - 26, cx - 3, y - 18, cx - 7, y - 34,
                      cx + 2, y - 20, cx - 1, y - 12,
                      fill=c_elec, outline=c_edge, width=1, tags=tag)
    # くちばし（鋭い三角）
    cv.create_polygon(cx + 7, y + 1, cx + 21, y + 5, cx + 7, y + 9,
                      fill="#FFB300", outline="#E65100", width=1, tags=tag)
    cv.create_polygon(cx + 7, y + 5, cx + 17, y + 7, cx + 7, y + 9,
                      fill="#FF8F00", outline="", tags=tag)
    # 目（光彩）
    cv.create_oval(cx - 6, y - 2, cx + 2, y + 6, fill="#FFD600", outline="#E65100", width=1, tags=tag)
    cv.create_oval(cx - 4, y, cx, y + 4, fill="#1A0A00", outline="", tags=tag)
    cv.create_oval(cx - 4, y, cx - 2, y + 2, fill="#FFFFFF", outline="", tags=tag)

    # ── 電撃チャージゲージ（クレストの上にクリーンに配置）──
    if show_gauge:
        bw = 46; yb = y - 44; blink = (frame // 5) % 2 == 0
        cv.create_rectangle(x, yb, x + bw, yb + 4, fill="#050D1A", outline=c_edge, width=1, tags=tag)
        if charge >= 1.0:
            fc = "#FFFFFF" if blink else "#FFD600"
        elif charge > 0.8:
            fc = "#FFD600"
        elif charge > 0.5:
            fc = "#40C4FF"
        else:
            fc = "#00E5FF"
        cv.create_rectangle(x + 1, yb + 1, x + 1 + int(charge * bw), yb + 3, fill=fc, outline="", tags=tag)
        if charge >= 1.0 and blink:
            cv.create_rectangle(x, yb, x + bw, yb + 4, outline="#FFFFFF", width=2, tags=tag)
        cv.create_text(x + bw + 12, yb + 2, text="⚡", fill=c_edge, font=("Arial", 9, "bold"), tags=tag)

# ─────────────────────────────────────────────
#  不死鳥 NEW
# ─────────────────────────────────────────────
def draw_phoenix_new(cv, x, y, frame, lives=2, invincible=0, flame=0.6, show_gauge=True, tag="c"):
    cx = x + 26
    wb = math.sin(frame * 0.20)
    pulse = math.sin(frame * 0.16) * 4
    c_deep, c_red, c_org, c_amb, c_gold = "#FF1744", "#FF3D00", "#FF6D00", "#FF9100", "#FFEA00"

    # 立ち昇る炎オーラ（同心円をやめる）
    for i in range(6):
        a = -math.pi / 2 + (i - 2.5) * 0.34
        r = 30 + pulse + (i % 2) * 6
        ex = cx + math.cos(a) * r
        ey = (y + 22) + math.sin(a) * r
        blade(cv, ex, ey, a, 16 + (i % 2) * 8, 4,
              [c_gold, c_amb, c_org][i % 3], outline="", bow=2, tag=tag)

    # ── 長い流れる尾羽 ──
    for ti in range(4):
        off = (ti - 1.5) * 9
        a = math.radians(90 + (ti - 1.5) * 10)
        bend = math.sin(frame * 0.13 + ti) * 0.06
        blade(cv, cx + off, y + 48, a + bend, 64 + ti * 6, 6,
              [c_red, c_org, c_amb, c_gold][ti % 4], outline="", bow=10, tag=tag)
    # 尾先の金の炎
    for ti in range(4):
        off = (ti - 1.5) * 9
        a = math.radians(90 + (ti - 1.5) * 10)
        ex = cx + off + math.cos(a) * (64 + ti * 6)
        ey = (y + 48) + math.sin(a) * (64 + ti * 6)
        blade(cv, ex, ey, a, 14, 3, c_gold, outline="", bow=3, tag=tag)

    # ── 翼（上方へ伸びる流麗な炎フェザー）──
    lsx, lsy = x + 12, y + 26
    Lp = [(200, 92, 9, c_red), (210, 80, 8, c_org), (221, 66, 7, c_amb), (233, 52, 6, c_gold)]
    for deg, ln, wd, col in Lp:
        blade(cv, lsx, lsy, math.radians(deg), ln, wd, col, outline="", bow=-10, tag=tag)
    rsx, rsy = x + 40, y + 26
    Rp = [(340, 92, 9, c_red), (330, 80, 8, c_org), (319, 66, 7, c_amb), (307, 52, 6, c_gold)]
    for deg, ln, wd, col in Rp:
        blade(cv, rsx, rsy, math.radians(deg), ln, wd, col, outline="", bow=10, tag=tag)

    # ── 胴（エレガントなティアドロップ + 炎グラデ）──
    cv.create_polygon(cx, y - 2, x + 48, y + 26, cx + 4, y + 54, cx - 4, y + 54, x + 4, y + 26,
                      fill=c_red, outline=c_org, width=2, smooth=True, tags=tag)
    cv.create_polygon(cx, y + 6, x + 42, y + 28, cx + 3, y + 50, cx - 3, y + 50, x + 10, y + 28,
                      fill=c_org, outline="", smooth=True, tags=tag)
    cv.create_polygon(cx, y + 14, x + 38, y + 30, cx, y + 46, x + 14, y + 30,
                      fill=c_amb, outline="", smooth=True, tags=tag)
    cv.create_oval(cx - 7, y + 22, cx + 7, y + 38, fill=c_gold, outline="", tags=tag)

    # ── 首・頭（優雅に上へ）──
    cv.create_polygon(cx + 2, y + 2, cx + 12, y - 14, cx + 8, y - 2,
                      fill=c_org, outline="", smooth=True, tags=tag)
    cv.create_oval(cx + 1, y - 20, cx + 19, y - 2, fill=c_org, outline=c_amb, width=1, tags=tag)
    # 炎の冠（3枚の上昇する炎）
    for ci in range(3):
        cxo = (ci - 1) * 6
        sway = math.sin(frame * 0.22 + ci) * 0.08
        blade(cv, cx + 10 + cxo, y - 16, math.radians(270) + sway, 22 + ci * 2, 4,
              [c_gold, c_amb, c_red][ci], outline="", bow=3, tag=tag)
    # くちばし
    cv.create_polygon(cx + 17, y - 13, cx + 30, y - 9, cx + 17, y - 5,
                      fill=c_gold, outline=c_org, width=1, tags=tag)
    # 目
    cv.create_oval(cx + 9, y - 14, cx + 15, y - 8, fill="#3E0A00", outline="", tags=tag)
    cv.create_oval(cx + 10, y - 13, cx + 12, y - 11, fill="#FFFFFF", outline="", tags=tag)

    if invincible > 0 and (invincible // 5) % 2 == 0:
        fs = 30 + int(abs(pulse) * 2)
        cv.create_oval(cx - 26 - fs, y + 22 - 26 - fs, cx + 26 + fs, y + 22 + 26 + fs,
                       outline=c_gold, width=3, tags=tag)

    # ── ゲージ（炎チャージ／ライフ＋ハート）を冠の上に配置 ──
    if show_gauge:
        bw = 52
        # ハート（最上段）
        for li in range(2):
            hc = "#FF1744" if li < lives else "#5A0000"
            cv.create_text(x + 8 + li * 13, y - 62, text="♥", fill=hc,
                           font=("Arial", 10, "bold"), tags=tag)
        # 炎チャージバー
        yf = y - 54
        cv.create_rectangle(x, yf, x + bw, yf + 4, fill="#330000", outline="#FF6D00", width=1, tags=tag)
        cv.create_rectangle(x + 1, yf + 1, x + 1 + int(flame * bw), yf + 3, fill="#FF9100", outline="", tags=tag)
        # ライフバー
        yl = y - 47
        lr = lives / 2; lc = "#FF1744" if lives == 1 else "#FF6D00"
        cv.create_rectangle(x, yl, x + bw, yl + 5, fill="#550000", outline="#FF3D00", width=1, tags=tag)
        cv.create_rectangle(x + 1, yl + 1, x + 1 + int((bw - 2) * lr), yl + 4, fill=lc, outline="", tags=tag)


# ─────────────────────────────────────────────
#  比較ハーネス
# ─────────────────────────────────────────────
H.PiyokoGame.game_loop = lambda self: None
root = tk.Tk()
root.title("preview2")
root.geometry("+0+0")
game = H.PiyokoGame(root)
game.reset_game_variables()
game.canvas.pack_forget()
game.reset_btn.master.pack_forget()

W, Hh = 1180, 600
cv = tk.Canvas(root, width=W, height=Hh, bg="#0A1929", highlightthickness=0)
cv.pack()
game.canvas = cv

frame = int(sys.argv[1]) if len(sys.argv) > 1 else 9

def lbl(x, yy, t, col="#FFFFFF", sz=13):
    cv.create_text(x, yy, text=t, fill=col, font=("Arial", sz, "bold"))

cv.create_line(0, 305, W, 305, fill="#37474F", width=1)
lbl(90, 18, "▼ 現行 (OLD)", "#90A4AE", 15)
lbl(90, 322, "▼ 新デザイン (NEW)", "#80D8FF", 15)

# OLD（上段）
OY = 150
game.thunder_charge = game.thunder_max
game.static_sparks = []
lbl(150, 45, "雷鳥 FULL", "#FFD600")
game.draw_character(150, OY, 9, frame, False, False, 0, False)
game.thunder_charge = int(game.thunder_max * 0.3)
game.static_sparks = []
lbl(440, 45, "雷鳥 30%", "#00E5FF")
game.draw_character(440, OY, 9, frame, False, False, 0, False)
game.phoenix_lives = 2; game.flame_charge = int(game.flame_max * 0.6); game.phoenix_invincible = 0
lbl(720, 45, "不死鳥", "#FF6D00")
game.draw_character(720, OY, 10, frame, False, False, 0, False)

# NEW（下段）
NY = 445
lbl(150, 345, "雷鳥 FULL", "#FFD600")
draw_thunderbird_new(cv, 150, NY, frame, charge=1.0, full=True)
lbl(440, 345, "雷鳥 30%", "#00E5FF")
draw_thunderbird_new(cv, 440, NY, frame, charge=0.3, full=False)
lbl(720, 345, "不死鳥 (life2)", "#FF6D00")
draw_phoenix_new(cv, 720, NY, frame, lives=2, invincible=0, flame=0.6)
lbl(980, 345, "不死鳥 無敵(life1)", "#FFEA00")
draw_phoenix_new(cv, 980, NY, frame, lives=1, invincible=80, flame=1.0)

root.attributes("-topmost", True)
root.lift(); root.focus_force()
for _ in range(5):
    root.update_idletasks(); root.update(); time.sleep(0.12)

# DPI対応プロセスなので winfo と ImageGrab はどちらも物理px（1:1）
x0 = cv.winfo_rootx(); y0 = cv.winfo_rooty()
w = cv.winfo_width(); h = cv.winfo_height()
img = ImageGrab.grab(bbox=(x0, y0, x0 + w, y0 + h))
out = sys.argv[2] if len(sys.argv) > 2 else "preview_new.png"
img.save(out)
print("saved", out, img.size)
root.destroy()
