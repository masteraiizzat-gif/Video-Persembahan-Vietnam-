"""Footage -> graded, stabilised, upscaled shots. usage: shots.py WORK_DIR v|h SHOT[,SHOT..]
Geometry of face, body, hands and clothing is never altered: only crop, stabilise, denoise, sharpen, grade and
(where a matte exists) dim or replace the LED wall behind the subject."""
import cv2,json,sys,os,glob,re,subprocess,numpy as np,onnxruntime as ort
W_,MODE,NAMES=sys.argv[1:4]; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
S=json.load(open(f'{HERE}/shots.json')); FPS=30; cv2.setNumThreads(2); rng=np.random.default_rng(5)
o=ort.SessionOptions(); o.intra_op_num_threads=2; SR=ort.InferenceSession(f'{W_}/models/sr.onnx',o); si=SR.get_inputs()[0].name
OUT=f'{W_}/shots'; os.makedirs(OUT,exist_ok=True)
def load(file,a,b):
    c=cv2.VideoCapture(f'{W_}/src/{file}.mp4'); fps=c.get(5); i0=max(0,int(a*fps)-3); c.set(1,i0); fr=[]
    for _ in range(int((b-a)*fps)+8):
        ok,f=c.read()
        if not ok: break
        fr.append(f)
    return fr,i0/fps,fps
