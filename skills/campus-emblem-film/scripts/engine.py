"""Local, deterministic 16:9 emblem film compositor."""
from pathlib import Path
from functools import lru_cache
from math import sin,cos,pi
import math, unicodedata
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, ImageColor
R=Image.Resampling.LANCZOS
def clamp(x):return max(0.,min(1.,x))
def ease(x):
    x=clamp(x)
    return x*x*(3-2*x)
def norm(points):
    p=np.array(points,float)
    if p.ndim!=2 or p.shape[1]!=2 or len(p)<2 or not np.all((p>=0)&(p<=1)):
        raise ValueError("路径至少需要两个归一化坐标点")
    return p
def sample(p,n=360):
    steps=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    if steps[-1]<1e-5:raise ValueError("描边路径长度为零")
    return np.column_stack([np.interp(np.linspace(0,steps[-1],n),steps,q) for q in p.T])
def edge(mask):
    # Outer silhouette on radial rays. A designer-supplied outline takes priority.
    t=np.linspace(-pi/2,pi*1.5,720)
    r=np.linspace(0,1.6,512)[:,None]
    x=np.cos(t)*r
    y=np.sin(t)*r
    h,w=mask.shape
    v=mask[np.clip(np.int32((1+y)*h/2),0,h-1),np.clip(np.int32((1+x)*w/2),0,w-1)]
    reach=np.max(np.where((abs(x)<=1)&(abs(y)<=1)&(v>85),r,0),axis=0)
    ok=np.flatnonzero(reach)
    if not len(ok):raise ValueError("校徽轮廓为空")
    radius=np.interp(np.arange(len(t)),ok,reach[ok],period=len(t))
    radius=np.mean([np.roll(radius,k) for k in range(-4,5)],axis=0)
    return np.column_stack([np.cos(t)*radius,np.sin(t)*radius])
def local(root,name):
    path=(root/name).resolve()
    if not path.is_relative_to(root) or not path.is_file():raise ValueError("找不到项目内文件 "+str(name))
    return path
