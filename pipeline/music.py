"""Original score + sound design, 58 s. usage: music.py OUT_DIR   (needs fluidsynth, FluidR3_GM, MuseScore_General)
Section grid (s): 0 hook | 3 flags | 8 reveal (80 BPM) | 14 stage (103) | 21 technique (120) | 37 climax (125)
44.68-44.98 silence | 44.98 gong | 48 pride (80) | 54 grand gong"""
import numpy as np,mido,subprocess,sys,os,soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve,resample_poly
import pyloudnorm as pyln
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); SR=48000; T=58.0; N=int(T*SR); rng=np.random.default_rng(7)
FL='/usr/share/sounds/sf2/FluidR3_GM.sf2'; MS='/usr/share/sounds/sf3/MuseScore_General_Full.sf3'
def bp(x,lo,hi,o=2):
    if lo and hi: s=butter(o,[lo,hi],'band',fs=SR,output='sos')
    elif lo: s=butter(o,lo,'high',fs=SR,output='sos')
    else: s=butter(o,hi,'low',fs=SR,output='sos')
    return sosfilt(s,x)
class Bus:
    def __init__(s): s.b=np.zeros((N+SR*8,2))
    def add(s,x,t,g=1,pan=0):
        if x.ndim==1: a=(pan+1)*np.pi/4; x=np.stack([x*np.cos(a),x*np.sin(a)],1)*1.2
        i=int(round(t*SR)); 
        if i<0: x=x[-i:]; i=0
        n=min(len(x),len(s.b)-i)
        if n>0: s.b[i:i+n]+=g*x[:n]
def ir(sec,lo,hi,seed):
    r=np.random.default_rng(seed); n=int(sec*SR); t=np.arange(n)/SR
    x=r.standard_normal((n,2))*np.exp(-6.9*t/sec)[:,None]; x=np.stack([bp(x[:,0],lo,hi),bp(x[:,1],lo,hi)],1)
    p=int(.018*SR); x=np.vstack([np.zeros((p,2)),x]); return x/np.sqrt((x**2).sum(0)).mean()
HALL=ir(2.9,180,6500,1); ROOM=ir(1.1,150,9000,2)
def rev(x,i): return np.stack([fftconvolve(x[:,c],i[:,c])[:len(x)] for c in (0,1)],1)
# ---------- percussion / metal synthesis
def env(n,d): return np.exp(-np.arange(n)/SR/d)
def drum(f,dec,drop=.25,noise=.3,nf=(300,4000),nd=.02,mod=((1,1),(1.59,.5),(2.14,.35),(2.65,.2),(3.16,.12)),sec=None):
    n=int((sec or dec*7)*SR); t=np.arange(n)/SR; x=np.zeros(n)
    for r,a in mod:
        ph=2*np.pi*np.cumsum(f*r*(1+drop*np.exp(-t/.018)))/SR; x+=a*np.sin(ph+rng.uniform(0,.4))*np.exp(-t/(dec/r**.7))
    x+=noise*3*bp(rng.standard_normal(n),*nf)*np.exp(-t/nd); x[:48]*=np.linspace(0,1,48); return x/np.abs(x).max()
def kompang(kind,ens=7):   # 'b' bung (open) / 'p' pak (slap); an interlocked ensemble
    out=np.zeros((int(.9*SR),2))
    for k in range(ens):
        f=rng.normal(212 if kind=='b' else 395,9); 
        x=drum(f,.085,.12,.35,(900,5200),.014) if kind=='b' else drum(f,.032,.08,1.0,(1800,8500),.017,((1,.7),(1.8,.8),(2.9,.6)))
        i=int(abs(rng.normal(0,.006))*SR); a=(rng.uniform(-.85,.85)+1)*np.pi/4; n=min(len(x),len(out)-i)
        out[i:i+n]+=np.stack([x[:n]*np.cos(a),x[:n]*np.sin(a)],1)*rng.uniform(.7,1)
    return out/ens*1.9
