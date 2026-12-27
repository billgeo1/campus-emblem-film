# 校徽成形 · Campus Emblem Film

用你学校的校徽、校门题字和校园风景，做一支能认出母校的宣传短片。这个 Codex Skill 内含本地视频渲染脚本，可以先看分镜，再导出 MP4。默认成片为 32 秒、1080p、60 帧。

**[下载 Skill 安装包](https://github.com/billgeo1/campus-emblem-film/raw/refs/heads/main/downloads/campus-emblem-film.zip)** · [下载 32 秒样片](https://github.com/billgeo1/campus-emblem-film/raw/refs/heads/main/examples/demo.mp4) · [查看镜头与参数](skills/campus-emblem-film/references/project.md)

![澄湾理工学院示例分镜，波纹汇成盾形校徽，校门题字依次飞入，图书馆屋顶、钟楼与长廊的轮廓接续描边](examples/storyboard.jpg)

示例学校“澄湾理工学院”为虚构，校园画面由脚本绘制，样片无声。安装包不含真实学校的校徽、照片或音乐。

## 安装到 Codex

下载上方的 **Skill 安装包** 并解压。将含有 `SKILL.md` 的整个 `campus-emblem-film` 文件夹放入下方对应目录，然后重新打开 Codex，在可写的工作目录里新建对话。

| 系统 | 安装后应能找到的文件 |
| --- | --- |
| Windows | `%USERPROFILE%\.codex\skills\campus-emblem-film\SKILL.md` |
| macOS / Linux | `~/.codex/skills/campus-emblem-film/SKILL.md` |

如果你使用 Codex 的 Skill 安装器，也可以直接指定 [Skill 子目录](https://github.com/billgeo1/campus-emblem-film/tree/main/skills/campus-emblem-film)。从源码安装时只复制这一个子目录。

渲染建议使用 Python 3.10–3.13 和支持校名的字体。首次运行可让 Codex 在工作目录创建虚拟环境并安装 [依赖](skills/campus-emblem-film/requirements.txt)。

## 复制一句话试用

**没有素材也能试**

> 请用 $campus-emblem-film 的 demo 生成虚构学校项目。如果缺依赖，请在工作区创建虚拟环境并安装。生成分镜，渲染预览，告诉我视频保存在哪里。

**为自己的学校制作**

> 请用 $campus-emblem-film 为【学校全称、校区】制作一支 32 秒宣传片。先看我提供的素材，再从学校官网核对校徽、中英文校名和地标。选一个与本校有关的开场意象，让校门上的字连续飞入，保留原题字。挑三处代表性建筑或景观，用它们的线条描出校徽外轮廓。先检查分镜和试片，再导出 1080p、60 帧 MP4，附可编辑项目与素材来源。

## 准备本校素材

- **校徽**　优先使用透明底的官方 PNG。可以用自定义轮廓适配盾形等非圆形校徽。
- **校门**　正面清晰的题字照片有利于取字。需要逐字标注并核对位置，缺少坐标时改用字体动画。
- **地标**　准备几张校园横图，沿屋顶、桥梁或水岸标出折线。开场可使用花瓣、波纹、光点或自备透明序列。
- **声音**　可以加入有权使用的本地音频。未提供音频时导出无声版。

每所学校的配置与素材单独存放。正式发布前，请核对校徽规范、照片和音频的使用许可，标明生成或示意画面。

## 不使用 Codex 时运行示例

在仓库根目录打开终端，激活 Python 虚拟环境后执行以下命令。再次运行时换一个新的输出目录。

```sh
python -m pip install -r skills/campus-emblem-film/requirements.txt
python -X utf8 skills/campus-emblem-film/scripts/campus.py demo --out sample
python -X utf8 skills/campus-emblem-film/scripts/campus.py check sample/school.json
python -X utf8 skills/campus-emblem-film/scripts/campus.py render sample/school.json --preview --out sample-preview
```

打开 `sample-preview/film.mp4` 查看 960×540、24 帧预览。同目录还会生成 `storyboard.jpg` 和 `credits.txt`。去掉 `--preview` 并指定新的输出目录即可按项目参数导出全片。更多选项见 [制作流程](skills/campus-emblem-film/SKILL.md) 和 [项目配置](skills/campus-emblem-film/references/project.md)。
