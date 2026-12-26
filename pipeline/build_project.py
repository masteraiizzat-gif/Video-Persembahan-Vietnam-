"""Writes the two editable HyperFrames projects (../project/vertical, ../project/horizontal) from one design.
usage: build_project.py WORK_DIR   -  edit copy/timing here and re-run, or edit the generated HTML directly in HyperFrames Studio."""
import json,os,shutil,subprocess,sys
W_=sys.argv[1]; ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','project')
COPY=dict(malaysia='MALAYSIA',worldstage='ON THE WORLD STAGE',nations='THREE NATIONS',onestage='ONE STAGE',name='PAK SU DEN',fullname='MOHD ABIDDIN BIN HJ AHMAD',title1='TRADITIONAL MASSAGE',title2='GRAND MASTER',event1='2026 K-STAR',event2='MASTER SHOW',vietnam='VIETNAM',heritage='HERITAGE',precision='PRECISION',mastery='MASTERY',art1='THE ART OF',art2='MALAYSIAN',art3='TRADITIONAL MASSAGE',from_my='FROM MALAYSIA',to_world='TO THE WORLD',proud='PROUDLY REPRESENTING MALAYSIA',event='2026 K-STAR MASTER SHOW')
# footage timeline: shot, start, duration, punch-in at the cut
FT=[('h1',0,1,1.10),('h2',1,1,1.12),('h3',2,1,1.10),('s3',14,2.3333,1.06),('s1',16.3333,1.75,1.08),('s2',18.0833,2.9167,1.0),('a1',21,3,1.05),('a2',24,3,1.05),('a3',27,2.5,1.06),('a4',29.5,1.5,1.08),('a5',31,2.5,1.05),('a6',33.5,3.5,1.04),
 ('c1',37,.96,1.10),('c2',37.96,.48,1.12),('c3',38.44,.48,1.12),('c4',38.92,.96,1.08),('c5',39.88,.48,1.12),('c6',40.36,.48,1.12),('c7',40.84,.96,1.08),('c8',41.8,.48,1.12),('c9',42.28,.48,1.12),('c12',42.76,.96,1.08),('c10',43.72,.98,1.08),('c11',44.7,3.3,1.0),('p1',48,3,1.0),('p2',51,3,1.0)]
