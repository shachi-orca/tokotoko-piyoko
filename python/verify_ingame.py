# -*- coding: utf-8 -*-
"""本体 draw_character そのもので stage9(案B)/stage10 を描画して最終確認。"""
import sys, time, ctypes, tkinter as tk
from PIL import ImageGrab
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass
from hiyoko_max import PiyokoGame

PiyokoGame.game_loop = lambda self: None
root = tk.Tk(); root.geometry("+0+0")
game = PiyokoGame(root); game.reset_game_variables()
game.canvas.pack_forget(); game.reset_btn.master.pack_forget()
cv = tk.Canvas(root, width=1160, height=340, bg="#0A1929", highlightthickness=0)
cv.pack(); game.canvas = cv
def lbl(x, t, c="#FFF"): cv.create_text(x, 30, text=t, fill=c, font=("Arial", 13, "bold"))

# stage9 案B：青30% / フル(frame9=青) / フル(frame10=金)
game.thunder_charge = int(game.thunder_max*0.3); game.static_sparks=[]
lbl(150, "雷鳥B 青30%", "#00E5FF"); game.draw_character(150-23, 150, 9, 8, False, False, 0, False)
game.thunder_charge = game.thunder_max; game.static_sparks=[]
lbl(420, "雷鳥B フル(青f9)", "#80D8FF"); game.draw_character(420-23, 150, 9, 9, False, False, 0, False)
lbl(690, "雷鳥B フル(金f10)", "#FFD600"); game.draw_character(690-23, 150, 9, 10, False, False, 0, False)
game.phoenix_lives=2; game.flame_charge=int(game.flame_max*0.6); game.phoenix_invincible=0
lbl(950, "不死鳥", "#FF6D00"); game.draw_character(950-26, 150, 10, 9, False, False, 0, False)

root.attributes("-topmost", True); root.lift(); root.focus_force()
for _ in range(6):
    root.update_idletasks(); root.update(); time.sleep(0.12)
x0=cv.winfo_rootx(); y0=cv.winfo_rooty()
img = ImageGrab.grab(bbox=(x0,y0,x0+cv.winfo_width(),y0+cv.winfo_height()))
out = sys.argv[1] if len(sys.argv)>1 else "verify_ingame.png"
img.save(out); print("saved", out, img.size)
root.destroy()
