"""python vfx.py movie.py [--quality fast] [--test shot@1.2,...]   cinema VFX pass + 4K export. Run finish.py first (it makes the sound and captions).
In movie.py: VFX = {"shot": [(time, (x, y), "#colour", strength), ...]}  x,y = 0..1 in the picture. Frames are upscaled to 4K, not drawn in 4K."""
import sys,os,argparse,subprocess,math
import numpy as np,cv2
from common import load,timing
ap=argparse.ArgumentParser();ap.add_argument("movie");ap.add_argument("--quality",default="fast");ap.add_argument("--test");A=ap.parse_args()
M=load(A.movie);T=timing(M);W=1920;H=int(round(W*M.SIZE[1]/M.SIZE[0]/2))*2;FX=getattr(M,"VFX",{});D=f"{M.OUT}/frames_{A.quality}"
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);r2=((xx/W-.5)**2*1.1+(yy/H-.5)**2*.9);VIG=np.clip(1.08-1.0*r2,0,1)[...,None].astype(np.float32)
rng=np.random.default_rng(5);GR=[cv2.GaussianBlur(rng.normal(0,1,(H,W)).astype(np.float32),(0,0),.8)*5 for _ in range(5)]
x=np.arange(256)/255.;def_c=lambda g,l,h:(np.clip(l+(h-l)*(x**g),0,1)*255)
S=lambda v:v+.055*np.sin((v-.5)*2*np.pi)*1.0
LUT=np.zeros((1,256,3),np.uint8)
for c,(g,l,h) in enumerate(((1.04,.022,.965),(1.0,.006,1.0),(.95,.0,1.03))):LUT[0,:,c]=np.clip(S(np.clip(l+(h-l)*x**g,0,1))*255,0,255)   # BGR: cool shadows, warm lights
hexc=lambda c:np.array([int(c[5:7],16),int(c[3:5],16),int(c[1:3],16)],np.float32)
EM=[(rng.random(),rng.random(),rng.uniform(.03,.12),rng.uniform(-.03,.03),rng.uniform(1,2.8),rng.random()*6) for _ in range(46)]
def process(im,shot,t,n):
    im=cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4);b=cv2.GaussianBlur(im,(0,0),1.6);im=cv2.addWeighted(im,1.55,b,-.55,0);hits=FX.get(shot,[])
    live=[(t-h[0],h) for h in hits if 0<=t-h[0]<1.0]
    for s,(_,(cx,cy),col,k) in live:                                             # shockwave bends the picture
        if s<.55:
            dx,dy=xx-cx*W,yy-cy*H;d=np.sqrt(dx*dx+dy*dy)+1;R=80+s*2300;a=k*30*(1-s/.55)*np.exp(-((d-R)/70)**2);im=cv2.remap(im,xx-dx/d*a,yy-dy/d*a,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    q=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA).astype(np.float32);mx=q.max(2,keepdims=True);mn=q.min(2,keepdims=True);sat=(mx-mn)/(mx+1)
    br=q*np.clip((mx-205)/50,0,1)*(.35+.65*np.clip(sat*1.6,0,1))
    glow=cv2.GaussianBlur(br,(0,0),5)*.3+cv2.GaussianBlur(br,(0,0),20)*.32+cv2.GaussianBlur(br,(0,0),sigmaX=60,sigmaY=.9)*np.array([.75,.5,.32],np.float32)
    for s,(_,(cx,cy),col,k) in live:                                             # flash, fireball light, lens streak and ring
        c=hexc(col);qx,qy=xx[:H//4,:W//4],yy[:H//4,:W//4];ax,ay=cx*W/4,cy*H/4;d2=(qx-ax)**2+(qy-ay)**2;f=math.exp(-s*6.5)*k
        glow+=np.exp(-d2/(2*(45+150*s)**2))[...,None]*(c*.7+40)*f*.85
        glow+=(np.exp(-np.abs(qy-ay)/1.6)*np.exp(-((qx-ax)/190)**2))[...,None]*(c*.6+80)*f
        R=20+s*575;glow+=np.exp(-((np.sqrt(d2)-R)/5)**2)[...,None]*c*.75*max(0,1-s/.5)*k
        if s<.09:glow+=22*k
    im=cv2.add(im,cv2.resize(np.clip(glow,0,255),(W,H),interpolation=cv2.INTER_LINEAR).astype(np.uint8))
    o=np.zeros((H,W,3),np.uint8)
    if shot in getattr(M,"EMBERS",()):                                           # drifting embers
        c=getattr(M,"EMBERS")[shot];c=hexc(c)
        for a,b0,v,w,rad,ph in EM:
            p=(((a+w*t*2+.01*math.sin(t*3+ph))%1)*W,((b0-v*t*2)%1)*H);l=.45+.55*math.sin(t*9+ph)**2;cv2.circle(o,(int(p[0]*16),int(p[1]*16)),int(rad*16),(c*l).tolist(),-1,cv2.LINE_AA,4)
    for i,(s,(_,(cx,cy),col,k)) in enumerate(live):                              # sparks thrown from the hit
        c=hexc(col);R=np.random.default_rng(i+int(cx*999))
        for _ in range(int(80*k)):
            an=R.uniform(0,2*math.pi);sp=R.uniform(250,1500);px=lambda u:(cx*W+math.cos(an)*sp*u*(1-.35*u),cy*H+math.sin(an)*sp*.8*u+620*u*u);life=R.uniform(.35,.95)
            if s<life:a_,b_=px(max(0,s-.035)),px(s);cv2.line(o,(int(a_[0]*8),int(a_[1]*8)),(int(b_[0]*8),int(b_[1]*8)),((c*.55+110)*(1-s/life)).clip(0,255).tolist(),int(R.integers(1,4)),cv2.LINE_AA,3)
    if o.any():im=cv2.add(im,cv2.add(o,cv2.GaussianBlur(cv2.resize(o,(W//2,H//2)),(0,0),4).repeat(2,0).repeat(2,1)))
    ca=sum(k*7*math.exp(-s*7) for s,(_,_,_,k) in live)                           # lens colour split on impact
    if ca>.6:
        for ch,sg in((0,-1),(2,1)):z=1+sg*ca/W*1.6;im[:,:,ch]=cv2.warpAffine(im[:,:,ch],np.float32([[z,0,(1-z)*W/2],[0,z,(1-z)*H/2]]),(W,H),borderMode=cv2.BORDER_REPLICATE)
    im=cv2.LUT(im,LUT);return np.clip(im*VIG+GR[n%5][...,None]*.55,0,255).astype(np.uint8)
def frame(s,t):
    i=min(int(t*M.FPS+1e-6),round(T[s]["dur"]*M.FPS)-1);return cv2.imread(f"{D}/{s}_{i:04d}.jpg")
if A.test:
    o=[process(frame(a.split("@")[0],float(a.split("@")[1])),a.split("@")[0],float(a.split("@")[1]),0) for a in A.test.split(",")]
    o=[cv2.resize(a,(960,H//2),interpolation=cv2.INTER_AREA) for a in o];o+=[o[0]*0]*(len(o)%2);cv2.imwrite(f"{M.OUT}/vfx_test.jpg",np.vstack([np.hstack(o[i:i+2]) for i in range(0,len(o),2)]));sys.exit()
name="".join(c if c.isalnum() else "-" for c in M.TITLE).strip("-").lower();out=f"{M.OUT}/{name}-4k.mp4";bars=(getattr(M,"BARS",0) or 0)*2;h4=H*2
vf=f"scale=3840:{h4}:flags=lanczos"+(f",pad=3840:{bars}:0:(oh-ih)/2" if bars else "")+",ass=captions.ass,format=yuv420p"
p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","24","-i","-","-i","mix.wav","-vf",vf,"-c:v","libx264","-preset","veryfast","-crf","20","-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar","48000","-c:a","aac","-b:a","192k","-movflags","+faststart","-shortest",out],stdin=subprocess.PIPE,cwd=M.OUT)
n=0
for s in M.SHOTS:
    for i in range(round(T[s.id]["dur"]*24)):t=i/24;p.stdin.write(cv2.cvtColor(process(frame(s.id,t),s.id,t,n),cv2.COLOR_BGR2RGB).tobytes());n+=1
p.stdin.close();p.wait();print(out,n,"frames")