def gendang(kind): return drum(98,.17,.35,.25,(200,2500)) if kind=='d' else drum(255,.05,.1,.7,(900,6500),.016)
def rebana(): return drum(74,.3,.2,.22,(150,1800),.03)
def janggu(k): return drum(118,.14,.15,.2,(200,1500)) if k=='k' else drum(520,.03,.05,.9,(2500,9500),.022)
def buk(): return drum(62,.32,.55,.3,(120,1400),.03)
def taiko(f=52): return drum(f,.55,.7,.35,(80,1500),.05,sec=2.6)
def gong(f=62,dec=5.5,sec=9,bright=1.):
    n=int(sec*SR); t=np.arange(n)/SR; x=np.zeros((n,2))
    for r,a,d in [(1,1,1),(1.007,.7,1),(1.52,.45,.75),(2.01,.6,.7),(2.63,.35,.5),(3.02,.3,.45),(3.9,.22,.35),(5.1,.16,.25),(6.7,.1,.18),(8.9,.07,.12)]:
        b=1+.004*np.exp(-t/.5); on=1-np.exp(-t*(60 if r<2 else 9)); w=1+.13*np.sin(2*np.pi*rng.uniform(1.6,2.8)*t)
        for c in (0,1): x[:,c]+=a*(bright if r>2 else 1)*on*w*np.sin(2*np.pi*f*r*np.cumsum(b)/SR+rng.uniform(0,6))*np.exp(-t/(dec*d))
    x+=.4*bp(rng.standard_normal(n),150,1200)[:,None]*np.exp(-t/.05)[:,None]; return x/np.abs(x).max()
def caklempong(m,v=1):
    f=440*2**((m-69)/12); n=int(1.6*SR); t=np.arange(n)/SR
    x=sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t/d) for r,a,d in [(1,1,.42),(2.02,.5,.25),(2.74,.33,.17),(4.1,.22,.1),(5.43,.15,.07),(1.004,.5,.4)])
    x+=.25*bp(rng.standard_normal(n),2500,9000)*np.exp(-t/.006); return x*v/2.2
def pluck(m,dur=1.4,bright=.5,body=(110,3800),course=.0035):  # Karplus-Strong double course -> gambus
    o=0
    for dt in (-course,course):
        f=440*2**((m-69)/12)*(1+dt); p=SR/f; L=int(p); b=bp(rng.uniform(-1,1,L+400),0,1500+7000*bright)[400:]; n=int(dur*SR); y=np.zeros(n+L+1); y[:L]=b-b.mean()
        for i in range(L,n,L):
            e=min(i+L,n); seg=y[i-L:e-L]; prev=np.concatenate([[y[i-L-1] if i-L>0 else 0],seg[:-1]]); y[i:e]=.9965*(.5+.0)*(seg+prev)
        o=o+y[:n]
    o=bp(o,*body); o*=np.minimum(1,(len(o)-np.arange(len(o)))/2400); return o/np.abs(o).max()
def danbau(notes):  # [(t,midi,dur)] monochord: near-sine with glides & wide vibrato
    a=notes[0][0]; b=notes[-1][0]+notes[-1][2]+1.2; n=int((b-a)*SR); t=np.arange(n)/SR; p=np.zeros(n); e=np.zeros(n)
    for i,(s,m,d) in enumerate(notes):
        i0=int((s-a)*SR); i1=int((notes[i+1][0]-a)*SR) if i+1<len(notes) else n; q=np.arange(i1-i0)/SR; pr=notes[i-1][1] if i else m-2
        p[i0:i1]=m+(pr-m)*np.exp(-q/.055)+.35*np.sin(2*np.pi*5.4*q)*np.clip((q-.18)*3,0,1); e[i0:i1]=np.minimum(q/.012,1)*np.exp(-q/1.5)
    ph=2*np.pi*np.cumsum(440*2**((p-69)/12))/SR; return (np.sin(ph)+.28*np.sin(2*ph)+.1*np.sin(3*ph))*e