def camera(fr):   # camera path from background features -> correction that keeps slow moves, removes shake
    T=[np.zeros(3)]; pg=cv2.cvtColor(fr[0],6)
    for f in fr[1:]:
        g=cv2.cvtColor(f,6); p=cv2.goodFeaturesToTrack(pg,300,.01,7); d=np.zeros(3)
        if p is not None and len(p)>12:
            q,st,_=cv2.calcOpticalFlowPyrLK(pg,g,p,None,winSize=(21,21)); k=st[:,0]==1
            if k.sum()>10:
                M,_i=cv2.estimateAffinePartial2D(p[k],q[k],method=cv2.RANSAC,ransacReprojThreshold=1.2)
                if M is not None: d=np.array([M[0,2]+M[0,0]*180+M[0,1]*180-180,M[1,2]+M[1,0]*180+M[1,1]*180-180,0.])
        T.append(T[-1]+np.clip(d,-6,6)); pg=g
    T=np.array(T); k=int(FPS*.8)|1; w=np.hanning(k+2)[1:-1]; w/=w.sum(); pad=np.pad(T,((k//2,k//2),(0,0)),'reflect',reflect_type='odd'); sm=np.stack([np.convolve(pad[:,i],w,'valid') for i in range(3)],1)
    return np.clip((sm-T)[:,:2],-9,9)
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
def interp(a,b,z,cache,key):
    if z<.04: return a
    if z>.96: return b
    if key not in cache:
        ga,gb=cv2.cvtColor(a,6),cv2.cvtColor(b,6); cache.clear(); cache[key]=(dis.calc(ga,gb,None),dis.calc(gb,ga,None))
    f,g=cache[key]; h,w=a.shape[:2]; X,Y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
    A=cv2.remap(a,X-f[...,0]*z,Y-f[...,1]*z,1,borderMode=1).astype(np.float32); B=cv2.remap(b,X-g[...,0]*(1-z),Y-g[...,1]*(1-z),1,borderMode=1).astype(np.float32)
    err=np.abs(A-B).max(-1); near=(a if z<.5 else b).astype(np.float32); m=cv2.GaussianBlur(np.clip((err-28)/30,0,1),(0,0),2)[...,None]  # unreliable flow -> real frame, never a smeared hand
    return ((A*(1-z)+B*z)*(1-m)+near*m).astype(np.uint8)
def mattes(name):
    L=[]
    for p in glob.glob(f'{W_}/mattes/{name}_*.png'): L.append((float(re.search(r'_([\d.]+)\.png',p)[1]),cv2.imread(p,0).astype(np.float32)/255))
    L.sort(key=lambda q:q[0]); return L
def matte_at(L,t,fr,t0,fps):   # carry the nearest key mattes to time t by optical flow
    if not L: return None
    j=int(np.searchsorted([q[0] for q in L],t)); c=[L[k] for k in (j-1,j) if 0<=k<len(L)]; out=0;ws=0; gi=lambda x:int(np.clip(round((x-t0)*fps),0,len(fr)-1)); cur=cv2.cvtColor(fr[gi(t)],6); h,w=cur.shape; X,Y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
    for tk,m in c:
        fl=dis.calc(cur,cv2.cvtColor(fr[gi(tk)],6),None); mm=cv2.remap(m,X+fl[...,0],Y+fl[...,1],1); w_=1/(abs(t-tk)+.01); out=out+mm*w_; ws+=w_
    return out/ws
A=lambda *a:np.array(a,np.float32)
LUM=A(.0722,.7152,.2126)
def grade(im,m,dim,hook):
    """im float BGR 0..1; m subject matte or None"""
    im=np.clip(im*A(1.03,.955,1.045),0,1).astype(np.float32); hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV); H=hsv[...,0]; k=np.clip(1-np.abs(H-62)/30,0,1)**.5*np.clip((hsv[...,1]-.18)/.2,0,1); hsv[...,0]=H*(1-k)+(41+(H-43)*.12)*k; im=cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR); Y=(im*LUM).sum(-1,keepdims=True)   # olive cast of the LED spill -> songket gold
    hsv=cv2.cvtColor(im.astype(np.float32),cv2.COLOR_BGR2HSV); H,Sa,V=hsv[...,0:1],hsv[...,1:2],hsv[...,2:3]
    cool=np.clip(1-np.abs(H-200)/125,0,1)**.5*np.clip(Sa*1.6,0,1); warm=np.clip(1-np.minimum(H,360-H)/62,0,1)
    im=im*(1-.62*cool)+Y*.62*cool*A(1.10,.94,.88)                      # LED cyan/green/magenta -> quiet navy
    if m is not None:
        q=m[...,None]; bg=im*dim; g=Y*dim; bg=(bg*.55+g*.45*A(1.12,.84,.94))*(.35+.9*Y); bg=bg/(1+.9*np.clip(bg-.25,0,1))
        im=bg*(1-q)+im*q
    else: im=im*(1-.22*np.clip((Y-.72)/.28,0,1))
    Y=(im*LUM).sum(-1,keepdims=True)
    im=im*(1+.10*warm*A(-.8,.05,.7)*np.clip(Y*3,0,1))                 # gentle warm highlights, skin hue kept
    x=np.clip(im,0,1); x=x+.42*(x*x*(3-2*x)-x); x=np.clip((x-.012)/.94,0,1.2)
    sh=np.clip(1-Y*3.2,0,1); x=x+sh*A(.016,.004,.004)
    return x
ER=cv2.getStructuringElement(2,(11,11))
def run(name):
    d=S[name]; asp=d.get('vaspect',9/16) if MODE=='v' else 16/9; W,H=((1080,1920) if 'vaspect' not in d else (1080,960)) if MODE=='v' else (1920,1080)
    if MODE=='h' and name=='a1led': return
    n=int(round(d['out']*FPS)); keys=d['src']; fr,t0,fps=load(d['file'],keys[0][1],keys[-1][1]); cor=camera(fr); L=[] if d.get('nomatte') else mattes(name); K=d['V' if MODE=='v' else 'H']; ref=d['file']=='ref'
    h0,w0=fr[0].shape[:2]; fn=f'{OUT}/{name}_{MODE}.mp4'
    p=None if STILL is not None else subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','15','-preset','fast','-g','15','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',fn+'.tmp.mp4'],stdin=subprocess.PIPE)
    if d.get('flag'):
        import flags as F; tx=F.tex(W_,'my')
    X_,Y_=np.meshgrid(np.linspace(-1,1,W,dtype=np.float32),np.linspace(-1,1,H,dtype=np.float32)); vig=(1-.38*np.clip((X_**2+Y_**2)/2,0,1)**1.2)[...,None]; cache={}; mc={}
    fx=[k[0] for k in keys]; fy=[k[1] for k in keys]; prev=None
    for i in (range(n) if STILL is None else [int(STILL*(n-1))]):
        u=i/max(1,n-1); t=float(np.interp(u,fx,fy)); x=(t-t0)*fps; j=int(np.clip(np.floor(x),0,len(fr)-2)); z=float(np.clip(x-j,0,1))
        if prev is not None and abs(prev[0]-t)<1e-4: im0,mt=prev[1:]
        else:
            im0=interp(fr[j],fr[j+1],z,cache,j); mt=matte_at(L,t,fr,t0,fps) if L else None
            if d.get('exclude') and mt is not None:
                for poly in d['exclude']: cv2.fillPoly(mt,[np.array(poly,np.int32)],0.)
            if d.get('exclude_v') and mt is not None:   # LED limbs the matte mistook for the subject; polygons in 9:16-crop units
                KV=d['V']; tv=[k[0] for k in KV]; vx,vy,vh=[float(np.interp(t,tv,[k[q] for k in KV])) for q in (1,2,3)]; vw=vh*9/16; ex=np.zeros_like(mt)
                for poly in [q['poly'] if isinstance(q,dict) else q for q in d['exclude_v'] if not isinstance(q,dict) or q.get('from',0)<=t<=q.get('to',1e9)]: cv2.fillPoly(ex,[np.array([[vx+(a-.5)*vw,vy+(b-.5)*vh] for a,b in poly],np.int32)],1.)
                mt=mt*(1-cv2.GaussianBlur(ex,(0,0),1.5))
            if d.get('include_v') and mt is not None:   # soft ellipse that lifts a hand the matte dropped
                KV=d['V']; tv=[k[0] for k in KV]; vx,vy,vh=[float(np.interp(t,tv,[k[q] for k in KV])) for q in (1,2,3)]; vw=vh*9/16; a_,b_,ra,rb=d['include_v']; yy,xx=np.mgrid[:h0,:w0].astype(np.float32)
                mt=np.maximum(mt,.5*np.exp(-(((xx-vx-(a_-.5)*vw)/(ra*vw))**2+((yy-vy-(b_-.5)*vh)/(rb*vh))**2)**2))
            prev=(t,im0,mt)
        c=cor[j]*(1-z)+cor[j+1]*z; kt=[k[0] for k in K]; cx,cy,ch=[float(np.interp(t,kt,[k[q] for k in K])) for q in (1,2,3)]
        cw=ch*asp
        if cw>w0: cw=w0; ch=cw/asp
        cx-=c[0]; cy-=c[1]; cx=np.clip(cx,cw/2,w0-cw/2); cy=np.clip(cy,ch/2,h0-ch/2)
        sw,sh=int(round(W/4)),int(round(H/4)); 
        if sh>ch: sw,sh=int(round(cw/4)*4),int(round(ch/4)*4)
        sx,sy=cw/sw,ch/sh; M=np.float32([[sx,0,cx-cw/2+(sx-1)/2],[0,sy,cy-ch/2+(sy-1)/2]])
        yc=cv2.cvtColor(im0,cv2.COLOR_BGR2YCrCb); yc[...,1:]=cv2.GaussianBlur(yc[...,1:],(0,0),1.1); src=cv2.cvtColor(yc,cv2.COLOR_YCrCb2BGR); src=cv2.fastNlMeansDenoisingColored(src,None,1.5,4,5,9)
        cr=cv2.warpAffine(src,M,(sw,sh),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT); lz=cv2.resize(cr,(W,H),interpolation=cv2.INTER_LANCZOS4).astype(np.float32)/255
        r=SR.run(None,{si:(cr[:,:,::-1].astype(np.float32)/255).transpose(2,0,1)[None]})[0][0].transpose(1,2,0)[:,:,::-1]; r=cv2.resize(r,(W,H),interpolation=cv2.INTER_AREA if r.shape[0]>H else cv2.INTER_CUBIC)
        ycc=cv2.cvtColor(cr,cv2.COLOR_BGR2YCrCb).astype(np.float32); skin=((ycc[...,1]>136)&(ycc[...,1]<172)&(ycc[...,2]>92)&(ycc[...,2]<126)).astype(np.float32); skin=cv2.resize(cv2.GaussianBlur(skin,(0,0),3),(W,H))[...,None]
        a=.40-.22*skin; im=lz*(1-a)+np.clip(r,0,1)*a; im=im+.45*(im-cv2.GaussianBlur(im,(0,0),2.6))   # skin keeps mostly the camera's own detail
        m=None
        if mt is not None:
            m=cv2.warpAffine(mt,M,(sw,sh),flags=1|cv2.WARP_INVERSE_MAP); m=cv2.resize(m,(W,H),interpolation=cv2.INTER_CUBIC); 
        if d.get('flag') and m is not None:
            fg=cv2.GaussianBlur(cv2.erode(np.clip((m-.45)/.42,0,1),ER[2:-2,2:-2]),(0,0),1.6); y=grade(im,None,1,0); fh=H*(.80 if MODE=='v' else 1.45)*(1+.05*u); q=8
            cl,al=F.cloth(tx,W,H,W*(1.05 if MODE=='v' else .62),H*(.40 if MODE=='v' else .52),fh,i/FPS*.75+(0 if name=='c11' else 3),1.0,1.,light=.62 if name=='c11' else .8); 
            wall=np.stack([.030+0*X_,.012+0*X_,.045+.05*np.exp(-(X_**2+(Y_+.2)**2)*2)],-1); wall=wall*(1-al[...,None])+cl*al[...,None]; wall=cv2.GaussianBlur(wall,(0,0),3.2)
            fl=d.get('floor'); keep=np.zeros((H,W,1),np.float32)
            if fl:   # the real stage floor / couch stays: only the LED wall above it is replaced
                yy=(fl*1.-(cy-ch/2))/ch*H; keep=np.clip((np.arange(H,dtype=np.float32)[:,None,None]-yy)/(H*.05)+.5,0,1)*np.ones((1,W,1),np.float32)
            dimbg=grade(im,m,.55,0); bg=wall*(1-keep)+dimbg*keep; glow=cv2.GaussianBlur(fg,(0,0),16)[...,None]; bg=bg*(1-.35*glow); fg=fg[...,None]; im=bg*(1-fg)+y*fg*(1.04)
        else:
            if m is not None: m=np.clip((m-.15)/.7,0,1); m=cv2.GaussianBlur(cv2.erode(m,ER),(0,0),3)
            src_=im; im=grade(im*np.float32(d.get('gain',1.)),m,d.get('dim',.56),0)
            if d.get('led') and m is not None: k=np.float32(np.interp(u,[.25,.85],d['led'])); im=im*(1-k)+grade(src_*np.float32(.86),None,1,0)*k   # LED picture first, then the real man takes over
        if d.get('desat'): im=im*(1-d['desat'])+(im*LUM).sum(-1,keepdims=True)*d['desat']*A(.90,.98,1.08); im=im*(.62+.55*im)
        im=im*vig
        im=im+cv2.resize(rng.standard_normal((H//2,W//2)).astype(np.float32),(W,H))[...,None]*.017
        if STILL is not None: cv2.imwrite(f'{W_}/an/st_{name}_{MODE}.jpg',cv2.resize((np.clip(im,0,1)*255).astype(np.uint8),None,fx=.5,fy=.5,interpolation=3)); return
        p.stdin.write((np.clip(im,0,1)*255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait(); os.replace(fn+'.tmp.mp4',fn); print(name,MODE,n,flush=True)
if __name__=='__main__':
    for nm in NAMES.split(','):
        nm,_,q=nm.partition('@'); STILL=float(q) if q else None; run(nm)
