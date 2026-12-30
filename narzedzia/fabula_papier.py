import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import sys
r=np.random.default_rng(3); W,H=960,1320
def sz(n,s):
    a=np.zeros((H,W))
    for i in range(n):
        k=2**i*4; q=Image.fromarray((r.random((k*H//W+2,k+2))*255).astype('uint8')).resize((W,H),Image.BICUBIC); a+=np.asarray(q)/255*s**i
    return (a-a.min())/(a.max()-a.min())
n=sz(7,0.62); p=np.ones((H,W,3))*np.array([226,214,184])*(0.86+0.16*n[...,None])
im=Image.fromarray(p.clip(0,255).astype('uint8')); d=ImageDraw.Draw(im,'RGBA')
for x in range(0,W,38): d.line([(x,0),(x,H)],fill=(96,120,160,54),width=2)
for y in range(18,H,38): d.line([(0,y),(W,y)],fill=(96,120,160,54),width=2)
d.line([(128,0),(128,H)],fill=(190,60,50,90),width=3)
for (x,y,q) in ((760,1080,120),(230,240,70)):  # plamy po kubku
    m=Image.new('L',(W,H),0); e=ImageDraw.Draw(m); e.ellipse([x-q,y-q,x+q,y+q],outline=90,width=11); m=m.filter(ImageFilter.GaussianBlur(3))
    im.paste(Image.new('RGB',(W,H),(140,98,52)),mask=Image.fromarray((np.asarray(m)*(0.35+0.65*n)).astype('uint8')))
a=np.asarray(im).astype(float); X,Y=np.meshgrid(np.linspace(0,1,W),np.linspace(0,1,H))
b=np.minimum(np.minimum(X,1-X),np.minimum(Y,1-Y)); a*=(0.62+0.38*np.clip(b*14+n*0.5,0,1))[...,None]
for z,s in ((0.5,0.05),(0.33,0.03)): a*=(1-s*np.exp(-((Y-z)*260)**2)-0.03*np.tanh((Y-z)*60)*np.exp(-((Y-z)*9)**2))[...,None]
al=255*np.clip((b*W+10*(sz(8,0.8)-0.62)-1.5)/2,0,1)   # poszarpany brzeg
out=np.dstack([a.clip(0,255),al]).astype('uint8'); Image.fromarray(out).save(sys.argv[1]+'/papier.png')
# kartka leżąca w scenie: to samo z pismem nie do odczytania z daleka
f=ImageFont.truetype(sys.argv[1]+'/font/Caveat.ttf',78); q=Image.fromarray(out[...,:3]); d=ImageDraw.Draw(q); y=120
for t in ('Zgasł o 16:10,','na środku podwórka.','Cewka i świece.','Klucz jest w sieni.','Zostanę na noc.','Co mi szkodzi.'): d.text((150,y),t,font=f,fill=(30,36,82)); y+=112
q.resize((480,660),Image.LANCZOS).save(sys.argv[1]+'/kartka.png')
