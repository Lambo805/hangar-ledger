from PIL import Image, ImageDraw
S=1024;k=S/256
im=Image.new('RGBA',(S,S),(0,0,0,0));d=ImageDraw.Draw(im)
d.rounded_rectangle([0,0,S-1,S-1],56*k,fill='#14202a')
pts=[(40,206),(40,104),(128,48),(216,104),(216,206)];pts=[(x*k,y*k) for x,y in pts]
d.line(pts,fill='#5fd3c6',width=int(16*k),joint='curve')
for x,y in (pts[0],pts[-1]): d.ellipse([x-8*k,y-8*k,x+8*k,y+8*k],fill='#5fd3c6')
d.polygon([(x*k,y*k) for x,y in [(128,92),(146,150),(188,184),(144,180),(128,200),(112,180),(68,184),(110,150)]],fill='#ff7a5c')
b=im.resize((256,256),Image.LANCZOS);b.save('src/web/icon.png');b.save('icon.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
