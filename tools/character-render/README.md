# キャラ画像の生成

Blender（bpy、Python 3.13）で全キャラのアニメーションを描画し、`game.html` に埋め込みます。

```bash
cd tools/character-render
pip install -r requirements.txt
mkdir -p s
python chars.py 24 hiyoko hiyoko@kuro kitsune   # 数字は画質、続けてキャラ名（@kuro / @sakura はスキン違い）
python pack.py s ../../game.html
```

`pack.py` は `s/` にあるキャラだけで埋め込みデータ全体を作り直すため、埋め込む前に全キャラ分を描画してください。
キャラ名と大きさ・動きの設定は `chars.py` の `SPEC` にあります。
