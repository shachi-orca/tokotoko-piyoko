"""描画済みコマ(s/)を1キャラ1枚にまとめ、game.html の SPRITE_DATA へ埋め込む。使い方: python pack.py <コマのフォルダ> <game.html>"""
import sys,json,glob,os,io,base64,re
from PIL import Image
src,html=sys.argv[1:3]; out={}
for j in sorted(glob.glob(os.path.join(src,'*.json'))):
    k=os.path.basename(j)[:-5]; m=json.load(open(j)); c=min(4,m['n']); im=Image.new('RGBA',(m['w']*c,m['h']*(-(-m['n']//c))))
    for i in range(m['n']): im.paste(Image.open(os.path.join(src,f'{k}_{i}.png')).convert('RGBA'),((i%c)*m['w'],i//c*m['h']))
    b=io.BytesIO(); im.save(b,'WEBP',quality=82,method=6)
    out[k]=dict(w=m['w'],h=m['h'],n=m['n'],r=4.4 if k.startswith('hiyoko') else 2.4,ax=m['ax'],ay=m['ay'],cy=m['cy'],src='data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode())
body='<script>\n// 自動生成（tools/character-render/pack.py）。手で編集しない\nconst SPRITE_DATA={\n'+''.join(f'{json.dumps(k)}:{json.dumps(v,separators=(",",":"))},\n' for k,v in out.items())+'};\n</script>'
s=open(html,encoding='utf-8',newline='').read(); a,z='<!-- SPRITES:BEGIN -->','<!-- SPRITES:END -->'
if a in s: i,e=s.index(a)+len(a),s.index(z); s=s[:i]+'\n'+body+'\n'+s[e:]
else: i=s.index('<script>'); s=s[:i]+a+'\n'+body+'\n'+z+'\n'+s[i:]
open(html,'w',encoding='utf-8',newline='').write(s); print(len(out),'sprites',len(body)//1024,'KB')
