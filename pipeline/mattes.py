"""Subject mattes (BiRefNet_lite, MIT). usage: mattes.py SRC_DIR MODEL OUT_DIR"""
import cv2,json,sys,os,numpy as np,onnxruntime as ort
SRC,MOD,OUT=sys.argv[1:4]; os.makedirs(OUT,exist_ok=True)
S=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'shots.json')))
o=ort.SessionOptions();o.enable_cpu_mem_arena=False;o.intra_op_num_threads=4
s=ort.InferenceSession(MOD,o); M=np.array([.485,.456,.406],np.float32);D=np.array([.229,.224,.225],np.float32)
order=sorted([k for k in S if k[0]!='_' and not S[k].get('nomatte')],key=lambda k:(k!='c11',k))
for k in order:
    d=S[k]; f=f"{SRC}/{d['file']}.mp4"; c=cv2.VideoCapture(f); a,b=d['src'][0][1],d['src'][-1][1]
    step=0.1 if k=='c11' else 0.27; n=max(2,int(np.ceil((b-a)/step))+1)
    for i,t in enumerate(np.linspace(a,b,n)):
        p=f'{OUT}/{k}_{t:.3f}.png'
        if os.path.exists(p): continue
        c.set(0,t*1000); ok,fr=c.read(); h,w=fr.shape[:2]; m=np.zeros((h,w),np.float32)
        x0=0
        if w>h:
            cx=np.interp(t,[q[0] for q in d['V']],[q[1] for q in d['V']]); x0=int(np.clip(cx-180,0,w-360)); fr=fr[:,x0:x0+360]
        x=cv2.resize(fr,(1024,1024),interpolation=cv2.INTER_CUBIC)[:,:,::-1].astype(np.float32)/255
        y=s.run(None,{s.get_inputs()[0].name:((x-M)/D).transpose(2,0,1)[None]})[-1][0,0]
        if y.min()<0 or y.max()>1: y=1/(1+np.exp(-y))
        m[:,x0:x0+fr.shape[1]]=cv2.resize(y,(fr.shape[1],h)); cv2.imwrite(p,(m*255).astype(np.uint8))
    print(k,n,flush=True)