# ---------- sampled orchestra
def midi(name,prog,ev,font=MS,g=1.0,bend=None,cc=None):
    mf=mido.MidiFile(ticks_per_beat=1000); tr=mido.MidiTrack(); mf.tracks.append(tr); L=[(0,0,mido.MetaMessage('set_tempo',tempo=1000000)),(0,1,mido.Message('program_change',program=prog)),(0,1,mido.Message('control_change',control=91,value=0)),(0,1,mido.Message('control_change',control=93,value=0))]
    for t,m,d,v in ev:
        t=max(0,t); L+=[(t,3,mido.Message('note_on',note=int(m),velocity=int(np.clip(v,1,127)))),(t+d,2,mido.Message('note_off',note=int(m),velocity=0))]
    for t,v in bend or []: L.append((t,2,mido.Message('pitchwheel',pitch=int(np.clip(v,-8191,8191)))))
    for t,v in cc or []: L.append((t,1,mido.Message('control_change',control=11,value=int(np.clip(v,0,127)))))
    L.append((T+3,9,mido.MetaMessage('end_of_track'))); L.sort(key=lambda q:(q[0],q[1])); last=0
    for t,_,m in L: k=int(round(t*1000)); tr.append(m.copy(time=k-last)); last=k
    mf.save(f'{OUT}/{name}.mid'); subprocess.run(['fluidsynth','-ni','-R','0','-C','0','-g',str(.5*g),'-r',str(SR),'-F',f'{OUT}/_{name}.wav',font,f'{OUT}/{name}.mid'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    x,_=sf.read(f'{OUT}/_{name}.wav'); os.remove(f'{OUT}/_{name}.wav'); b=Bus(); b.add(x,0); return b.b
def orn(ev,bend,t,m,d,v,grace=None,vib=1):   # reed/flute ornament: grace + scoop + delayed vibrato
    if grace: ev.append((t-.07,grace,.075,v*.8))
    ev.append((t,m,d,v))
    for q in np.arange(0,.12,.01): bend.append((t+q,-2600*np.exp(-q/.03)))
    for q in np.arange(.22,max(.23,d-.03),.012): bend.append((t+q,vib*1050*min(1,(q-.22)*3)*np.sin(2*np.pi*5.6*q)))
    bend.append((t+d+.001,0))
P=Bus(); M=Bus(); G=Bus(); X=Bus()   # percussion, melody, gongs/impacts, sfx
D4,A4=62,69
C0,C1=8.0,.75; D0,D1=14.0,7/12; E0,E1=21.0,.5; F0,F1=37.0,.48; H0,H1=48.0,.75
STOP,HIT=44.68,44.98
# ---- melody (serunai = GM shanai)
s,b=[],[]
for t,m,d,g in [(3.35,69,.95,70),(4.35,70,.28,None),(4.62,69,.33,None),(4.95,67,.3,None),(5.25,66,.55,67),(5.85,67,.3,None),(6.15,69,1.55,70)]: orn(s,b,t,m,d,92,g)
def line(L,t0,bt,v,tr=0,dst=(s,b)):
    q=0
    for m,l,*g in L:
        if m: orn(dst[0],dst[1],t0+q*bt,m+tr,l*bt*.94,v,(g[0]+tr) if g else None,1 if l>=1 else .4)
        q+=l
line([(74,1.5,75),(75,.25),(74,.25),(72,.5),(70,.5),(69,1,70),(70,.5),(67,.5),(66,.5),(67,.5),(69,2,70)],C0,C1,98)
TH=[(74,1,76),(77,.5),(76,.5),(74,1),(69,1,70),(70,1),(74,.5),(72,.5),(70,1,72),(65,1),(67,.5),(69,.5),(70,.5),(72,.5),(74,1),(76,1,77),(77,.5),(76,.5),(74,.5),(73,.5),(74,2,76)]
line([(0,4),(62,.5),(64,.5),(65,1,67),(69,2,70),(70,.5),(69,.5),(67,.5),(65,.5),(64,1),(69,1,70)],D0,D1,92)
line(TH,E0,E1,104)
line([(0,12),(74,.5),(73,.5),(74,.5),(76,.5),(77,.5),(79,.5),(81,1,82)],E0+16*E1,E1,104)
CL=[(81,1.5,82),(79,.5),(77,1),(74,1),(74,.5),(77,.5),(82,1.5,84),(81,.5),(79,1),(81,1.5,82),(84,.5),(81,1),(77,1),(79,.5),(81,.5),(82,1),(85,1.95,86)]
line(CL,F0,F1,112)
orn(s,b,HIT,86,2.7,112,None)
line([(0,.5),(69,.5),(78,1.5,79),(76,.5),(74,1),(73,.5),(74,.5),(76,1,78),(81,2,83)],H0,H1,84)
ser=midi('serunai',111,s,FL,1.0,b)
# sao truc answers bars 5-7 of the technique section
f,fb=[],[]
line([(79,1,81),(77,.5),(74,.5),(79,1),(82,1,84),(81,1.5,82),(77,.5),(74,1),(77,1),(76,.5),(77,.5),(76,.5),(73,.5),(69,2,70)],E0+16*E1,E1,96,0,(f,fb)); line([(0,4),(86,.5),(85,.5),(83,1),(81,2,83)],H0,H1,70,0,(f,fb))
sao=midi('sao_truc',73,f,MS,1.0,fb)+.5*midi('sao_truc_breath',77,f,FL,.8,fb)
# ---- harmony
def ch(root,q): return [root+i for i in {'m':(0,3,7),'M':(0,4,7),'5':(0,7,12)}[q]]
prog=[]
for i,(r,q) in enumerate([(50,'m'),(55,'m'),(57,'M'),(50,'5')]): prog.append((C0+i*1.5,1.5,r,q,58))
for i,(r,q) in enumerate([(50,'m'),(46,'M'),(57,'M')]): prog.append((D0+i*4*D1,4*D1,r,q,70+i*6))
for i,(r,q) in enumerate([(50,'m'),(46,'M'),(48,'M'),(50,'m'),(55,'m'),(50,'m'),(57,'M'),(50,'m')]): prog.append((E0+i*2,2,r,q,76+i*2))
for i,(r,q) in enumerate([(50,'m'),(46,'M'),(53,'M'),(57,'M')]): prog.append((F0+i*4*F1,4*F1-(.05 if i<3 else .02),r,q,108))
prog.append((HIT,3.0,50,'M',118))
for i,(r,q) in enumerate([(50,'M'),(49,'x'),(47,'m'),(55,'M')]): prog.append((H0+i*1.5,1.5,r,q if q!='x' else 'x',74+i*4))
prog.append((54.0,3.4,50,'M',92))
st,lo,br,hn,sp,tm=[],[],[],[],[],[]
for t,d,r,q,v in prog:
    n=[r+12,r+15,r+20] if q=='x' else [x+12 for x in ch(r,q)]
    st+=[(t,x,d*.99,v) for x in n]+[(t,n[0]+12,d*.99,v*.85)]; lo+=[(t,r-12,d*.98,v+6),(t,r-24 if r-24>=28 else r-12,d*.98,v)]
    if (F0<=t<48) or t==54.0: br+=[(t,x,d*.95,v-6 if t<48 else 62) for x in n]; hn+=[(t,x-12,d*.95,v if t<48 else 66) for x in n]
    elif t>=D0 and t<F0: hn+=[(t,n[0],d*.95,46+v*.25),(t,n[2]-12,d*.95,46+v*.25)]
    if E0<=t<STOP-.1:   # spiccato motor
        bt=E1 if t<F0 else F1; pat=[0,0,2,0,1,0,2,0]
        for k in range(int(round(d/(bt/2)))): sp.append((t+k*bt/2,n[pat[k%8]],.13,(86 if k%4==0 else 66)+(14 if t>=F0 else 0)))
st.append((3.0,50,4.9,46)); st.append((3.0,57,4.9,46)); lo.append((3.0,38,4.9,58)); lo.append((0,26+12,2.9,104)); br+=[(t,m,.5,112) for t in (0,1.,2.) for m in (50,57,62)]; hn+=[(2.0,m,.95,112) for m in (50,57,62,65)]
exp=[(0,80),(C0,70)]+[(t,int(np.interp(t,[14,21,30,37,44.6,44.98,47,48,50,54,55,58],[70,84,96,108,127,127,112,84,96,120,100,30]))) for t in np.arange(14,58,.1)]
strs=midi('strings',48,st,MS,1.1,cc=exp)+.7*midi('strings_slow',49,st,FL,.9,cc=exp); bas=midi('low_strings',43,lo,MS,1.2,cc=exp)
bra=midi('brass',61,br,MS,1.0); hor=midi('horns',60,hn,MS,1.0,cc=exp); spi=midi('spiccato',45,sp,MS,.8)+.8*midi('staccato',48,[(t,m,.11,v) for t,m,_,v in sp],FL,.8)
ld=[(F0+q*F1,m) for q,m in zip(np.cumsum([0]+[x[1] for x in CL])[:-1],[x[0] for x in CL])]; vl=[(t,m-12,x[1]*F1*.95,108) for (t,m),x in zip(ld,CL)]+[(HIT,74,2.9,116),(HIT,78,2.9,110),(HIT,86,2.9,108)]
q=0
for m,l,*g in [(66,1,),(69,.5),(74,.5),(73,1.),(69,1),(74,1),(78,.5),(76,.5),(74,1),(79,1)]: vl.append((H0+q*H1,m+0,l*H1*.98,90)); q+=l
vio=midi('violins',48,vl,FL,1.0)+midi('trumpet',56,[(t,m,d,v-14) for t,m,d,v in vl if F0<=t<48],MS,.55)
# ---- plucked: gambus ostinato (zapin feel), gayageum + dan tranh
gam=Bus(); gs={50:[50,57,62,65],55:[55,58,62,67],46:[46,53,58,62],48:[48,55,60,64],57:[57,61,64,69],53:[53,57,60,65]}
cache={}
def gp(m):
    if m not in cache: cache[m]=pluck(m,1.1,.45)
    return cache[m]
for t,d,r,qq,v in prog:
    if not(C0<=t<STOP-.1) : continue
    bt=C1 if t<14 else D1 if t<21 else E1 if t<37 else F1; k=0; q=0
    while q<d/bt-.01:
        L=[.5,.25,.25,.5,.25,.25,.5,.5,.25,.25,.5,.25] if t>=14 else [1,.5,.5]
        l=L[k%len(L)]; m=gs[r][[0,2,1,3,2,1,0,3,2,3,1,2][k%12]]
        if qq=='m' and False: pass
        gam.add(gp(m),t+q*bt+rng.normal(0,.004),.8 if k%3==0 else .55,-.35); q+=l; k+=1
ga,gb=[],[]
for t0,ns in [(5.9,[62,64,69,71,74]),(12.4,[57,61,64,69,73,76]),(E0+15.2*E1,[69,72,74,77,81]),(27.05,[62,65,69,74,77]),(33.6,[69,73,76,81,85]),(H0+.1,[62,66,69,74,78,81]),(H0+3.1,[59,62,66,71,74,78]),(54.7,[62,66,69,74,78,81,86])]:
    for i,m in enumerate(ns): ga.append((t0+i*.085,m,1.3,70+i*5))
for i in range(8): t=D0+4*D1+i*D1; ga.append((t+D1/2,[69,74,77,74,69,73,76,81][i],.5,74))
koto=midi('gayageum_dantranh',107,ga,FL,1.0)
for x in ([(5.6,62,.5),(6.1,69,.9),(7.0,67,.8)],[(28.0,74,.5),(28.5,77,.5),(29.0,76,1.0)],[(50.6,74,.6),(51.2,78,.6),(51.8,81,1.6)],[(55.2,81,.9),(56.1,78,1.2)]): M.add(danbau(x),x[0][0],.16,.35)
# ---- caklempong
for i in range(8):
    for j,m in enumerate([[74,77,81,77],[70,74,77,74],[72,76,79,76],[74,77,81,77],[74,79,82,79],[74,77,81,77],[73,76,81,76],[74,77,81,86]][i]):
        M.add(caklempong(m),E0+i*2+j*.5+.25,.15,.5); M.add(caklempong(m-12),E0+i*2+j*.5,.10,-.5)
for i,B in enumerate([[74,77,81,86],[74,77,82,86],[77,81,84,89],[76,81,85,88]]):
    for j in range(8): M.add(caklempong(B[[0,2,1,3,2,3,1,2][j]]),F0+(i*4+j*.5)*F1,.13,.45*(-1)**j)
# ---- drums
def pat(t0,bt,bars,g,kit):
    for bar in range(bars):
        for q in kit:
            for p,v in kit[q]:
                t=t0+(bar*4+p)*bt+rng.normal(0,.003); x={'kb':lambda:kompang('b'),'kp':lambda:kompang('p'),'gd':lambda:gendang('d'),'gt':lambda:gendang('t'),'rb':rebana,'jk':lambda:janggu('k'),'jd':lambda:janggu('d'),'bk':buk,'tk':taiko}[q]()
                P.add(x,t,v*g*{'kb':.62,'kp':.5,'gd':.6,'gt':.4,'rb':.55,'jk':.36,'jd':.26,'bk':.6,'tk':.85}[q],{'gd':-.25,'gt':-.4,'jk':.4,'jd':.55,'rb':.1}.get(q,0))
Kb=[(0,1),(1.5,.7),(2,.95),(3.25,.6)]; Kp=[(.5,.6),(.75,.45),(1,.85),(2.5,.65),(2.75,.5),(3,.9),(3.5,.6),(3.75,.55)]
for i in range(4): P.add(rebana(),C0+i*1.5,.5); P.add(gendang('t'),C0+i*1.5+.75,.2,-.4); P.add(gendang('d'),C0+i*1.5+1.125,.28,-.25)
for i,g in enumerate((.55,.75,.95)): pat(D0+i*4*D1,D1,1,g,{'kb':Kb,'kp':Kp[:4+2*i],'rb':[(0,.8),(2,.6)],**({'gd':[(0,.8),(1.5,.6),(2.5,.7)]} if i else {})})
E_={'kb':Kb,'kp':Kp,'gd':[(0,1),(.75,.5),(1.5,.8),(2,.7),(3,.9),(3.5,.5)],'gt':[(.5,.6),(1,.8),(1.25,.4),(2.5,.8),(2.75,.5),(3.25,.6),(3.75,.7)],'rb':[(0,.8),(2.5,.6)]}
pat(E0,E1,4,.82,E_); pat(E0+16*E1,E1,4,.95,{**E_,'jk':[(0,.8),(1.5,.7),(3,.7)],'jd':[(1,.8),(2,.6),(2.5,.6),(3.5,.8)],'bk':[(0,.7)]})
pat(F0,F1,4,1.12,{**E_,'kp':Kp+[(1.25,.5),(2.25,.5)],'jk':[(0,.9),(1.5,.8),(3,.8)],'jd':[(1,.9),(2,.7),(2.5,.7),(3.5,.9)],'bk':[(0,1),(1.5,.7),(2,.9),(3,.7),(3.5,.7)],'tk':[(0,.9),(2,.75)]})
def roll(t0,t1,g):
    t=t0
    while t<t1-.01: z=(t-t0)/(t1-t0); P.add(gendang('d') if rng.random()<.5 else buk(),t,g*(.15+.85*z**1.6)*.5,rng.uniform(-.4,.4)); P.add(kompang('p',4),t,g*(.1+.9*z**2)*.3); t+=.125-.055*z
roll(13.0,14,.8); roll(20.0,21,.9); roll(35.5,37,1.0); roll(F0+14*F1,STOP,1.1)
for i in range(4): P.add(taiko(),H0+i*1.5,.42); P.add(rebana(),H0+i*1.5+.75,.25)
# ---- impacts & gongs
def boom(f=38,d=.9,g=1): n=int(2.6*SR); t=np.arange(n)/SR; x=np.sin(2*np.pi*np.cumsum(f*(1+2.6*np.exp(-t/.035)))/SR)*np.exp(-t/d); x=np.tanh(1.8*x); x+=.35*bp(rng.standard_normal(n),60,900)*np.exp(-t/.09); x[:40]*=np.linspace(0,1,40); return x*g
for t,g,f,go in [(0,1,38,1),(1.0,.62,44,0),(2.0,.8,40,.35),(8,.55,40,.5),(14,.6,42,.45),(21,.7,42,.5),(37,.95,38,.75),(HIT,1.15,34,1.15),(48,.4,40,.35),(54,1.0,34,1.25)]:
    G.add(boom(f),t,.75*g); P.add(taiko(48),t,.55*g)
    if go: G.add(gong(rng.choice([58.3,61.7]) if t not in (0,HIT,54) else 55,5.5 if t<54 else 4.2),t,.62*go)
# ---- sfx
def noise(sec): return rng.standard_normal(int(sec*SR))
def sweep(sec,f0,f1,shape):  # moving band noise
    x=noise(sec); n=len(x); out=np.zeros(n); B=24; w=n//B
    for i in range(B+1):
        c=f0*(f1/f0)**(i/B); y=bp(x,c*.6,min(c*1.6,20000)); q=np.arange(n)/w; out+=y*np.clip(1-abs(q-i),0,1)
    return out*shape(np.linspace(0,1,n))
def whoosh(t,g=1,sec=.5,pk=.72): X.add(np.stack([sweep(sec,300,4200,lambda z:np.where(z<pk,(z/pk)**2.2,((1-z)/(1-pk))**1.5))*np.linspace(1,.35,int(sec*SR)),sweep(sec,300,4200,lambda z:np.where(z<pk,(z/pk)**2.2,((1-z)/(1-pk))**1.5))*np.linspace(.35,1,int(sec*SR))],1),t-sec*pk,.33*g)
def revcym(t,sec=1.4,g=1): X.add(np.stack([sweep(sec,2500,9000,lambda z:z**3.2) for _ in (0,1)],1),t-sec,.3*g)
def riser(t0,t1,g=1):
    n=int((t1-t0)*SR); z=np.arange(n)/n; f=110*2**(2.2*z**1.4); x=sum(np.sin(2*np.pi*np.cumsum(f*r)/SR) for r in (1,1.006,1.5,2.01))*z**2.4*.12; X.add(x,t0,.5*g); X.add(sweep(t1-t0,500,7000,lambda z:z**2.6),t0,.2*g)
def shimmer(t,g=1):
    for i in range(26): m=rng.choice([86,88,90,93,95,98,100,102]); n=int(.9*SR); q=np.arange(n)/SR; X.add(np.sin(2*np.pi*440*2**((m-69)/12)*q)*np.exp(-q/.2)*.5,t+rng.beta(1.3,2.5)*1.0,.035*g,rng.uniform(-.8,.8))
def flap(t0,t1,g=1):  # cloth: noise bursts with irregular gusts
    n=int((t1-t0)*SR); x=np.zeros((n,2)); t=0
    while t<t1-t0-.2:
        L=int(rng.uniform(.10,.2)*SR); e=np.sin(np.linspace(0,np.pi,L))**1.5; i=int(t*SR); y=bp(rng.standard_normal(L),130,1500)*e*rng.uniform(.4,1); p=rng.uniform(.25,.75); x[i:i+L,0]+=y*(1-p); x[i:i+L,1]+=y*p; t+=rng.uniform(.13,.3)
    w=bp(rng.standard_normal(n),180,700)*.18; x+=w[:,None]; z=np.linspace(0,1,n); X.add(x*np.minimum(1,np.minimum(z*8,(1-z)*5))[:,None],t0,.55*g)
def shutter(t,g=1): 
    for d,a in ((0,1),(.055,.7)): n=int(.03*SR); X.add(bp(rng.standard_normal(n),2200,9000)*np.exp(-np.arange(n)/SR/.005),t+d,.2*g,.2)
def rumble(t0,t1,g=1): n=int((t1-t0)*SR); z=np.linspace(0,1,n); X.add(bp(rng.standard_normal(n),28,90)*np.sin(np.pi*z)**.7,t0,.8*g)
flap(3.0,8.0,1); flap(48.0,54.0,.55); flap(45.2,48,.35); rumble(2.2,5,.7); rumble(12.5,15,.6); rumble(43.5,45,.8)
for t,g in [(1,.9),(2,.9),(3,1),(4.3,.6),(5.2,.6),(6.1,.7),(16.333,.8),(18.083,.7),(24,.75),(27,.75),(29.5,.8),(31,.7),(33.5,.8),(51,.45)]: whoosh(t,g)
for t in (37.96,38.92,39.88,40.84,41.8,42.76,43.72): whoosh(t,.5,.3)
for t,s_ in [(3,.8),(8,1.6),(14,1.2),(21,1.6),(37,2.0),(STOP,1.6),(54,1.8)]: revcym(t,s_)
riser(6.2,8,.6); riser(19,21,.8); riser(34.6,37,1.0); riser(42.3,STOP,1.2); riser(52.6,54,.5)
for t,g in [(.25,1),(8.6,1),(10.1,.8),(16.6,.6),(21.6,.8),(27.1,.8),(34.1,.8),(45.3,1.2),(51.2,.8),(54.4,1.1)]: shimmer(t,g)
for t in (.62,1.6,37.8,40.7): shutter(t,.7)
# ---- mix
mel=1.0*ser+.55*sao+.85*koto; hr=1.05*strs+.75*vio+.8*spi; low=.95*bas; brs=.62*bra+.6*hor
stems={'percussion':1.0*P.b+.10*rev(P.b,ROOM)+.07*rev(P.b,HALL),'gongs_impacts':G.b+.16*rev(G.b,HALL),
 'melody':.52*mel+.20*rev(mel,HALL)+.9*M.b+.35*rev(M.b,HALL),'gambus':.30*gam.b+.10*rev(gam.b,ROOM),'orchestra':.62*(hr+brs)+.22*rev(hr+brs,HALL)+.62*low,'sfx':.9*X.b+.15*rev(X.b,HALL)}
for k in stems:
    x=stems[k][:N+SR]
    x=np.stack([bp(x[:,c],28,None) for c in (0,1)],1)
    t=np.arange(len(x))/SR   # the 0.3 s breath before the climax, and the end fade
    gate=np.interp(t,[0,STOP-.012,STOP+.02,HIT-.004,HIT,56.6,57.95,60],[1,1,.0,.0,1,1,0,0]); stems[k]=x*gate[:,None]
lv=[(k,20*np.log10(np.sqrt((v[21*SR:44*SR]**2).mean())+1e-9)) for k,v in stems.items()]; print('stem rms 21-44s',[(k,round(v,1)) for k,v in lv])
tgt={'percussion':-19.5,'gongs_impacts':None,'melody':-20.5,'gambus':-28,'orchestra':-21,'sfx':-30}
ref=10**((tgt['percussion']-dict(lv)['percussion'])/20)
gains={k:(10**((tgt[k]-dict(lv)[k])/20) if tgt[k] else ref*.9) for k in stems}
AUTO={'orchestra':[(3,10),(8,12),(14,10),(21,6),(30,3),(37,0),(48,2),(54,2)],'melody':[(3,1),(8,6),(14,8),(21,1),(37,1),(44.9,3),(48,2),(54,0)],'percussion':[(0,0),(8,3),(14,4),(21,3),(37,0)],'gongs_impacts':[(0,0),(4,0),(8,-4),(36,-4),(37,0)],'gambus':[(8,8),(14,7),(21,3),(37,0)]}
for k,a in AUTO.items(): tt=np.arange(len(stems[k]))/SR; stems[k]=stems[k]*(10**(np.interp(tt,*zip(*a))/20))[:,None]
mix=sum(stems[k]*gains[k] for k in stems)[:N]
def limiter(x,ceil):   # 4x oversampled look-ahead peak limiter
    from scipy.ndimage import minimum_filter1d,uniform_filter1d
    pk=np.abs(resample_poly(x,4,1,axis=0)).max(1)[:len(x)*4].reshape(-1,4).max(1); g=np.minimum(1,ceil/np.maximum(pk,1e-9)); w=int(.004*SR)
    g=minimum_filter1d(g,2*w+1); r=np.empty_like(g); a=np.exp(-1/(.09*SR)); c=1.
    for i,v in enumerate(g): c=v if v<c else a*c+(1-a)*v; r[i]=c
    return x*uniform_filter1d(r,w)[:,None]
m=pyln.Meter(SR); y=mix
def glue(x):  # gentle bus compression
    e=np.sqrt(uniform((x**2).mean(1),int(.03*SR))+1e-12); th=10**(-17/20)*np.sqrt((x**2).mean())/10**(-17/20)*1.5; g=np.minimum(1,(e/th)**(-.35)); return x*g[:,None]
from scipy.ndimage import uniform_filter1d as uniform
y=glue(y)
for _ in range(5): y=y*10**((-14-m.integrated_loudness(y))/20); y=limiter(y,10**(-1.25/20))
tp=20*np.log10(np.abs(resample_poly(y,8,1,axis=0)).max()); print('LUFS',round(m.integrated_loudness(y),2),'TP',round(tp,2))
sf.write(f'{OUT}/master.wav',y,SR,subtype='PCM_24')
k0=np.abs(y).max()/np.abs(mix).max()
for k in stems: sf.write(f'{OUT}/stem_{k}.wav',np.clip(stems[k][:N]*gains[k]*k0*.7,-1,1),SR,subtype='PCM_16')
