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

## 背景素材

```bash
mkdir -p bg
python scenery.py 28 mountains hills fringe turf dirt
python scenery.py 32 tree_a pine_a bush rock_a flower_white cloud_a   # 全素材名は game.html の SCENERY_DATA を参照
python pack.py bg ../../game.html SCENERY_DATA
```

素材は昼の光で描き、夕方や夜の色はゲーム側の `PALETTES` の `grade` で付けます。
