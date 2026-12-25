"""Best parts of two refined pictures (`refine-1.json`) joined, the key and the beard drawn again; then `refine-2.json` makes `drawing` and the enlarged head. Run it where those pictures are."""
import os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../ai'))
from sketch import Sketch
from PIL import Image
from scipy.ndimage import gaussian_filter
a=np.asarray(Image.open('r8_42.png').convert('RGB'),float); b=np.asarray(Image.open('r3_42.png').convert('RGB'),float)
m=np.zeros(a.shape[:2]); m[470:524,170:248]=1; m[470:524,424:500]=1
m=gaussian_filter(m,2.5)[...,None]; im=Image.fromarray((a*(1-m)+b*m).astype('uint8')).resize((1280,1600),Image.LANCZOS)
s=Sketch(1280,1600,im,k=1)
s.shape([(596,770),(596,960),(700,960),(712,840),(716,760),(668,800)],(30,40,50),soft=20,gloss=0)      # the pendant out
s.line([(600,940),(640,890),(690,800),(706,752)],(206,150,62),13,soft=6)                                  # the tunic's edge
for x in (612,728): s.line([(x,744),(x+(668-x)*.55,800),(668,846)],(150,104,48),5,soft=3)
G=(214,158,66)
ring=s.mask(np.c_[668+25*np.cos(np.linspace(0,6.28,60)),868+25*np.sin(np.linspace(0,6.28,60))])-s.mask(np.c_[668+12*np.cos(np.linspace(0,6.28,60)),868+12*np.sin(np.linspace(0,6.28,60))])
s.put(ring,G,8); s.line([(668,892),(668,950)],G,11,soft=6); s.line([(670,930),(690,930)],G,9,soft=4); s.line([(670,946),(686,946)],G,8,soft=4)
face=s.mask([(500,520),(506,570),(540,620),(600,655),(668,664),(736,655),(800,620),(836,570),(840,520)])
s.tint(668,628,150,42,(86,66,66),0.34,26,clip=face); s.tint(668,590,46,9,(96,72,70),0.28,8,clip=face); s.tint(668,636,26,14,(66,50,52),0.45,8,clip=face); s.tint(668,612,36,3,(196,130,112),0.35,4,clip=face)
s.save('comp.png',(640,800)); s.image((1280,1600)).crop((350,90,990,730)).resize((768,768),Image.LANCZOS).save('comp_head.png')
