# -*- coding: utf-8 -*-
"""実機ロジックの煙テスト：stage9/10 を動かして例外が出ないか確認。"""
import ctypes, tkinter as tk
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass
import hiyoko_max as H

H.PiyokoGame.game_loop = lambda self: None
root = tk.Tk()
root.geometry("+0+0")
game = H.PiyokoGame(root)

ok = True

# 1) playing 中の stage9 / stage10 を実ロジックで回す
for target, label in ((42, "stage9 雷鳥"), (46, "stage10 不死鳥")):
    game.game_state = "playing"
    game.reset_game_variables()
    try:
        for i in range(180):  # 約3秒ぶん
            game.score = target            # ステージを固定
            game.phoenix_lives = max(game.phoenix_lives, 2)
            game.has_shield = True          # 衝突死を避けて描画/演出に集中
            game.update_playing_logic()
            game.draw_screen()
            root.update()
        print(f"[OK] {label} : 180フレーム完走")
    except Exception as e:
        ok = False
        import traceback
        print(f"[NG] {label} : {e}")
        traceback.print_exc()

# 2) 背景モード（メニュー等で鳥を出す場合）の安全確認
for st, label in ((9, "雷鳥"), (10, "不死鳥")):
    try:
        game.canvas.delete("all")
        game.draw_character(120, 150, st, game.frame_count, False, False, 0, False, is_background=True)
        root.update()
        print(f"[OK] is_background {label}: 例外なし")
    except Exception as e:
        ok = False
        import traceback
        print(f"[NG] is_background {label}: {e}")
        traceback.print_exc()

print("RESULT:", "ALL OK" if ok else "FAILED")
root.destroy()
