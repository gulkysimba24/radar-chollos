import sys,json,os,subprocess,io,re,time
sys.path.insert(0,'/home/claude/radar-chollos/coches')
import fuentes as F
from PIL import Image,ImageDraw,ImageFont
R=json.load(open('/home/claude/radar-chollos/coches/resumen.json'))
ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',20)
def im(u):
    r=subprocess.run(['curl','-s','-L','-m','25',u],capture_output=True).stdout
    try:return Image.open(io.BytesIO(r)).convert('RGB')
    except Exception:return None
ops=[o for o in R['ops'] if not o['raro'] and o['conf']!='baja']
sel=[o for o in ops if o['pais']=='DE'][:24]+[o for o in ops if o['pais']=='PL'][:6]+[o for o in ops if o['pais']=='BE'][:3]
os.makedirs('/tmp/fot',exist_ok=True);L=[]
for n,o in enumerate(sel):
    if o['web']=='Autohero': fs=[('coche',u) for u in o['fs'][:6]]+[(t,u) for t,u in o.get('dl',[]) if u]
    elif o['web']=='Otomoto':
        c,t=F.get(o['u']);time.sleep(1.5);t=t.replace('\\u002F','/')
        us=list(dict.fromkeys(re.findall(r'https://ireland\.apollo\.olxcdn\.com/v1/files/[^/"\\;]+/image',t)));fs=[('',u+';s=864x576') for u in us[:24]] or [('',o['i'])]
        o['fs']=[u+';s=864x576' for u in us[:10]]
    else: fs=[('',u) for u in (o['fs'] or [o['i']])]
    W,H=420,290;fs=fs or [("",o["i"])];col=6;fs=fs[:36];rows=(len(fs)+col-1)//col
    S=Image.new('RGB',(W*col,rows*H),'white');d=ImageDraw.Draw(S);ok=0
    for k,(t,u) in enumerate(fs):
        p=im(u)
        if not p: continue
        ok+=1;p.thumbnail((W-6,H-30));x,y=(k%col)*W,(k//col)*H;S.paste(p,(x+3,y+28));d.text((x+5,y+2),f'{k+1} {t}'[:34],fill='black',font=ft)
    if not ok: print(n,"sin fotos",o["id"],o["web"]); continue
    S.save(f'/tmp/fot/{n:02d}.jpg',quality=82)
    L.append(dict(n=n,id=o['id'],t=o['t'],a=o['a'],km=o['km'],p=o['p'],neto=o['neto'],peor=o['peor'],fotos=ok,fs=o['fs'] if o['web']=='Otomoto' else None,u=o['u']))
    print(n,o['id'],o['pais'],o['web'],o['t'],o['a'],o['km'],o['p'],o['neto'],o['peor'],o.get('arr'),ok,S.size,flush=True)
json.dump(L,open('/tmp/fot/lista.json','w'))
