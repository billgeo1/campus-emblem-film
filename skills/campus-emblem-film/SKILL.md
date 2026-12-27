---
name: campus-emblem-film
description: 为不同学校制作校徽主题宣传片。用户提到学校宣传短片、招生片、校庆片、从校门取字、校园建筑描边或让校名与校徽成形时使用。能从校名出发筹备资料，也能用现有素材搭建独立项目、生成分镜和导出 MP4。已有专版工程的局部修改优先沿用原工程。
---

# 校园宣传片 · 校徽成形

让观众从画面中认出这所学校。每次新建学校项目，从该校的标志、空间与文化重新选定镜头。直接使用本目录的脚本，运行时传项目路径。交付视频时执行渲染和检查，不停在方案阶段。

## 收集本校资料

1. 查找用户提供的文件、校名、校区、用途和时长。只有校名时，在用户允许联网的前提下，优先从该校官网的视觉识别、校园风景、图书馆、校史馆等栏目核对中英文全称、校徽和地标。校名重名、校区不明且会选错素材时，先问一个简短问题。不要把另一所学校的徽标、配色、建筑或校训带进来。
2. 收集清晰校徽、开场画面、校门或题字照片、若干地标。记录每项来源、作者、许可状态、必要署名。使用用户提供或允许复用的文件。没有可用照片时可用获准的生成图做概念镜头，注明为示意。不要伪造正式校徽、题字或校园影像。缺正式校徽时继续准备其他素材，指出具体缺口。没有题字特写可用校园主景配字体动画。
3. 从校徽构成、校园植物、水系或建筑里选一个能解释的开场意象。按用户要求调整镜头、色彩和节奏。示例包括让湖面波纹沿拱桥转为校徽边线，或让校花花瓣散入校徽。避免套用固定学校的花鸟、徽形和圈数。
4. 有授权音频时在项目内引用。用户需要原创配乐时按可用音乐工作流制作，不抓取受保护的音乐。未配音频就清楚标注无声版。

## 建立独立项目

先看 [项目配置与镜头设计](references/project.md)。把下例的工具路径写成当前 Skill 目录中的绝对路径。命令行示例采用 PowerShell，macOS 或 Linux 使用等效路径和 Python 命令。依赖见 [requirements.txt](requirements.txt)。可直接由助手完成配置，用户无需手填 JSON。

```powershell
$skill = Join-Path $HOME '.codex/skills/campus-emblem-film'
$tool = Join-Path $skill 'scripts/campus.py'
python -X utf8 $tool init --name "目标学校全称" --out 本校项目
```

依赖缺失时在当前工作区用 `python -m venv .film-env` 创建隔离环境，然后用该环境的 Python 执行 `-m pip install -r "$skill/requirements.txt"`。后续命令使用同一解释器。建议 Python 3.10–3.13。系统有可用 FFmpeg 时可只安装 Pillow 和 NumPy。中文需系统字体或项目内的合法字体。

把素材放进新项目目录，用相对路径填写 `school.json`。学校资料和创作参数留在该目录，不要修改共享 Skill 来保存某一所学校的信息。

## 试片与交付

```powershell
python -X utf8 $tool check 本校项目/school.json
python -X utf8 $tool proof 本校项目/school.json --out 本校分镜.jpg
python -X utf8 $tool render 本校项目/school.json --preview --out 本校试片
python -X utf8 $tool render 本校项目/school.json --out 本校交付
```

检查分镜和试片。重点看地标是否真实对应标注、校徽是否完整、校名文字有无缺字或遮挡、校门取字是否准确、建筑折线是否贴合、最后定格是否清晰。需要时用 `--range 10 17` 按秒预渲染局部。时长变化时按实际片长调整。检查通过后再导出全片，已有输出不会被覆盖。

交付 `film.mp4`、`storyboard.jpg`、`credits.txt` 和可编辑的学校项目。说明素材来源、示意画面、实际取字方式及音轨情况。样片使用了待授权材料时明确提醒公开发布前核实。

## 无素材试用

用户只想体验功能时可以运行下列命令。示例生成虚构的澄湾理工学院与绘制的校园景观，不用于代表真实学校。

```powershell
python -X utf8 $tool demo --out 虚构学校
python -X utf8 $tool render 虚构学校/school.json --preview --out 演示短片
```
