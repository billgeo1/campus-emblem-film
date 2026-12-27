"""Independent school identity film. All asset paths belong to a local school project."""
from pathlib import Path
import argparse, json, shutil, subprocess, sys, tempfile

def template(name,english):
    return dict(name=name,english=english,emblem="emblem.png",opening="opening.jpg",
                gate="gate.jpg",scenes=[dict(label="图书馆",image="library.jpg",trace=[]),
                dict(label="校园风光",image="campus.jpg",trace=[])],
                motif="petals",accent="#F4C37D",shade="#10283A",font="",latin_font="",
                seconds=32,fps=60,width=1920,music="",motto="",gate_boxes=[],english_boxes=[],
                credits=[],outline=[],white_background=False,show_labels=True,foreground=[])

def ffmpeg():
    binary=shutil.which("ffmpeg")
    if binary:return binary
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        return get_ffmpeg_exe()
    except (ImportError,RuntimeError):
        raise ValueError("请安装 imageio-ffmpeg 或将 FFmpeg 加入 PATH。")

def encode(movie,dest,width,fps,start=0,length=None):
    exe=ffmpeg()
    length=length or movie.duration
    count=round(length*fps)
    height=width*9//16
    cmd=[exe,"-hide_banner","-v","error","-nostdin","-n","-f","rawvideo","-pix_fmt","rgb24",
         "-s",f"{width}x{height}","-r",str(fps),"-i","pipe:0"]
    if movie.audio:
        tail=min(.8,length/4)
        cmd+=["-stream_loop","-1","-ss",str(start),"-i",str(movie.audio),"-map","0:v:0","-map","1:a:0",
              "-af",f"afade=t=in:d=0.18,afade=t=out:st={length-tail}:d={tail}","-c:a","aac","-b:a","192k"]
    cmd+=["-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",
          "-t",str(count/fps),"-metadata","title="+movie.cfg["name"],"-metadata","comment="+" | ".join(movie.credits),str(dest)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(count):
            p.stdin.write(movie.frame(start+i/fps).tobytes())
            if i%(fps*4)==0:print(f"{i}/{count}",flush=True)
    finally:
        try:p.stdin.close()
        finally:p.wait()
    if p.returncode:raise ValueError("视频编码失败，请检查素材和 FFmpeg。")
    test=[exe,"-v","error","-xerror","-i",str(dest),"-map","0:v:0"]
    if movie.audio:test+=["-map","0:a:0"]
    report=subprocess.run(test+["-progress","pipe:1","-nostats","-f","null","-"],check=True,capture_output=True,text=True)
    actual=[int(v[6:]) for v in report.stdout.splitlines() if v.startswith("frame=")]
    if not actual or actual[-1]!=count:raise ValueError(f"帧数异常 {actual[-1:]} / {count}")
    return count

def main():
    parser=argparse.ArgumentParser(description="从学校资料制作校徽宣传片")
    actions=parser.add_subparsers(dest="cmd",required=True)
    init=actions.add_parser("init")
    init.add_argument("--name",required=True)
    init.add_argument("--english",default="")
    for sub in [init,actions.add_parser("demo")]:
        sub.add_argument("--out",required=True,type=Path)
    for op in ("check","proof","render"):
        sub=actions.add_parser(op)
        sub.add_argument("config",type=Path)
        if op!="check":sub.add_argument("--out",required=True,type=Path)
        if op=="render":
            sub.add_argument("--preview",action="store_true")
            sub.add_argument("--range",type=float,nargs=2,metavar=("START","END"))
    args=parser.parse_args()
    if args.cmd in ("init","demo"):
        args.out.mkdir(parents=True,exist_ok=False)
        if args.cmd=="demo":
            from example import create
            cfg=create(args.out,template)
        else:cfg=template(args.name,args.english)
        path=args.out/"school.json"
        path.write_text(json.dumps(cfg,indent=2,ensure_ascii=False),encoding="utf8")
        print(path.resolve())
        return
    from engine import Film
    cfg=json.loads(args.config.read_text(encoding="utf-8-sig"))
    width=960 if getattr(args,"preview",False) or args.cmd=="proof" else cfg.get("width",1920)
    fps=24 if getattr(args,"preview",False) or args.cmd=="proof" else cfg.get("fps",60)
    movie=Film(args.config.resolve().parent,cfg,width)
    print(f"{cfg['name']} | {width}x{width*9//16} | {fps} fps | {movie.duration}s | {len(movie.scenes)} 个地标 | "+("有声" if movie.audio else "无声"))
    for warning in movie.warnings:print("提示",warning)
    if args.cmd=="check":
        ffmpeg()
        for q in (.12,.24,.39,.46,.75,.975):movie.frame(q*movie.duration)
        print("素材、字体、关键帧和编码器已检查")
        return
    dest=args.out.resolve()
    if dest.exists():raise FileExistsError("目标已存在，请选新名称 "+str(dest))
    dest.parent.mkdir(parents=True,exist_ok=True)
    if args.cmd=="proof":
        if dest.suffix.lower() not in (".jpg",".jpeg"):raise ValueError("检查图用 .jpg 文件名")
        movie.sheet().save(dest,quality=93)
    else:
        start,end=args.range or (0,movie.duration)
        if not 0<=start<end<=movie.duration or (end-start)*fps<1:raise ValueError("时间范围无效")
        with tempfile.TemporaryDirectory(dir=dest.parent) as td:
            scratch=Path(td)
            count=encode(movie,scratch/"film.mp4",width,fps,start,end-start)
            movie.sheet().save(scratch/"storyboard.jpg",quality=92)
            notes=[cfg["name"],cfg.get("english",""),f"{width}×{width*9//16} · {fps} fps · {count} 帧",
                   f"时间范围 {start:g}–{end:g} 秒","音轨为项目提供" if movie.audio else "无声版",
                   "取字方式 "+movie.method,"全片地标顺序"]+[s.get("label","") or s["image"] for s in movie.scenes]
            notes+=["","素材与授权记录"]+movie.credits+["","制作提示"]+movie.warnings
            (scratch/"credits.txt").write_text("\n".join(notes),encoding="utf-8-sig")
            dest.mkdir()
            for item in scratch.iterdir():shutil.copy2(item,dest/item.name)
    print(dest)

if __name__=="__main__":
    try:main()
    except (ValueError,KeyError,TypeError,OSError,ImportError,subprocess.CalledProcessError) as err:
        sys.exit("制作失败 "+str(err))

