import sys
from PIL import Image
d=sys.argv[1]; views=sys.argv[2].split(','); refs=sys.argv[3].split(',') if len(sys.argv)>3 else []
U='/root/.claude/uploads/b449459d-2823-59ef-92ac-4956c24c10fa/'
R={'front':'6ce1b43c-image.jpg','fl':'2d1c1bc9-image.jpg','back':'77eb3cf2-image.jpg','bl':'546ad0fb-image.jpg','mask':'b886eae0-image.jpg'}
ims=[Image.open(U+R[r]).convert('RGB').resize((400,500)) for r in refs]+[Image.open(f'{d}/{v}.png').convert('RGB').resize((400,500)) for v in views]
c=Image.new('RGB',(400*len(ims),500))
for i,im in enumerate(ims): c.paste(im,(400*i,0))
c.save(f'{d}/cmp.png')