G="linear-gradient(180deg,#FFF6D8 0%,#F6E3A1 20%,#D4AF37 46%,#9A741F 55%,#E3C261 70%,#FFF0BC 100%)"
BASE=f'''
      #root {{ position:absolute; inset:0; overflow:hidden; }}
      @font-face {{ font-family:"Cinzel"; font-weight:700; src:url("assets/fonts/cinzel-700.woff2") format("woff2"); }}
      @font-face {{ font-family:"Cinzel"; font-weight:900; src:url("assets/fonts/cinzel-900.woff2") format("woff2"); }}
      @font-face {{ font-family:"Montserrat"; font-weight:600; src:url("assets/fonts/montserrat-600.woff2") format("woff2"); }}
      .line {{ position:absolute; white-space:nowrap; }}
      .line span {{ display:inline-block; }}
      .gold {{ font-family:"Cinzel",serif; font-weight:900; letter-spacing:.02em; line-height:1.12; color:transparent; background-image:linear-gradient(105deg,rgba(255,255,255,0) 44%,#fff 50%,rgba(255,255,255,0) 56%),{G}; background-size:320% 100%,100% 100%; background-position:120% 0,0 0; background-repeat:no-repeat; -webkit-background-clip:text; background-clip:text; filter:drop-shadow(0 3px 2px rgba(0,0,0,.75)) drop-shadow(0 0 26px rgba(0,0,0,.65)); }}
      .white {{ font-family:"Montserrat",sans-serif; font-weight:600; letter-spacing:.14em; color:#FFFFFF; text-shadow:0 2px 6px rgba(0,0,0,.9),0 0 26px rgba(0,0,0,.7); }}
      .rule {{ height:3px; background:linear-gradient(90deg,rgba(212,175,55,0),#F6E3A1 50%,rgba(212,175,55,0)); }}
      .scrim {{ position:absolute; left:0; width:100%; }}
'''
def comp(cid,W,H,css,html,js):
    return f'''<template>
  <style>{BASE}{css}
  </style>
  <div id="root" data-composition-id="{cid}" data-width="{W}" data-height="{H}">
{html}
  </div>
  <script>
    (() => {{
      const tl = gsap.timeline({{ paused: true }});
      // gold / white line: rise out of a blur on the beat, light sweep across the metal, soft exit
      const line = (id, at, out, o = {{}}) => {{
        const el = "#" + id + " span";
        tl.fromTo(el, {{ opacity: 0, scale: o.from ?? 1.14, y: o.y ?? 0, filter: "blur(12px)" }}, {{ opacity: 1, scale: 1, y: 0, filter: "blur(0px)", duration: o.d ?? 0.34, ease: "power3.out" }}, at);
        tl.fromTo("#" + id, {{ scale: 1 }}, {{ scale: 1.035, duration: Math.max(0.1, out - at), ease: "none" }}, at);
        if (o.sweep !== false) tl.fromTo(el, {{ backgroundPosition: "120% 0, 0 0" }}, {{ backgroundPosition: "-20% 0, 0 0", duration: o.sd ?? 0.95, ease: "power1.inOut" }}, at + 0.14);
        if (!o.hold) tl.to(el, {{ opacity: 0, filter: "blur(8px)", duration: 0.22, ease: "power2.in" }}, out - 0.24);
      }};
{js}
      window.__timelines["{cid}"] = tl;
    }})();
  </script>
</template>
'''
def L(i,cls,start,dur,style,var,z=5): return f'    <div id="{i}" class="clip line" data-start="{start}" data-duration="{round(dur,3)}" data-track-index="2" style="{style};z-index:{z}"><span class="{cls}" data-var-text="{var}">{COPY[var]}</span></div>'
def build(m):
    v=m=='vertical'; W,H=(1080,1920) if v else (1920,1080); P=os.path.join(ROOT,m); os.makedirs(P+'/compositions',exist_ok=True)
    for d in('fonts','video','images','audio','js'): os.makedirs(f'{P}/assets/{d}',exist_ok=True)
    F=f'{W_}/npm/node_modules'
    for a,b in [(f'{F}/@fontsource/cinzel/files/cinzel-latin-700-normal.woff2','fonts/cinzel-700.woff2'),(f'{F}/@fontsource/cinzel/files/cinzel-latin-900-normal.woff2','fonts/cinzel-900.woff2'),(f'{F}/@fontsource/montserrat/files/montserrat-latin-600-normal.woff2','fonts/montserrat-600.woff2'),(f'{F}/gsap/dist/gsap.min.js','js/gsap.min.js'),(f'{W_}/portrait_reveal.png','images/portrait_reveal.png'),(f'{W_}/portrait_legacy.png','images/portrait_legacy.png'),(f'{W_}/audio/master.wav','audio/master.wav')]: shutil.copy(a,f'{P}/assets/{b}')
    k=m[0]; miss=[]
    for a,b in [(f'flags_{k}.mp4','flags.mp4'),(f'end_{k}.mp4','end.mp4')]+[(f'shots/{n}_{k}.mp4',f'{n}.mp4') for n,*_ in FT]+([('shots/a1led_v.mp4','a1led.mp4')] if v else []):
        src,dst=f'{W_}/{a}',f'{P}/assets/video/{b}'
        if os.path.exists(src):   # 0.1 s of held tail so a cut that falls between frames never shows black
            if not os.path.exists(dst) or os.path.getmtime(dst)<os.path.getmtime(src) or os.path.getsize(dst)<60000: subprocess.run(['ffmpeg','-v','error','-y','-i',src,'-vf','tpad=stop_mode=clone:stop_duration=0.1','-c:v','libx264','-crf','17','-preset','fast','-g','15','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',dst],check=True)
        else: miss.append(b)
    if miss: print(m,'missing footage:',miss)
    # -------- layout per format --------
    C=lambda y,s:f'left:0;width:{W}px;text-align:center;top:{y}px;font-size:{s}px'
    A=lambda x,y,s,al='left':(f'left:{x}px' if al=='left' else f'right:{x}px')+f';top:{y}px;font-size:{s}px;transform-origin:{al} center'
    c={}
    bot=lambda y0,op=.82:f'<div class="scrim" style="top:{y0}px;height:{H-y0}px;background:linear-gradient(180deg,rgba(5,3,6,0),rgba(5,3,6,{op}) 45%,rgba(5,3,6,{op}))"></div>'
    # HOOK 0-3
    y=(1350,1370,1235) if v else (800,800,800)
    c['hook']=(0,3,'',"\n".join(['    '+bot(1080 if v else 620),L('hk-my','gold',.12,1.33,C(y[0],150 if v else 170),'malaysia'),L('hk-ws','gold',1.5,1.5,C(y[1]+20,72 if v else 104),'worldstage')]),
      '      line("hk-my", 0.12, 1.45, { from: 1.3, sd: 0.8 });\n      line("hk-ws", 1.5, 3.0, { sd: 0.9, hold: true });')
    # NATIONS 3-8 (local 0-5)
    y=(1330,1452) if v else (830,935); s=(94,72) if v else (104,72)
    c['nations']=(3,5,'',"\n".join([L('na-3','gold',3.2,1.8,C(y[0],s[0]) if v else A(110,96,86),'nations'),L('na-1','gold',3.95,1.05,C(y[1],s[1]) if v else A(110,200,62),'onestage')]),
      '      line("na-3", 3.2, 5, { hold: true });\n      line("na-1", 3.95, 5, { hold: true, sd: 0.8 });')
    # REVEAL 8-14 (local 0-6)
    pw=1080 if v else 1190; ph=round(pw*1024/1248)
    pstyle=f'left:{(W-pw)//2-10}px;top:300px' if v else 'right:-30px;top:104px'
    css=f'''
      .bg {{ position:absolute; inset:0; background:radial-gradient(ellipse {'86% 50% at 50% 34%' if v else '52% 84% at 71% 42%'},#9A1424 0%,#5A0A17 36%,#1A060B 72%,#050305 100%); }}
      .spot {{ position:absolute; left:{'50%' if v else '71%'}; top:{620 if v else 470}px; width:900px; height:900px; margin:-450px 0 0 -450px; background:radial-gradient(circle,rgba(246,227,161,.55),rgba(212,150,55,.20) 30%,rgba(212,175,55,0) 66%); }}
      .ray {{ position:absolute; left:{'50%' if v else '71%'}; top:-300px; width:260px; height:2100px; margin-left:-130px; transform-origin:50% 0; filter:blur(16px); }}
      .ray::before {{ content:""; position:absolute; inset:0; background:linear-gradient(180deg,rgba(246,227,161,.34),rgba(212,175,55,0) 78%); clip-path:polygon(44% 0,56% 0,100% 100%,0 100%); }}
      .por {{ position:absolute; {pstyle}; width:{pw}px; height:{ph}px; }}
      .rim {{ filter:drop-shadow(0 0 22px rgba(246,200,110,.42)); }}'''
    y0=1110 if v else 0
    if v: ls=[L('rv-n','gold',.6,5.4,C(1130,128),'name'),L('rv-f','white',1.55,4.45,C(1296,41)+';margin-left:3px','fullname'),L('rv-t','gold',2.35,3.65,C(1376,62),'title1'),L('rv-g','gold',2.6,3.4,C(1450,62),'title2'),L('rv-m','white',3.5,2.5,C(1552,46),'malaysia')]
    else: ls=[L('rv-n','gold',.6,5.4,A(110,336,122),'name'),L('rv-f','white',1.55,4.45,A(118,505,37),'fullname'),L('rv-t','gold',2.35,3.65,A(114,590,60),'title1'),L('rv-g','gold',2.6,3.4,A(114,664,60),'title2'),L('rv-m','white',3.5,2.5,A(118,770,42),'malaysia')]
    rule=f'<div id="rv-r" class="rule" style="position:absolute;z-index:5;width:{700 if v else 720}px;left:{190 if v else 110}px;top:{1280 if v else 488}px"></div>'
    c['reveal']=(8,6,css,"\n".join([f'''    <div class="bg"></div>
    <div id="rv-ray1" class="ray"></div><div id="rv-ray2" class="ray"></div><div id="rv-ray3" class="ray"></div>
    <div id="rv-spot" class="spot"></div>
    <div id="rv-por" class="por rim"><img id="rv-img" src="assets/images/portrait_reveal.png" alt="Pak Su Den" style="width:100%;height:100%" /></div>''',('    '+bot(880,.9)) if v else '    <div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(5,3,6,.86),rgba(5,3,6,.5) 42%,rgba(5,3,6,0) 62%)"></div>','    '+rule]+ls),
f'''      tl.fromTo("#rv-por", {{ scale: 1.16, y: 46, opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, 0);
      tl.fromTo("#rv-img", {{ scale: 1.13, x: 26, y: 34 }}, {{ scale: 1.0, x: -8, y: 0, duration: 5.4, ease: "power2.out" }}, 0);
      tl.to("#rv-por", {{ scale: 1.06, y: 0, duration: 5.35, ease: "sine.out" }}, 0.0);
      tl.to("#rv-por", {{ scale: 1.42, y: 40, duration: 0.65, ease: "power3.in" }}, 5.35);
      tl.fromTo("#rv-spot", {{ scale: 0.5, opacity: 0 }}, {{ scale: 1.15, opacity: 1, duration: 1.1, ease: "power2.out" }}, 0);
      tl.to("#rv-spot", {{ scale: 1.35, duration: 4.9, ease: "none" }}, 1.1);
      [[1, -34, -18], [2, -6, 10], [3, 20, 34]].forEach(([i, a, b]) => tl.fromTo("#rv-ray" + i, {{ rotation: a, opacity: 0 }}, {{ rotation: b, opacity: 0.8, duration: 6, ease: "sine.inOut" }}, 0));
      tl.fromTo("#rv-r", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.7, ease: "power3.out" }}, 1.3);
      line("rv-n", 0.6, 5.95, {{ sd: 1.2, from: 1.25 }});
      line("rv-f", 1.55, 5.95, {{ sweep: false }});
      line("rv-t", 2.35, 5.95);
      line("rv-g", 2.6, 5.95);
      line("rv-m", 3.5, 5.95, {{ sweep: false }});
      tl.fromTo("#rv-n span", {{ backgroundPosition: "120% 0, 0 0" }}, {{ backgroundPosition: "-20% 0, 0 0", duration: 1.3, ease: "power1.inOut", immediateRender: false }}, 4.2);''')
    # STAGE 14-21 (local; event 2.33, Vietnam 3.6)
    if v: ls=[L('st-1','gold',2.5,4.1,C(1140,112),'event1'),L('st-2','gold',2.7,3.9,C(1266,102),'event2'),L('st-v','white',3.6,3.0,C(1410,62),'vietnam')]
    else: ls=[L('st-1','gold',2.5,4.1,A(110,700,104),'event1'),L('st-2','gold',2.7,3.9,A(110,812,96),'event2'),L('st-v','white',3.6,3.0,A(118,940,48),'vietnam')]
    sc=bot(900) if v else '<div class="scrim" style="top:0;height:1080px;background:linear-gradient(35deg,rgba(5,3,6,.9),rgba(5,3,6,.55) 34%,rgba(5,3,6,0) 58%)"></div>'
    fade=lambda i,a,b:f'      tl.fromTo("#{i}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, {a});\n      tl.to("#{i}", {{ opacity: 0, duration: 0.3 }}, {b});\n'
    wrap=lambda i,h:f'    <div id="{i}" style="position:absolute;inset:0">{h}</div>'
    c['stage']=(14,7,'',"\n".join([wrap('st-s',sc)]+ls),fade('st-s',2.35,6.4)+'      line("st-1", 2.5, 6.6);\n      line("st-2", 2.7, 6.6);\n      line("st-v", 3.6, 6.6, { sweep: false });')
    # ART 21-37
    yy=[(890,118),(1290,124),(1290,140)] if v else [(850,120)]*3
    al=(lambda i:C(*yy[i])) if v else (lambda i:A(110,*yy[i]))
    c['art']=(21,16,'',"\n".join([wrap('ar-s1',f'<div class="scrim" style="top:{760 if v else 640}px;height:{400 if v else 440}px;background:linear-gradient(180deg,rgba(5,3,6,0),rgba(5,3,6,.72) 50%,rgba(5,3,6,{0 if v else .8}))"></div>'),wrap('ar-s2',bot(1080 if v else 640)),wrap('ar-s3',bot(1080 if v else 640,.9)),L('ar-h','gold',.5,2.4,al(0),'heritage'),L('ar-p','gold',6.05,2.35,al(1),'precision'),L('ar-m','gold',13.05,2.75,al(2),'mastery')]),
      fade('ar-s1',.35,2.6)+fade('ar-s2',5.95,8.1)+fade('ar-s3',12.5,15.7)+'      line("ar-h", 0.5, 2.9);\n      line("ar-p", 6.05, 8.4);\n      line("ar-m", 13.05, 15.8, { sd: 1.2 });')
    # CLIMAX 37-48 (gong at local 7.98)
    if v: ls=[L('cl-1','gold',8.1,2.9,C(1180,64),'art1'),L('cl-2','gold',8.3,2.7,C(1248,132),'art2'),L('cl-3','gold',8.55,2.45,C(1400,66),'art3')]
    else: ls=[L('cl-1','gold',8.1,2.9,A(975,800,84,'right'),'art1'),L('cl-2','gold',8.3,2.7,A(975,800,84),'art2'),L('cl-3','gold',8.55,2.45,C(900,84),'art3')]
    sc=bot(960,.88) if v else bot(560,.86)
    ring=f'<div id="cl-ring" style="position:absolute;left:50%;top:46%;width:420px;height:420px;margin:-210px 0 0 -210px;border-radius:50%;border:10px solid #F6E3A1;box-shadow:0 0 60px 14px rgba(212,175,55,.7),inset 0 0 60px 10px rgba(212,175,55,.5);opacity:0"></div>'
    c['climax']=(37,11,'',"\n".join([wrap('cl-s',sc),'    '+ring]+ls),fade('cl-s',7.98,10.75)+'''      tl.fromTo("#cl-ring", { scale: 0.1, opacity: 0.95 }, { scale: 6.5, opacity: 0, duration: 0.9, ease: "power2.out", immediateRender: false }, 7.98);
      line("cl-1", 8.1, 11, { from: 1.3 });
      line("cl-2", 8.3, 11, { from: 1.4, sd: 1.3 });
      line("cl-3", 8.55, 11, { from: 1.2, sd: 1.5 });''')
    # PRIDE 48-54
    pl=(lambda:C(1270,96)) if v else (lambda:A(110,820,112))
    c['pride']=(48,6,'',"\n".join([wrap('pr-s',bot(1040 if v else 600)),L('pr-1','gold',.4,2.5,pl(),'from_my'),L('pr-2','gold',3.2,2.65,pl(),'to_world')]),fade('pr-s',.2,5.7)+'      line("pr-1", 0.4, 2.9, { sd: 1.4 });\n      line("pr-2", 3.2, 5.85, { sd: 1.4 });')
    # LEGACY 54-58
    lw=930 if v else 860; lh=round(lw*1488/1094)
    pst=f'left:{W-lw+4}px;top:40px' if v else f'right:-4px;top:-20px'
    if v: ls=[L('lg-n','gold',.4,3.6,C(1122,128),'name'),L('lg-p','white',1.0,3.0,C(1284,36)+';margin-left:2px','proud'),L('lg-e','gold',1.45,2.55,C(1338,50),'event'),L('lg-v','white',1.8,2.2,C(1404,40),'vietnam')]
    else: ls=[L('lg-n','gold',.4,3.6,A(110,300,136),'name'),L('lg-p','white',1.0,3.0,A(118,480,33),'proud'),L('lg-e','gold',1.45,2.55,A(114,560,56),'event'),L('lg-v','white',1.8,2.2,A(118,650,46),'vietnam')]
    c['legacy']=(54,4,'',"\n".join([f'    <div id="lg-all" style="position:absolute;inset:0"><div id="lg-por" style="position:absolute;{pst};width:{lw}px;height:{lh}px"><img src="assets/images/portrait_legacy.png" alt="Pak Su Den" style="width:100%;height:100%" /></div>',('    '+f'<div class="scrim" style="top:860px;height:560px;background:linear-gradient(180deg,rgba(5,3,6,0),rgba(5,3,6,.80) 46%,rgba(5,3,6,.80) 82%,rgba(5,3,6,0))"></div>') if v else '    <div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(5,3,6,.35),rgba(5,3,6,.2) 48%,rgba(5,3,6,0) 62%)"></div>','    </div>','    <div id="lg-black" style="position:absolute;inset:0;background:#000;opacity:0;z-index:4"></div>']+ls),
f'''      tl.fromTo("#lg-por", {{ scale: 1.10, opacity: 0, y: 24 }}, {{ opacity: 1, duration: 0.45, ease: "power2.out" }}, 0);
      tl.to("#lg-por", {{ scale: 1.0, y: 0, duration: 3.9, ease: "sine.out" }}, 0);
      line("lg-n", 0.4, 4, {{ hold: true, from: 1.3, sd: 1.2 }});
      line("lg-p", 1.0, 4, {{ hold: true, sweep: false }});
      line("lg-e", 1.45, 4, {{ hold: true }});
      line("lg-v", 1.8, 4, {{ hold: true, sweep: false }});
      tl.fromTo("#lg-n span", {{ backgroundPosition: "120% 0, 0 0" }}, {{ backgroundPosition: "-20% 0, 0 0", duration: 1.0, ease: "power1.inOut", immediateRender: false }}, 2.4);
      // everything but the name sinks into black first; the name stays readable to the last frames
      tl.to(["#lg-p span", "#lg-e span", "#lg-v span"], {{ opacity: 0, duration: 0.6, ease: "power1.in" }}, 3.05);
      tl.to("#lg-black", {{ opacity: 1, duration: 0.75, ease: "power1.inOut" }}, 3.05);
      tl.to("#lg-n span", {{ opacity: 0, duration: 0.3, ease: "power2.in" }}, 3.68);''')
    for cid,(a,d,css,h,js) in c.items(): open(f'{P}/compositions/{cid}.html','w').write(comp(cid,W,H,css,h,js))
    # ATMOSPHERE: gold dust, light sweeps, flares on the big hits
    open(f'{P}/compositions/atmos.html','w').write(f'''<template>
  <style>
      #root {{ position:absolute; inset:0; overflow:hidden; pointer-events:none; }}
      #at-c {{ position:absolute; inset:0; width:100%; height:100%; mix-blend-mode:screen; }}
      #at-vig {{ position:absolute; inset:0; background:radial-gradient(ellipse at 50% 46%,rgba(0,0,0,0) 56%,rgba(4,2,5,.5) 100%); }}
      .leak {{ position:absolute; inset:-10%; opacity:0; mix-blend-mode:screen; }}
      #at-l1 {{ background:radial-gradient(ellipse 60% 45% at 50% 45%,#FFF3CC,rgba(226,170,60,.75) 30%,rgba(120,30,10,.35) 58%,rgba(0,0,0,0) 80%); }}
      #at-l2 {{ background:linear-gradient(100deg,rgba(0,0,0,0) 38%,rgba(200,130,30,.34) 45%,rgba(255,208,110,.62) 50%,rgba(200,130,30,.34) 55%,rgba(0,0,0,0) 62%); }}
      #at-flash {{ position:absolute; inset:0; background:#FFF6DC; opacity:0; }}
  </style>
  <div id="root" data-composition-id="atmos" data-width="{W}" data-height="{H}">
    <div id="at-vig"></div>
    <canvas id="at-c" width="{W}" height="{H}"></canvas>
    <div id="at-l1" class="leak"></div>
    <div id="at-l2" class="leak"></div>
    <div id="at-flash"></div>
  </div>
  <script>
    (() => {{
      const tl = gsap.timeline({{ paused: true }});
      const cv = document.getElementById("at-c"), g = cv.getContext("2d"), W = {W}, H = {H};
      let s = 2026; const R = () => ((s = (s * 16807) % 2147483647) / 2147483647);
      const P = Array.from({{ length: 130 }}, () => ({{ x: R(), y: R(), v: 0.02 + 0.07 * R(), d: R() * 6.28, r: 0.8 + 2.6 * R() ** 3, a: 0.25 + 0.75 * R(), f: 0.6 + 2.2 * R(), k: R() }}));
      // dust density through the film: [second, amount]
      const D = [[0, 0.3], [2.9, 0.35], [3.2, 0.9], [8, 1], [14, 0.9], [14.6, 0.3], [21, 0.25], [36.9, 0.25], [44.6, 0.35], [44.98, 1], [48, 0.7], [54, 1], [57, 1], [57.8, 0]];
      const amt = (t) => {{ let i = 0; while (i < D.length - 2 && t > D[i + 1][0]) i++; const [a, b] = [D[i], D[i + 1]]; return a[1] + (b[1] - a[1]) * Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))); }};
      const draw = (t) => {{
        g.clearRect(0, 0, W, H); const m = amt(t), b = Math.max(0, 1 - Math.max(0, t - 44.98) / 1.6) * (t > 44.98 ? 1 : 0);
        for (const p of P) {{
          if (p.k > m) continue;
          let y = (((p.y - p.v * t) % 1) + 1) % 1, x = (((p.x + 0.025 * Math.sin(p.d + 0.7 * t)) % 1) + 1) % 1;
          if (b > 0) {{ const q = 1 - b * b; x += (x - 0.5) * 0.9 * q * b; y += (y - 0.46) * 0.9 * q * b; }}
          const r = p.r * (1 + 1.2 * b) * {1.25 if v else 1.0}, a = p.a * (0.55 + 0.45 * Math.sin(p.d * 3 + p.f * t * 3)) * 0.85, X = x * W, Y = y * H;
          const q = g.createRadialGradient(X, Y, 0, X, Y, r * 4.5); q.addColorStop(0, "rgba(255,240,200," + a + ")"); q.addColorStop(0.22, "rgba(230,180,80," + a * 0.6 + ")"); q.addColorStop(1, "rgba(150,90,20,0)");
          g.fillStyle = q; g.fillRect(X - r * 4.5, Y - r * 4.5, r * 9, r * 9);
        }}
      }};
      const clock = {{ _t: 0, get t() {{ return this._t; }}, set t(x) {{ this._t = x; draw(x); }} }};
      tl.fromTo(clock, {{ t: 0 }}, {{ t: 58, duration: 58, ease: "none" }}, 0);
      const pulse = (el, at, up, down, o) => {{ tl.fromTo(el, {{ opacity: 0 }}, {{ opacity: o, duration: up, ease: "power2.in", immediateRender: false }}, at - up); tl.to(el, {{ opacity: 0, duration: down, ease: "power2.out" }}, at); }};
      const sweep = (at, d, o) => {{ tl.fromTo("#at-l2", {{ xPercent: -75, opacity: 0 }}, {{ xPercent: 75, duration: d, ease: "power1.inOut", immediateRender: false }}, at); tl.to("#at-l2", {{ opacity: o, duration: d * 0.45 }}, at); tl.to("#at-l2", {{ opacity: 0, duration: d * 0.45 }}, at + d * 0.55); }};
      pulse("#at-flash", 0.06, 0.05, 0.3, 0.75); pulse("#at-l1", 1.0, 0.08, 0.3, 0.55); pulse("#at-l1", 2.0, 0.08, 0.35, 0.6); pulse("#at-l1", 3.0, 0.12, 0.45, 0.85);
      pulse("#at-l1", 8.0, 0.3, 0.8, 1); pulse("#at-l1", 14.0, 0.5, 0.6, 1); sweep(16.1, 0.55, 0.8); pulse("#at-l1", 21.0, 0.2, 0.5, 0.7);
      sweep(26.75, 0.6, 0.7); sweep(33.2, 0.7, 0.7); pulse("#at-l1", 37.0, 0.1, 0.35, 0.8);
      pulse("#at-flash", 44.98, 0.03, 0.4, 0.9); pulse("#at-l1", 45.02, 0.03, 1.1, 0.9); sweep(46.2, 1.3, 0.55);
      pulse("#at-l1", 48.0, 0.35, 0.9, 0.7); sweep(50.6, 0.9, 0.7); pulse("#at-l1", 54.0, 0.3, 1.0, 1);
      window.__timelines["atmos"] = tl;
    }})();
  </script>
</template>
''')
    # ROOT
    vid=[]
    def V(n,a,d,box=''): return f'''      <div id="w-{n}" class="fw"{f' style="{box}"' if box else ''}><video id="v-{n}" class="clip" src="assets/video/{n}.mp4" muted playsinline data-start="{a}" data-duration="{d}" data-track-index="0"></video></div>'''
    vid.append(V('flags',3,5)); 
    for n,a,d,z in FT: vid.append(V(n,a,d,'top:960px;height:960px' if (v and n=='a1') else ''))
    if v: vid.append(V('a1led',21,3,'top:0;height:960px'))
    vid.append(V('end',54,4))
    hosts="\n".join(f'      <div id="{i}" class="host" data-composition-id="{i}" data-composition-src="compositions/{i}.html" data-start="{a}" data-duration="{d}" data-track-index="1" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:{z}"></div>' for i,a,d,z in [(i,c[i][0],c[i][1],3) for i in c]+[('atmos',0,58,2)])
    pj="\n".join(f'        punch("w-{n}", {a}, {d}, {z});' for n,a,d,z in FT)
    vs=json.dumps([dict(id=i,type='string',label=i.replace('_',' ').capitalize(),default=t) for i,t in COPY.items()])
    open(f'{P}/index.html','w').write(f'''<!doctype html>
<html lang="en" data-composition-variables='{vs}'>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <title>Pak Su Den - From Malaysia to the World ({m})</title>
    <script src="assets/js/gsap.min.js"></script>
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      html, body {{ width:{W}px; height:{H}px; overflow:hidden; background:#000; }}
      #root {{ position:relative; width:{W}px; height:{H}px; overflow:hidden; background:#000; }}
      .fw {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; overflow:hidden; z-index:1; }}
      .fw video {{ position:absolute; left:0; top:0; width:100%; height:100%; object-fit:cover; }}
      .host {{ position:absolute; inset:0; }}
      #split {{ position:absolute; left:0; top:957px; width:{W}px; height:6px; z-index:1; background:linear-gradient(90deg,#9A741F,#F6E3A1 50%,#9A741F); box-shadow:0 0 26px 4px rgba(212,175,55,.6); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="58" data-width="{W}" data-height="{H}">
      <!-- footage: swap a file in assets/video to replace a shot -->
{chr(10).join(vid)}
{'      <div id="split" class="clip" data-start="21" data-duration="3" data-track-index="0"></div>' if v else ''}
      <!-- typography and graphics: one file per scene -->
{hosts}
      <audio id="score" src="assets/audio/master.wav" data-start="0" data-duration="58" data-track-index="3" data-volume="1"></audio>
    </div>
    <script>
      (() => {{
        const tl = gsap.timeline({{ paused: true }});
        const punch = (id, at, d, z) => {{ if (z > 1) tl.fromTo("#" + id, {{ scale: z }}, {{ scale: 1, duration: Math.min(0.42, d), ease: "power3.out" }}, at); }};
{pj}
        window.__timelines["main"] = tl;
      }})();
    </script>
  </body>
</html>
''')
    for f in('hyperframes.json','package.json'): shutil.copy(f'{W_}/hf/demo/{f}',f'{P}/{f}')
    json.dump(dict(id=f'pak-su-den-{m}',name=f'Pak Su Den {m}'),open(f'{P}/meta.json','w'))
for m in('vertical','horizontal'): build(m)
