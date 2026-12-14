from pathlib import Path
import sys,json
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'code'))
from folio import *
cv2.setNumThreads(1)
profiles=json.loads((base/'atelier'/'code'/'atmospheres.json').read_text())
page=Print(1248,2428,1)
t=page.txt
page.stamp(85,64)
t(153,59,'良辰','cn',49,INK,ls=7)
page.line([(296,42),(296,88)],HAIR,1)
t(330,64,'The Wedding','swing',44,TAUPE)
t(1198,61,'主舞台  ·  三种布光','cn',27,INK,'right',ls=4)
page.line([(48,122),(1200,122)],HAIR,1)
for j,(title,caption,label) in enumerate([('明窗迎宾','提亮席间和窗纱','−1'),('香槟仪式','沿花径点亮舞台','0'),('暖烛晚宴','收低顶光，留住烛色','+1')]):
    y=132+738*j
    t(50,y+31,'0'+str(j+1),'em',29,GOLD)
    t(110,y+27,title,'cn',31,INK,ls=3)
    t(295,y+31,caption,'light',24,TAUPE,ls=1)
    t(1100,y+30,'灯光总控','cn',21,TAUPE,'right',ls=2)
    t(1200,y+29,label,'book',28,INK,'right')
    path='atelier/test/light_1152_24/'+profiles['scenes'][j]['id']
    page.photo(screen(path,1309),48,y+67,1152,648)
page.line([(48,2344),(1200,2344)],HAIR,1)
t(48,2381,'固定机位  /  第 1309 帧  /  29.9 mm','cn',20,TAUPE,ls=1)
t(1200,2382,'BLENDER   /   CYCLES','en',17,GOLD,'right',ls=3)
page.save(base/'output'/'良辰_主舞台三种布光.jpg')
