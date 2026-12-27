"""Deterministic fictional campus for testing. No network, school logos or bundled fonts."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from engine import fontfile

def create(root,template):
    try:
        title="澄湾理工学院"
        font=fontfile(root,None,title+"星河图书馆海岸钟楼晨曦长廊")
        labels=["星河图书馆","海岸钟楼","晨曦长廊"]
        english="CHENGWAN INSTITUTE OF TECHNOLOGY"
    except ValueError:
        title="CHENGWAN"
        english="INSTITUTE OF TECHNOLOGY"
        labels=["Meridian Library","Tide Observatory","The Arcade"]
        font=fontfile(root,None,title+english)
    cfg=template(title,english)
    cfg.update(motif="wave",accent="#F7CC82",shade="#0C2538",ink="light",threshold=166,
               credits=["FICTIONAL DEMO · 虚构学校与程序绘制的校园示意图，仅供功能演示。"])
    paper="#FFEDC1"
    emblem=Image.new("RGBA",(800,960))
    d=ImageDraw.Draw(emblem)
    rim=[(400,18),(762,119),(735,570),(665,708),(558,815),(400,938),(242,815),(135,708),(65,570),(38,119),(400,18)]
    d.polygon(rim,fill="#0C3146")
    for scale,weight in ((1,12),(.925,4)):
        d.line([(400+(x-400)*scale,478+(y-478)*scale) for x,y in rim],fill=paper,width=weight,joint="curve")
    d.ellipse((288,214,512,438),fill="#F0AC58")
    d.polygon([(118,504),(309,340),(410,448),(514,310),(678,504)],fill="#0C3146")
    d.line([(143,491),(309,340),(410,448),(514,310),(655,478)],fill=paper,width=18)
    for y,width in [(526,244),(581,213),(636,162),(691,99)]:
        d.line([(x,y+15*np.sin((x-400)/62)) for x in range(400-width,401+width)],fill=paper,width=15)
    emblem.save(root/'emblem.png')
    w,h=1600,900
    def sky(top,bottom):
        colors=np.linspace(top,bottom,h).astype('uint8')
        im=Image.fromarray(np.repeat(colors[:,None,:],w,axis=1))
        return im,ImageDraw.Draw(im)
    def landscape(d,seed):
        r=np.random.default_rng(seed)
        for i,c in enumerate(("#77979A","#486F7F","#265569")):
            horizon=520+i*75
            line=[(x,horizon-75*np.cos(x/208+i*3)+r.integers(-26,24)) for x in range(-25,w+64,48)]
            d.polygon(line+[(w,h),(0,h)],fill=c)
        d.rectangle((0,690,w,h),fill="#397788")
        for _ in range(170):
            x,y=r.integers(0,w),r.integers(701,h)
            d.line((x,y,x+r.integers(18,120),y),fill=["#609A9A","#255E72","#C3B18D"][r.choice(3,p=[.43,.45,.12])],width=2)
    im,d=sky([43,89,121],[250,190,128])
    d.ellipse((975,152,1285,462),fill=paper)
    landscape(d,44)
    im.save(root/"opening.jpg",quality=94)
    im,d=sky([66,117,149],[248,198,138])
    landscape(d,2)
    d.rectangle((0,610,w,900),fill="#12384A")
    d.rectangle((0,610,w,634),fill="#C49560")
    boxes=[]
    f=ImageFont.truetype(font,102)
    for i,ch in enumerate(title):
        x=int(w/2+(i-(len(title)-1)*.5)*134)
        y=731
        d.text((x,y),ch,font=f,fill=paper,anchor="mm")
        boxes.append([(x-61)/w,(y-64)/h,(x+61)/w,(y+64)/h])
    cfg["gate_boxes"]=boxes
    im.save(root/"gate.jpg",quality=97)
    scenes=[]
    for i,label in enumerate(labels):
        im,d=sky(*[([64,122,146],[249,213,162]),([49,62,100],[252,150,84]),([25,56,90],[108,157,163])][i])
        d.ellipse((189,144,403,358),fill="#FFD390")
        landscape(d,70+i)
        roof="#142D44"
        stone="#AC7044" if i==1 else "#AD936E"
        if i==0:
            d.rectangle((300,400,1460,700),fill=stone)
            for x in range(320,1440,76):
                d.rectangle((x,452,x+56,686),fill="#26435A")
                d.line((x+30,452,x+30,686),fill=stone,width=3)
            line=[(240,430),(870,196),(1520,430)]
            d.polygon(line,fill=roof)
            d.line(line,fill=paper,width=12)
        elif i==1:
            d.rectangle((1050,264,1280,702),fill=stone)
            d.polygon([(1015,275),(1165,61),(1315,275)],fill=roof)
            d.ellipse((1083,306,1247,470),fill=paper)
            d.line([(1165,335),(1165,388),(1222,388)],fill=roof,width=10)
            for x in [1090,1150,1210]:d.rectangle((x,533,x+30,690),fill=roof)
            line=[(1050,694),(1050,275),(1015,275),(1165,61),(1315,275),(1280,275),(1280,694)]
        else:
            d.rectangle((0,452,w,700),fill="#1B3344")
            for x in range(-80,w,195):
                d.rectangle((x+15,566,x+165,700),fill=stone)
                d.pieslice((x+15,491,x+165,641),180,360,fill=stone)
                d.line((x+36,546,x+36,695),fill=paper,width=6)
            line=[(0,452),(w,452)]
            d.line(line,fill=paper,width=13)
        for x in (38,104,1470,1570):
            d.polygon([(x,305+x%105),(x-55,754),(x+55,754)],fill="#0F3541")
        file=f'scene{i}.jpg'
        im.save(root/file,quality=94)
        scenes.append(dict(label=label,image=file,trace=[[x/w,y/h] for x,y in line]))
    cfg["scenes"]=scenes
    return cfg

