"""Poster portrait cutouts (pixels untouched, only alpha + upscale). usage: posters.py WORK_DIR"""
import cv2,sys,numpy as np
W=sys.argv[1]; st=lambda a,b,x:np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
def cut(img,mat,box,sc,fade,out,left=None):
    I=cv2.imread(f'{W}/src/{img}').astype(np.float32); m=cv2.imread(f'{W}/an/{mat}',0).astype(np.float32)/255; h,w=m.shape
    m=np.clip((m-.12)/.82,0,1); y=np.arange(h,dtype=np.float32)[:,None]; x=np.arange(w,dtype=np.float32)[None]; m=m*(1-st(*fade,y))
    if left: m=m*st(left[0],left[1],x+ (y-600)*left[2])
    m=np.repeat(m,1,1)*np.ones((h,w),np.float32); x0,y0,x1,y1=box; I=cv2.resize(I[y0:y1,x0:x1],None,fx=sc,fy=sc,interpolation=cv2.INTER_LANCZOS4); m=cv2.resize(m[y0:y1,x0:x1],None,fx=sc,fy=sc,interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(f'{W}/{out}',np.clip(np.dstack([I,m*255]),0,255).astype(np.uint8)); print(out,I.shape)
cut('posterB.jpg','mB.png',(240,60,1020,700),1.6,(600,692),'portrait_reveal.png')
cut('posterA.jpg','mA.png',(570,50,1254,980),1.6,(850,965),'portrait_legacy.png',(585,690,0))
