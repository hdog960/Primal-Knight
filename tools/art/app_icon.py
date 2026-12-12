# Builds the 1024x1024 App Store icon from the game's own foreground art (pixel-exact, x4).
# Usage: python3 tools/art/app_icon.py . assets/app-icon-1024.png 390 212. assets/apple-touch-icon.png (180) and favicon-32.png are LANCZOS downscales of it.
import sys, random
from PIL import Image, ImageDraw
root=sys.argv[1]; out=sys.argv[2]
x0=int(sys.argv[3]) if len(sys.argv)>3 else 380; y0=int(sys.argv[4]) if len(sys.argv)>4 else 196
fg=Image.open(f'{root}/assets/foreground.png').convert('RGBA')
S=256
crop=fg.crop((x0,y0,x0+S,y0+S))
# sky: dusk gradient, indigo to ember near the horizon
sky=Image.new('RGBA',(S,S))
top=(16,18,40); mid=(58,30,66); low=(196,86,40)
px=sky.load()
for y in range(S):
    t=y/(S*0.62)
    if t<0.6: a,b,u=top,mid,t/0.6
    else: a,b,u=mid,low,min(1,(t-0.6)/0.4)
    c=tuple(int(a[i]+(b[i]-a[i])*u) for i in range(3))
    for x in range(S): px[x,y]=c+(255,)
d=ImageDraw.Draw(sky)
# moon
mx,my,r=60,50,20
d.ellipse((mx-r,my-r,mx+r,my+r),fill=(246,226,180,255))
for (dx,dy,rr,col) in [(-6,-4,4,(226,202,152)),(7,8,3,(226,202,152)),(-2,11,2,(232,210,160))]:
    d.ellipse((mx+dx-rr,my+dy-rr,mx+dx+rr,my+dy+rr),fill=col+(255,))
rnd=random.Random(7)
for _ in range(46):
    x,y=rnd.randrange(S),rnd.randrange(int(S*0.45))
    if (x-mx)**2+(y-my)**2<(r+6)**2: continue
    b=rnd.choice([150,190,235]); sky.putpixel((x,y),(b,b,min(255,b+20),255))
# embers rising
for _ in range(26):
    x,y=rnd.randrange(S),rnd.randrange(60,int(S*0.7))
    c=rnd.choice([(255,170,60),(255,120,40),(255,210,120)])
    sky.putpixel((x,y),c+(255,))
    if rnd.random()<.4 and x+1<S: sky.putpixel((x+1,y),c+(255,))
img=Image.alpha_composite(sky,crop)
img.convert('RGB').resize((1024,1024),Image.NEAREST).save(out)
print('ok',out)
