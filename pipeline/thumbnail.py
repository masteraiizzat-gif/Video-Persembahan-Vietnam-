"""Premium thumbnail (9:16 and 16:9). usage: thumbnail.py WORK_DIR OUT_DIR"""
import sys,os,subprocess,numpy as np,cv2
W_,O=sys.argv[1:3]; H_=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H_); import flags as F
os.makedirs(O,exist_ok=True)
for m,(W,H) in dict(vertical=(1080,1920),horizontal=(1920,1080)).items():
    v=m=='vertical'; X,Y=np.meshgrid(np.linspace(-1,1,W,dtype=np.float32),np.linspace(-1,1,H,dtype=np.float32)); px,py=(0,-.3) if v else (.42,-.1)
    d=np.sqrt(((X-px)*(1 if v else 1.7))**2+((Y-py)*(1.5 if v else 1.1))**2)[...,None]
    bg=np.clip(1.15-d,0,1)**1.6*np.array([.05,.05,.55],np.float32)+np.array([.012,.008,.02],np.float32)
    c,a=F.cloth(F.tex(W_,'my'),W,H,W*.62 if v else W*.50,H*.30 if v else H*.56,H*.58 if v else H*1.35,1.1,1.25,0,light=.8); a=a[...,None]*(1-np.clip((Y+.0)/.35,0,1) if v else np.clip((X+.75)/.6,0,1))[...,None]
    bg=bg*(1-a*.8)+c*a*.8; bg+=np.clip(.62-d,0,1)**1.5*.55*np.array([.35,.7,1.],np.float32)
    fl=np.zeros((H,W,4),np.float32)
    for f,(x,y) in zip(('my','kr','vn'),[(330,1560),(576,1560),(790,1560)] if v else [(250,905),(515,905),(745,905)]):
        c,a=F.cloth(F.tex(W_,f),W,H,x,y,122 if v else 130,1.6,.8,1.,light=1.1); a=a[...,None]; fl=fl*(1-a)+np.dstack([c,a[...,0]])*np.where(a>0,1,0)*np.concatenate([a,a,a,np.ones_like(a)],-1)
    cv2.imwrite(f'{O}/_fl.png',(np.clip(np.dstack([fl[...,:3]/np.maximum(fl[...,3:],1e-3),fl[...,3]]),0,1)*255).astype(np.uint8)); bg*=(1-.5*np.clip((X**2+Y**2)/2,0,1))[...,None]; cv2.imwrite(f'{O}/_bg.png',(np.clip(bg,0,1)*255).astype(np.uint8))
    P=os.path.join(H_,'..','project',m,'assets'); G="linear-gradient(180deg,#FFF6D8 0%,#F6E3A1 20%,#D4AF37 46%,#9A741F 55%,#E3C261 70%,#FFF0BC 100%)"
    t=(lambda y,s,c,x:f'<div class="{c}" style="left:0;width:{W}px;text-align:center;top:{y}px;font-size:{s}px">{x}</div>') if v else (lambda y,s,c,x:f'<div class="{c}" style="left:105px;top:{y}px;font-size:{s}px">{x}</div>')
    tx=[t(1112,138,'g','PAK SU DEN'),t(1290,47,'w','FROM MALAYSIA TO THE WORLD'.replace('FROM MALAYSIA','<b>FROM MALAYSIA</b>')),t(1366,60,'g','2026 K-STAR MASTER SHOW'),t(1444,40,'w','VIETNAM')] if v else [t(300,138,'g','PAK SU DEN'),t(490,45,'w','FROM MALAYSIA TO THE WORLD'),t(585,64,'g','2026 K-STAR<br>MASTER SHOW'),t(752,46,'w','VIETNAM')]
    por='left:-90px;top:215px;width:1240px' if v else 'right:-120px;top:62px;width:1250px'
    scr='linear-gradient(180deg,rgba(5,3,6,0) 48%,rgba(5,3,6,.92) 62%,rgba(5,3,6,.5) 100%)' if v else 'linear-gradient(180deg,rgba(5,3,6,0) 74%,rgba(5,3,6,.97) 93%),linear-gradient(90deg,rgba(5,3,6,.85),rgba(5,3,6,.6) 36%,rgba(5,3,6,0) 60%)'
    html=f'''<style>@font-face{{font-family:C;src:url(file://{P}/fonts/cinzel-900.woff2)}}@font-face{{font-family:M;src:url(file://{P}/fonts/montserrat-600.woff2)}}*{{margin:0}}body{{width:{W}px;height:{H}px;overflow:hidden;position:relative;background:#000}}body>*{{position:absolute}}
.g{{font-family:C;line-height:1.12;letter-spacing:.02em;white-space:nowrap;background:{G};{'' if v else 'width:max-content;'}-webkit-background-clip:text;color:transparent;filter:drop-shadow(0 4px 3px #000) drop-shadow(0 0 30px rgba(0,0,0,.7))}}.w{{font-family:M;color:#fff;letter-spacing:.08em;white-space:nowrap;text-shadow:0 3px 8px #000}}.w b{{font-weight:600}}</style>
<img src="file://{os.path.abspath(O)}/_bg.png"><img src="file://{P}/images/portrait_reveal.png" style="{por};filter:drop-shadow(0 0 26px rgba(246,200,110,.5))"><div style="inset:0;background:{scr}"></div><img src="file://{os.path.abspath(O)}/_fl.png">{''.join(tx)}'''
    h=f'{O}/_t.html'; open(h,'w').write(html)
    js=f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:{W},height:{H}}}}});await p.goto('file://{os.path.abspath(h)}');await p.evaluate(()=>document.fonts.ready);await p.screenshot({{path:'{O}/PAK_SU_DEN_KSTAR_VIETNAM_2026_THUMBNAIL_{'9x16' if v else '16x9'}.png'}});await b.close()}})()"
    subprocess.run(['node','-e',js],check=True); os.remove(h); os.remove(f'{O}/_bg.png'); os.remove(f'{O}/_fl.png')
