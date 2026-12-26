"""Cloth flags from official-geometry SVGs + gold route map. usage: flags.py WORK_DIR v|h|endv|endh"""
import numpy as np,cv2,sys,os,json,subprocess
HERE=os.path.dirname(os.path.abspath(__file__))
def tex(W,c):
    p=f'{W}/tex_{c}.png'
    if not os.path.exists(p):
        w,h={'my':(2400,1200),'kr':(1800,1200),'vn':(1800,1200)}[c]
        js=f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:{w},height:{h}}}}});const s=require('fs').readFileSync('{HERE}/../assets/flags/{c}.svg','utf8').replace('<svg ','<svg style=\"position:fixed;left:0;top:0;width:{w}px;height:{h}px\" ');await p.setContent(s);await p.screenshot({{path:'{p}'}});await b.close()}})()"
        subprocess.run(['node','-e',js],check=True)
    return cv2.imread(p).astype(np.float32)/255
_r=np.random.default_rng(3); WEAVE=cv2.GaussianBlur(_r.standard_normal((1024,1024)).astype(np.float32),(0,0),.8)
def cloth(tx,W,H,cx,cy,fh,t,amp=1.,seed=0.,skew=0.,q=4,light=1.):
    """returns premultiplied BGR, alpha. fh = flag height in px; width from the texture's official ratio"""
    r=tx.shape[1]/tx.shape[0]; fw=fh*r; w,h=W//q+2,H//q+2
    X,Y=np.meshgrid(np.arange(w,dtype=np.float32)*q,np.arange(h,dtype=np.float32)*q)
    u=(X-cx)/fw+.5; v=(Y-cy)/fh+.5; u0,v0=u.copy(),v.copy()
    def wave(u,v):
        s=u*r; g=(.35+.65*np.clip(u,0,1.2))*amp; o=[]
        for a,k,kv,w_,p in [(.050,2.6,.75,3.3,0),(.030,5.3,-1.6,5.2,1.7),(.017,8.9,2.7,7.4,.6),(.009,14.3,-3.6,9.8,2.2),(.0045,24,5.5,12,.9)]:
            ph=k*s+kv*v-w_*t+p+seed; o.append((a*g,k,kv,ph))
        z=sum(a*np.sin(p) for a,k,kv,p in o); zx=sum(a*k*np.cos(p) for a,k,kv,p in o); zy=sum(a*kv*np.cos(p) for a,k,kv,p in o); return z,zx,zy,sum(a*k*np.cos(p) for a,k,kv,p in o[:2])
    for _ in range(4):
        z,zx,zy,zs=wave(u,v); u=u0-(.14*zs+.02*np.sin(2*t+seed))/r*.9+.05*z; v=v0-.55*z-skew*(u-.5)-.03*np.sin(1.7*t+3*u+seed)*amp
    z,zx,zy,_z=wave(u,v); n=np.stack([-zx*1.9,-zy*1.9-.6*zx,np.ones_like(z)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)
    L=np.array([-.52,-.42,.74]);L/=np.linalg.norm(L); d=np.clip((n*L).sum(-1),0,1); hv=L+np.array([0,0,1.]);hv/=np.linalg.norm(hv); sp=np.clip((n*hv).sum(-1),0,1)**26
    up=lambda a:cv2.resize(a.astype(np.float32),(w*q,h*q),interpolation=cv2.INTER_CUBIC)[:H,:W]
    U,V,D,S=up(u),up(v),np.clip(up(d),0,1),np.clip(up(sp),0,1); th,tw=tx.shape[:2]
    c=cv2.remap(tx,U*tw-.5,V*th-.5,cv2.INTER_AREA if fh<th/2 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    if fh<th*.7: c=cv2.GaussianBlur(c,(0,0),.5)
    wv=cv2.remap(WEAVE,np.mod(U*r*900,1000),np.mod(V*900,1000),cv2.INTER_LINEAR)
    sh=(.21+.99*D**1.75)*(1+.055*wv); c=c*sh[...,None]*light*np.array([.90,.98,1.06],np.float32)+S[...,None]*.20*light*np.array([.62,.86,1.],np.float32)
    e=1.6/fh; a=np.clip(np.minimum(np.minimum(U,1-U)*r,np.minimum(V,1-V))/e,0,1)*(np.maximum(abs(up(u0)-.5),abs(up(v0)-.5))<.66)
    return np.clip(c,0,1.4),a
def ease(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def landmask(w,h,lon,lat,path):
    d=json.load(open(path)); sc,tr=d['transform']['scale'],d['transform']['translate']; arcs=[]
    for a in d['arcs']: p=np.cumsum(np.array(a),0)*sc+tr; arcs.append(p)
    m=np.zeros((h,w),np.uint8); g=d['objects']['countries']['geometries']
    for c in g:
        for poly in ([c['arcs']] if c['type']=='Polygon' else c['arcs'] if c['type']=='MultiPolygon' else []):
            ring=np.vstack([arcs[i] if i>=0 else arcs[~i][::-1] for i in poly[0]]); x=(ring[:,0]-lon[0])/(lon[1]-lon[0])*w; y=(lat[1]-ring[:,1])/(lat[1]-lat[0])*h
            if ring[:,1].max()<-60 or (np.ptp(ring[:,0])>300 and np.ptp(ring[:,1])<8): continue
            cv2.fillPoly(m,[np.stack([x,y],1).astype(np.int32)],255)
    return m
def background(W,H,t):
    X,Y=np.meshgrid(np.linspace(-1,1,W//8),np.linspace(-1,1,H//8)); d=np.sqrt((X*.9)**2+(Y*.8+.1)**2)
    g=np.clip(1-d,0,1)**1.7; ray=.5+.5*np.sin(9*np.arctan2(X+.1,Y+1.6)+.5*t)*np.sin(23*np.arctan2(X+.1,Y+1.6)-.3*t); g=g*(.75+.5*ray)
    return cv2.resize((g[...,None]*np.array([.055,.075,.30])+np.array([.016,.010,.022])).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
def seq(W_,mode):
    W,H=(1080,1920) if mode=='v' else (1920,1080); T={c:tex(W_,c) for c in('my','kr','vn')}
    lon,lat=((77,165.5),(-73.9,74.6)) if mode=='v' else ((20.9,214.9),(-34.5,68.9)); mw=W; k=mw/(lon[1]-lon[0]); mh=H; mask=landmask(mw,mh,lon,lat,f'{W_}/an/countries-110m.json')
    s=13 if mode=='v' else 11; dots=np.zeros((mh,mw),np.float32)
    for j in range(s//2,mh,s):
        for i in range(s//2+(j//s%2)*s//2,mw,s):
            if mask[j,i]: cv2.circle(dots,(i,j),2,1.,-1,cv2.LINE_AA)
    oy=0
    def P(lo,la): return np.array([(lo-lon[0])*k,(lat[1]-la)/(lat[1]-lat[0])*mh+oy])
    MYp,KRp,VNp=P(101.7,3.1),P(127,37.5),P(106.7,10.8); full=np.zeros((H,W),np.float32); a0=max(0,oy); full[a0:min(H,oy+mh)]=dots[a0-oy:min(H,oy+mh)-oy]
    fps=30; n=150; fn=f'{W_}/flags_{mode}.mp4'
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',fn],stdin=subprocess.PIPE)
    big=H*1.10 if mode=='v' else H*1.12
    def fullflag(c,t,z):   # camera drifts over a flag larger than the frame
        r=T[c].shape[1]/T[c].shape[0]; fh=big*z if mode=='v' else max(big,W/r*1.1)*z; fw=fh*r
        if c=='my': cx=(W/2-(-.5+.172+.128*ease((t-.1)/1.05))*fw) if mode=='v' else W/2+ (fw-W)*.2
        else: cx=W/2
        return cloth(T[c],W,H,cx,H/2+(.03*fh if (c=='my' and mode=='v') else 0)+(H*.5-(-.5+.29)*fh-H*.5 if c=='my' and mode=='v' else 0)*.0,fh,t,1.12,{'my':0,'kr':2.,'vn':4.}[c],light=.95)[0]
    sch=[('my',0,1.3),('kr',1.3,2.2),('vn',2.2,3.1)]
    for f in range(n):
        t=f/fps; im=None
        if t<3.3:
            i=max(j for j,q in enumerate(sch) if t>=q[1]); c,a,b=sch[i]; im=fullflag(c,t*.9+a,1.10-.07*ease((t-a)/1.3))
            if t<.25: im=im*(1+1.2*(1-t/.25)**2)
            nx=sch[i+1] if i+1<3 else None
            if nx and t>nx[1]-.30:   # the next cloth sweeps over with a rippling leading edge
                z=ease((t-nx[1]+.30)/.36); j=fullflag(nx[0],t*.9+nx[1],1.12); yy=np.arange(H)[:,None]; edge=(1-z)*(W*1.25)-W*.12+W*.055*np.sin(yy/H*7+t*9)+W*.025*np.sin(yy/H*17-t*12)
                x=np.arange(W)[None]-edge; m=np.clip(x/3,0,1)[...,None]; sd=np.clip(1+x/(W*.16),0,1)*(x<0); fold=1+.55*np.exp(-((x-W*.02)/(W*.022))**2)-.45*np.exp(-((x-W*.07)/(W*.03))**2)
                im=im*(1-.65*sd[...,None])*(1-m)+j*fold[...,None]*m
        if t>=2.95:
            bg=background(W,H,t); u=t-3.1; bg=bg+full[...,None]*np.array([.18,.42,.62])*1.15*ease((u+.2)/.5)*(.75+.25*np.sin(t*2))
            gl=np.zeros((H//2,W//2),np.float32)
            for (a_,b_,d0) in [(MYp,VNp,.1),(VNp,KRp,.35),(MYp,KRp,.5)]:
                z=ease((u-d0)/.75); m=(a_+b_)/2+np.array([(b_-a_)[1],-(b_-a_)[0]])*.26; q=np.linspace(0,z,60)[:,None]; pts=((1-q)**2*a_+2*q*(1-q)*m+q*q*b_)/2
                if z>0: cv2.polylines(gl,[(pts*16).astype(np.int32)],False,.9,2,cv2.LINE_AA,4); cv2.circle(gl,tuple(pts[-1].astype(int)),4,1.6,-1,cv2.LINE_AA)
            for q_ in (MYp,VNp,KRp): cv2.circle(gl,tuple((q_/2).astype(int)),int(5+3*np.sin(t*6)),1.3,-1,cv2.LINE_AA)
            gl=cv2.resize(gl+1.6*cv2.GaussianBlur(gl,(0,0),7),(W,H)); bg=bg+gl[...,None]*np.array([.30,.72,1.])
            pos=[('my',345,1068,232),('kr',655,318,232),('vn',690,790,232)] if mode=='v' else [('my',520,700,250),('kr',1300,300,250),('vn',1130,600,250)]
            for i,(c,x,y,h) in enumerate(pos):
                z=ease((u+.12-i*.09)/.5); hh=h*(1+.9*(1-z)); fc,al=cloth(T[c],W,H,x,y+(1-z)*(i-1)*H*.35,hh,t,.95,i*2.,light=1.05)
                sh=cv2.GaussianBlur(cv2.resize(al,(W//4,H//4)),(0,0),9); sh=cv2.warpAffine(cv2.resize(sh,(W,H)),np.float32([[1,0,10],[0,1,26]]),(W,H)); al=(al*z)[...,None]
                bg=bg*(1-.7*sh[...,None]*z); bg=bg*(1-al)+fc*al
            if im is None: im=bg
            else: k_=ease((t-2.95)/.33); im=im*(1-k_)+bg*k_
        im=np.clip(im,0,None); im=np.where(im>.8,.8+.2*np.tanh((im-.8)/.2),im)
        X,Y=np.meshgrid(np.linspace(-1,1,W,dtype=np.float32),np.linspace(-1,1,H,dtype=np.float32)); im=im*(1-.55*np.clip((X**2+Y**2)/2,0,1)**1.3)[...,None]
        p.stdin.write((np.clip(im+_r.standard_normal((H,W,1)).astype(np.float32)*.007,0,1)*255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
def endbg(W_,mode):   # closing card: crimson/black/gold backdrop with the three flags flying together
    W,H=(1080,1920) if mode=='v' else (1920,1080); T={c:tex(W_,c) for c in('my','kr','vn')}; fps=30
    pos=[('my',338,1550,118),('kr',576,1550,118),('vn',785,1550,118)] if mode=='v' else [('my',402,872,140),('kr',690,872,140),('vn',928,872,140)]
    X,Y=np.meshgrid(np.linspace(-1,1,W,dtype=np.float32),np.linspace(-1,1,H,dtype=np.float32)); px,py=(.05,-.45) if mode=='v' else (.45,-.1); d=np.sqrt(((X-px)*(1 if mode=='v' else 1.5))**2+((Y-py)*1.1)**2); vig=1-.6*np.clip((X**2+Y**2)/2,0,1)
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',f'{W_}/end_{mode}.mp4'],stdin=subprocess.PIPE)
    ang=np.arctan2(X-px,Y+1.9)
    for f in range(120):
        t=f/fps; ray=np.clip(.5+.32*np.sin(13*ang+.35*t)+.32*np.sin(29*ang-.22*t),0,1.2); g=np.clip(1.15-d,0,1)**1.8
        im=g[...,None]*np.array([.05,.045,.46],np.float32)*(.65+.55*ray[...,None])+(np.clip(.55-d,0,1)**1.6*.55)[...,None]*np.array([.16,.42,.72],np.float32)*(.7+.3*ray[...,None])+np.array([.012,.008,.016],np.float32)
        for i,(c,x,y,h) in enumerate(pos):
            z=ease((t-.35-i*.12)/.55); fc,al=cloth(T[c],W,H,x,y+(1-z)*50,h,t+1,.8,i*2.+1,light=1.05); al=(al*z)[...,None]; im=im*(1-al)+fc*al
        im=im*vig[...,None]; p.stdin.write((np.clip(im+_r.standard_normal((H,W,1)).astype(np.float32)*.007,0,1)*255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
if __name__=='__main__':
    W_=sys.argv[1]; m=sys.argv[2]
    endbg(W_,m[-1]) if m.startswith('end') else seq(W_,m)