def fontfile(root,path,content):
    candidates=[str(local(root,path))] if path else [
        "msyhbd.ttc","msyh.ttc","PingFang.ttc","/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc","/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "NotoSansCJK-Regular.ttc","DejaVuSans.ttf","Arial.ttf","/System/Library/Fonts/Supplemental/Arial.ttf"]
    for candidate in candidates:
        try:font=ImageFont.truetype(candidate,36)
        except OSError:continue
        missing=bytes(font.getmask("\U0010ffff"))
        if all(bytes(font.getmask(ch))!=missing for ch in set(content) if not ch.isspace()):return candidate
    raise ValueError("找不到覆盖所需文字的字体，请在项目内放入可用的 TTF / OTF / TTC 并填写 font 或 latin_font")
def color(s):
    v=ImageColor.getrgb(s)
    if len(v)!=3:raise ValueError("颜色请用 #RRGGBB")
    return v
def put(bg,stamp,x,y,alpha=1):
    if alpha<=0:return
    mask=stamp.getchannel("A")
    if alpha<1:mask=mask.point(lambda i:i*alpha)
    bg.paste(stamp,(round(x-stamp.width/2),round(y-stamp.height/2)),mask)
def mark(mask,col):
    result=Image.new("RGBA",mask.size,col)
    result.putalpha(mask)
    return result
def textstamp(font,txt,col):
    x,y,u,v=font.getbbox(txt)
    img=Image.new("RGBA",(max(1,u-x+4),max(1,v-y+4)))
    ImageDraw.Draw(img).text((2-x,2-y),txt,font=font,fill=col)
    return img
def gradient(width,height,shade):
    x=np.linspace(-1,1,width,dtype=np.float32)[None,:]
    y=np.linspace(-1,1,height,dtype=np.float32)[:,None]
    a=np.uint8(np.clip(28+54*(x*x+y*y)+50*(y+1)**2/4,0,182))
    return mark(Image.fromarray(a),shade)

class Film:
    def __init__(self,root,cfg,width):
        self.root,self.cfg=root,cfg
        if not isinstance(cfg["name"],str) or not cfg["name"].strip():raise ValueError("请填写学校全名")
        self.duration=float(cfg.get("seconds",32))
        if not 12<=self.duration<=90 or cfg.get("fps",60) not in (24,25,30,50,60):raise ValueError("片长 12–90 秒，帧率可用 24、25、30、50、60")
        if width not in (640,960,1280,1920,2560,3840):raise ValueError("请选择支持的 16:9 宽度")
        self.w,self.h=width,width*9//16
        w,h=self.w,self.h
        self.scenes=cfg["scenes"]
        self.warnings=[]
        if not 1<=len(self.scenes)<=16:raise ValueError("请提供 1–16 个地标")
        if self.duration*.42/len(self.scenes)<1.1:self.warnings.append("地标切换较快，建议减少镜头或延长片长")
        self.credits=cfg.get("credits",[])
        if not isinstance(self.credits,list) or not all(isinstance(i,str) for i in self.credits):raise ValueError("credits 应为文字列表")
        if not self.credits:self.warnings.append("未记录素材来源和授权，交付前补齐")
        self.audio=local(root,cfg["music"]) if cfg.get("music") else None
        self.foreground=[local(root,s) for s in cfg.get("foreground",[])]
        if self.foreground:
            for path in self.foreground:
                with Image.open(path) as frame:
                    if "A" not in frame.getbands() and "transparency" not in frame.info:
                        raise ValueError("前景帧应有透明通道 "+path.name)
            if len(self.foreground)<8:self.warnings.append("前景帧较少，适合静态物件。飞鸟等主体建议使用连续姿态。")
        self.motif=cfg.get("motif","petals")
        if self.motif not in ("petals","wave","stars","none"):raise ValueError("motif 使用 petals / wave / stars / none")
        self.gold=color(cfg.get("accent","#F6CE91"))
        self.shade=color(cfg.get("shade","#10283A"))
        self.paper=(255,250,238)
        self.veil=gradient(w,h,self.shade)
        self.tint=Image.new("RGB",(w,h),self.shade)
        self.gate=cfg["gate"]
        self.opening=cfg.get("opening") or self.scenes[0]["image"]
        for key in set([self.opening,self.gate]+[s["image"] for s in self.scenes]):
            with Image.open(local(root,key)) as im:
                im.verify()
        for s in self.scenes:
            if s.get("trace"):norm(s["trace"])
        with Image.open(local(root,cfg["emblem"])) as src:
            badge=src.convert("RGBA")
        if cfg.get("white_background"):
            pix=np.asarray(badge.convert("RGB"))
            alpha=np.uint8(np.clip((255-pix.min(2).astype(float))*3,0,255))
            badge.putalpha(Image.fromarray(alpha))
        if not badge.getbbox():raise ValueError("校徽为空")
        badge=badge.crop(badge.getbbox())
        badge.thumbnail((round(w*.53),round(h*.64)),R)
        mask=np.asarray(badge.getchannel("A"))
        if mask.min()>200:self.warnings.append("校徽未透明化，将保留原图矩形底色。建议提供透明 PNG")
        self.badge=badge
        if cfg.get("outline"):
            points=norm(cfg["outline"])
            contour=2*np.vstack((points,points[0]))-1
        else:contour=edge(mask)
        self.edge=sample(contour*np.array([badge.width,badge.height]))/np.array([badge.width,badge.height])
        self.latin=cfg.get("english","").strip()
        self.primary=cfg["name"].strip()
        words=self.primary+cfg.get("motto","")
        if cfg.get("show_labels",True):words+="".join(s.get("label","") for s in self.scenes)
        self.font=fontfile(root,cfg.get("font"),words)
        self.second=fontfile(root,cfg.get("latin_font") or cfg.get("font"),self.latin) if self.latin else self.font
        self.lines=[self.letters(self.primary,False)]
        if self.latin:self.lines.append(self.letters(self.latin,True))
        mode=lambda line:"碑面字形" if all(a[-1] is not None for a in line) else "字体动画"
        self.method=" / ".join(map(mode,self.lines))
        if cfg.get("gate_boxes") or cfg.get("english_boxes"):
            _,z,off=self.plate(.37)
            for line in self.lines:
                for _,_,_,box,_ in line:
                    if box:
                        xy=np.asarray(box).reshape(2,2)*z-off
                        if np.any(xy<0) or np.any(xy>[w,h]):
                            self.warnings.append("部分取字框会被画幅裁切，调整 gate_focus 或重新构图")
                            break
        rng=np.random.default_rng(42)
        yy,xx=np.where(mask>85)
        idx=rng.integers(len(xx),size=1250)
        self.particles=np.stack((xx[idx]/badge.width-.5,yy[idx]/badge.height-.5),1)
        self.rand=rng.random((len(idx),3))
        self.labels=[self.title(s.get("label",""),.035,.58,self.paper) if s.get("label") and cfg.get("show_labels",True) else None for s in self.scenes]
        self.motto=self.title(cfg["motto"],.033,.84,self.gold) if cfg.get("motto") else None
        self.flare=mark(Image.fromarray(np.uint8(215*np.exp(-sum(q*q for q in np.mgrid[-1:1:81j,-1:1:81j])*6))),self.gold)
        self.flare=self.flare.resize((int(h*.14),)*2,R)

    @lru_cache(4)
    def photo(self,key):
        with Image.open(local(self.root,key)) as im:
            p=ImageOps.exif_transpose(im).convert("RGB")
        p.thumbnail((int(self.w*2),int(self.h*2)),R)
        return p

    def title(self,text,rel,limit,col):
        font=ImageFont.truetype(self.font,round(self.h*rel))
        im=textstamp(font,text,col)
        im.thumbnail((int(self.w*limit),self.h),R)
        return im

    def letters(self,text,latin):
        cfg=self.cfg
        boxes=cfg.get("english_boxes" if latin else "gate_boxes",[])
        glyphs=list(text)
        if any(unicodedata.combining(c) or unicodedata.bidirectional(c) in ("AL","R") for c in text):
            glyphs=[text]
        n=sum(not c.isspace() for c in glyphs)
        if boxes and len(boxes)!=n:raise ValueError(f"{text} 的校门字框数量应为 {n}")
        scale=3
        face=self.second if latin else self.font
        font=ImageFont.truetype(face,round(scale*self.h*(.033 if latin else .071)))
        gap=font.size*(.105 if latin else .11)
        steps=[font.getlength(c)+gap for c in glyphs]
        ratio=min(1,self.w*scale*.84/sum(steps))/scale
        x=(self.w-sum(steps)*ratio)/2
        row=[]
        for ch,step in zip(glyphs,steps):
            pos=x+step*ratio*.5
            x+=step*ratio
            if ch.isspace():continue
            stamp=textstamp(font,ch,self.paper if not latin else self.gold)
            box=boxes[len(row)] if boxes else None
            cut=None
            if box:
                if len(box)!=4 or not (0<=box[0]<box[2]<=1 and 0<=box[1]<box[3]<=1):raise ValueError(f"{ch} 字框越界")
                src=self.photo(self.gate)
                crop=src.crop(tuple(round(a*b) for a,b in zip(box,src.size*2)))
                if min(crop.size)<2:raise ValueError(f"{ch} 的字框太小")
                data=np.array(crop.convert("L"),float)
                if cfg.get("ink","light")=="dark":data=255-data
                level=cfg.get("threshold",float(np.percentile(data,35)+np.percentile(data,93))*.5)
                mat=np.clip((data-level+12)/24,0,1)
                if not .015<(mat>.5).mean()<.88:raise ValueError(f"{ch} 字框未正确分离，请调整 ink、threshold 或移除字框")
                cut=mark(Image.fromarray(np.uint8(255*mat)),self.gold)
            row.append((pos,stamp,ratio,box,cut))
        return row

    def camera(self,key,u,focus=None,still=False):
        photo=self.photo(key)
        z=1 if still else 1.025+.092*clamp(u)
        s=max(self.w/photo.width,self.h/photo.height)*z
        fw,fh=self.w/s,self.h/s
        fx,fy=focus if focus is not None else (.5,.5)
        if not (0<=fx<=1 and 0<=fy<=1):raise ValueError("focus 坐标越界")
        x=(photo.width-fw)*fx
        y=(photo.height-fh)*fy
        box=(x,y,min(photo.width,x+fw),min(photo.height,y+fh))
        frame=photo.resize((self.w,self.h),Image.Resampling.BILINEAR,box=box)
        return frame,np.array([photo.width*s,photo.height*s]),np.array([x*s,y*s])

    def scene(self,t):
        k=len(self.scenes)
        return min(k-1,max(0,int((t-.52)/.42*k)))

    def plate(self,t):
        i=self.scene(t)
        if t<.30:return self.camera(self.opening,t/.30)
        if t<.52:return self.camera(self.gate,0,self.cfg.get("gate_focus"),True)
        s=self.scenes[i]
        return self.camera(s["image"],(t-.52)*len(self.scenes)/.42-i,s.get("focus"))

    def glow(self,bg,path,strength):
        if strength<.01 or len(path)<2:return
        w,h=bg.size
        # Soft bloom at reduced resolution and one continuous fine stroke.
        layer=Image.new("L",(w//3,h//3))
        ImageDraw.Draw(layer).line([tuple(q) for q in path/3],fill=round(212*strength),width=max(1,round(h/260)))
        layer=layer.filter(ImageFilter.GaussianBlur(max(1,h/290))).resize((w,h),Image.Resampling.BILINEAR)
        bg.paste(self.gold,(0,0,w,h),layer)
        draw=ImageDraw.Draw(bg,"RGBA")
        draw.line([tuple(p) for p in path],fill=(*self.gold,round(strength*255)),width=max(1,round(h/370)),joint="curve")
        x,y=path[-1]
        put(bg,self.flare,x,y,strength)
        r=h*.005
        draw.ellipse((x-r,y-r,x+r,y+r),fill=(*self.paper,round(255*strength)))

    def opening_fx(self,bg,t,center,extent):
        if self.motif=="none":return
        phase=ease((t-.02)/.205)
        alpha=ease(t/.065)*(1-ease((t-.17)/.12))
        draw=ImageDraw.Draw(bg,"RGBA")
        w,h=bg.size
        if self.motif=="wave":
            for j in range(3):
                pts=[(x*w,h*(.52+.10*sin(x*9+phase*6+.45*j)*(1-phase)+.025*j)) for x in np.linspace(-.1,1.1,140)]
                draw.line(pts,fill=(*self.gold,int(160*alpha)),width=max(1,h//420))
        if self.motif=="petals":
            for j in range(11):
                theta=j*2.399+phase*1.9
                x=center[0]+cos(theta)*w*(.43-.37*phase)*(.63+.36*sin(j*2)**2)
                y=center[1]+sin(theta)*h*(.42-.32*phase)+h*.06*cos(j+phase*5)
                length=h*(.045+.028*sin(j)**2)*(1-phase*.8)
                turn=j+phase*(4+j*.16)
                axis=np.array([cos(turn),sin(turn)])*length
                cross=np.array([-sin(turn),cos(turn)])*length*(.08+.32*abs(cos(turn*1.45)))
                for sign in (-1,1):
                    pts=[tuple([x,y]+axis*(2*u-1)+cross*(sign*sin(pi*u)**.8+.12*sin(2*pi*u))) for u in np.linspace(0,1,24)]
                    draw.polygon(pts,fill=(*(self.paper if sign>0 else self.gold),int(218*alpha)))
        f=ease((t-.1)/.16)
        angles=self.rand[:,0]*pi*2+f*1.7
        src=np.stack([np.cos(angles)*w*.48,np.sin(angles)*h*.47],1)*self.rand[:,1:2]
        pos=center+src*(1-f)+self.particles*extent*f
        for j,(x,y) in enumerate(pos):
            r=h*(.0006+.0017*self.rand[j,2])
            draw.ellipse((x-r,y-r,x+r,y+r),fill=(*self.gold,int(alpha*198*(.4+.6*self.rand[j,2]))))

    @lru_cache(3)
    def foreground_frame(self,i):
        with Image.open(self.foreground[i]) as im:
            stamp=im.convert("RGBA")
        stamp.thumbnail((int(self.w*.32),int(self.h*.44)),R)
        return stamp

    def foreground_fx(self,bg,t):
        p=clamp((t-.06)/.166)
        f=p*(2-p)
        glyph=self.foreground_frame(round(p*(len(self.foreground)-1)))
        x=self.w*(1.16-.66*f)
        y=self.h*(.58-.08*f-.15*sin(pi*f))
        put(bg,glyph,x,y,(1-ease((t-.177)/.049))*ease(p/.12))

    def names(self,bg,t,zoom,offset):
        for index,line in enumerate(self.lines):
            for j,(endx,stamp,ratio,box,cut) in enumerate(line):
                frac=j/max(1,len(line)-1)
                start=(.336+.044*frac if index==0 else .389+.068*frac)
                dt=.083 if index==0 else .055
                if t<=start:continue
                p=ease((t-start)/dt)
                if box:
                    a,b,c,d=box
                    x,y=np.array([(a+c)/2,(b+d)/2])*zoom-offset
                    sh=(d-b)*zoom[1]
                else:
                    x=self.w*.5+(endx-self.w*.5)*1.08
                    y=self.h*(.84+.075*index)
                    sh=stamp.height*ratio*1.27
                endy=self.h*(.639+.073*index+.04*ease((t-.90)/.075))
                x=x*(1-p)+endx*p+(endx-self.w*.5)*sin(p*pi)*.16
                y=y*(1-p)+endy*p-self.h*.05*sin(p*pi)
                mix=ease((p-.44)/.49) if cut else 1.
                h=max(2,round(sh*(1-p)+stamp.height*ratio*p))
                strength=ease((t-start)/.011)
                for glyph,factor in ((cut,1-mix),(stamp,mix)):
                    if not factor:continue
                    obj=glyph.resize((max(1,round(h*glyph.width/glyph.height)),h),R)
                    put(bg,obj,x,y,strength*factor)

    def frame(self,seconds):
        t=clamp(seconds/self.duration)
        w,h=self.w,self.h
        bg,zoom,offset=self.plate(t)
        i=self.scene(t)
        k=len(self.scenes)
        u=(t-.52)*k/.42-i
        start=.30 if t<.52 else .52+.42*i/k
        fade=min(.018,.12*.42/k) if t>=.52 else .022
        if start<=t<start+fade:
            prev=self.plate(start-.00001)[0]
            bg=Image.blend(prev,bg,ease((t-start)/fade))
        bg.paste(self.veil,(0,0),self.veil)
        dark=.06+.20*ease((t-.08)/.17)+.23*ease((t-.91)/.065)
        bg=Image.blend(bg,self.tint,dark)
        grow=ease((t-.165)/.106)
        scale=(.29+.115*grow-.066*ease((t-.275)/.071)+.053*ease((t-.895)/.09))*h
        dim=np.maximum(1,np.int32(np.round(np.array(self.badge.size)*scale/max(self.badge.size))))
        center=np.array([w/2,h*(.5-.119*ease((t-.23)/.115)+.006*ease((t-.89)/.08))])
        if t<.30:self.opening_fx(bg,t,center,dim)
        if self.foreground and .06<t<.226:self.foreground_fx(bg,t)
        if grow>0:
            badge=self.badge.resize(tuple(dim),R)
            shadow=mark(badge.getchannel("A").filter(ImageFilter.GaussianBlur(h*.007)),(0,0,0))
            put(bg,shadow,center[0],center[1]+h*.006,.57*grow)
            put(bg,badge,*center,grow)
        if t>=.52 and t<.96:
            line=center+self.edge*(dim/2+h*.016)
            if self.scenes[i].get("trace") and u<.85:
                path=sample(norm(self.scenes[i]["trace"])*zoom-offset)
                target=line[:len(path)]
                f=ease((u-.24)/.56)
                path=path*(1-f)+target*f
                self.glow(bg,path[:int(360*ease(u/.5))],ease(u/.13)*(1-ease((u-.56)/.29))*.85)
            head=int(min(1,u)*359)
            wind=np.take(line,np.arange(head-67,head+1)%359,axis=0)
            self.glow(bg,wind,ease((t-.52)/.014)*(1-ease((t-.933)/.025)))
            label=self.labels[i]
            if label:
                opacity=ease(u/.24)*(1-ease((u-.76)/.22))
                put(bg,label,w*.065+label.width/2,h*.897,opacity)
                ImageDraw.Draw(bg,"RGBA").rectangle((w*.065,h*.855,w*.101,h*.858),fill=(*self.gold,int(255*opacity)))
        if t>=.33:self.names(bg,t,zoom,offset)
        if self.motto and t>.92:put(bg,self.motto,w/2,h*.844,ease((t-.92)/.048))
        fac=ease(t/.025)*(1-ease((t-.984)/.016))
        return Image.blend(self.tint,bg,fac) if fac<1 else bg

    def sheet(self):
        ticks=[.092,.202,.284,.352,.391,.451]+[.52+.42*(i+.45)/len(self.scenes) for i in range(len(self.scenes))]+[.975]
        grid=Image.new("RGB",(3*402,math.ceil(len(ticks)/3)*244),self.shade)
        draw=ImageDraw.Draw(grid)
        for j,t in enumerate(ticks):
            x,y=(j%3)*402,(j//3)*244
            grid.paste(self.frame(t*self.duration).resize((400,225),R),(x,y))
            draw.text((x+7,y+226),f"{t*self.duration:05.2f} s",fill=self.paper)
        return grid

