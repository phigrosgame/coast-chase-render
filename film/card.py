# the end card: title and the people whose work is in the film
from PIL import Image,ImageDraw,ImageFont
W,H=1920,804; I='/usr/share/fonts/opentype/inter/'; J='/usr/share/fonts/opentype/noto/NotoSansCJK-'; im=Image.new('RGB',(W,H),(0,0,0)); d=ImageDraw.Draw(im); F=lambda f,s,i=0:ImageFont.truetype(f,s,index=i)
def spaced(x,y,t,f,sp,c):
    for ch in t: d.text((x,y),ch,font=f,fill=c); x+=d.textlength(ch,font=f)+sp
    return x
tw=sum(d.textlength(c,font=F(J+'Medium.ttc',46,3))+26 for c in '海岸追逐')-26; spaced((W-tw)/2,112,'海岸追逐',F(J+'Medium.ttc',46,3),26,(238,232,224))
t='COAST CHASE'; f=F(I+'Inter-Medium.otf',17); tw=sum(d.textlength(c,font=f)+9 for c in t)-9; spaced((W-tw)/2,190,t,f,9,(150,144,138))
R=[('RED CAR','“Tokii Abyss GT.7 V12” by Glas’kavin (CC BY 4.0), adapted by Konstantinos Chatzistavrou for Open-Grid (CC BY-NC 4.0)'),
('BLACK CAR','“CarConcept” by Eric Chadwick, Darmstadt Graphics Group, Khronos Group (CC BY 4.0), after Unity Fan (CC0)'),
('LANDSCAPE','Poly Haven, Innerscene (CC0)'),
('ENGINES','Super Cars for you, Erwin Lindsen, ePic eXhaust, Hungarian Supercar Spotters, FiExhaust, Supercars67 (CC BY 3.0)'),
('','Ears68, kyles (CC0)'),
('IMPACTS','Halleck (CC BY 4.0), squareal, magnuswaker, PauliusI, qubodup, harrisonlace, unfa, Joseph Sardin, craigsmith, Kenney and others (CC0)'),
('ORCHESTRA','VSCO 2 Community Edition, VCSL, Versilian Studios (CC0)'),
('PICTURE, SIMULATION, MUSIC','Claude')]
f1=F(I+'Inter-Medium.otf',15); f2=F(I+'Inter-Regular.otf',19); x0=560; y=290
for a,b in R:
    if a: tw=sum(d.textlength(c,font=f1)+2.4 for c in a)-2.4; spaced(x0-34-tw,y+4,a,f1,2.4,(132,126,120))
    d.text((x0,y),b,font=f2,fill=(214,209,202)); y+=31 if b.endswith('(CC BY 3.0)') else 48
    assert d.textlength(b,font=f2)<W-x0-40,(b,d.textlength(b,font=f2))
im.save('card.png'); print(y)
