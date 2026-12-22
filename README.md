# koubo-motion

把中文单人竖屏口播剪成 **剪映专业版可编辑草稿**。DSH 读带时间码的逐句稿，选择保留的原话、镜头景别和强调词。本机脚本生成分轨视频、文字、音效和音乐。

适合 Windows、接近 9:16 的 SDR 竖片，输出 1080×1920、24 fps。剪映 11.8 上确认过原版草稿的文字和音效可独立选中。不同版本可能有兼容差异，先用短片试用。横屏、多人跟踪、HDR 和自动寻找产品补镜暂不支持。

## 直接发给 DSH

> 请从 https://github.com/JoydogGit/koubo-motion 安装 koubo-motion 到本机 DSH 用户技能目录。先检查已有版本和运行环境，保留已有配置和改动。按 README 安装缺少的依赖，运行 scripts/doctor.py，汇报结果。先别剪片、别调用额外付费模型。

安装后附上视频并发送：

> 用 koubo-motion 剪成 30～40 秒中文口播，暖金配色，保留两处强调。校对同音字和数字，给我可编辑的剪映草稿及素材目录。

## 已有运行环境

PowerShell 中执行。仓库根目录直接包含 SKILL.md。若目录已存在，先检查是否有本地改动。已有 Git 副本可以用 git pull --ff-only 更新，非 Git 副本先保留备份再更换，不要直接覆盖。

~~~powershell
$skill = "$HOME\.dsh\skills\koubo-motion"
git clone https://github.com/JoydogGit/koubo-motion.git $skill
$runtime = "$HOME\.dsh\koubo-runtime"
$py = "$runtime\env\Scripts\python.exe"
& $py "$skill\scripts\doctor.py"
~~~

## 新电脑首次安装

1. 准备 Windows、Git、Python 3.12、FFmpeg 和 FFprobe，将后两者加入 PATH。安装 DSH 和剪映专业版，打开剪映，记下设置里的本地草稿目录。
2. 执行上方克隆命令并设置三个变量。还没有运行环境时跳过最后一行检查，改用下列命令。把草稿路径改为本机已有目录。配置脚本只创建缺失的 local.json。

~~~powershell
py -3.12 -m venv "$runtime\env"
& $py -m pip install -r "$skill\requirements.txt"
$draftRoot = Read-Host '请输入剪映设置中的本地草稿目录'
& $py "$skill\scripts\configure.py" --root $draftRoot
~~~

3. 准备 [faster-whisper large-v3](https://huggingface.co/Systran/faster-whisper-large-v3) 和 [MediaPipe 人像分割模型](https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite)。语音模型需要数 GB 空间。下面的命令会联网下载，已有文件可直接复用。

~~~powershell
& $py -c "from huggingface_hub import snapshot_download; from pathlib import Path; snapshot_download('Systran/faster-whisper-large-v3',local_dir=Path.home()/'.cache/whisper-models/large-v3',allow_patterns=['config.json','model.bin','tokenizer.json','vocabulary.json','preprocessor_config.json'])"
if (!(Test-Path "$runtime\selfie_segmenter.tflite")) {
    Invoke-WebRequest 'https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite' -OutFile "$runtime\selfie_segmenter.tflite"
}
& $py "$skill\scripts\doctor.py"
~~~

4. 新开 DSH 会话，明确点名 koubo-motion。无可用 CUDA 环境时告诉它使用 prepare --cpu。doctor 检查依赖和模型文件是否存在，不验证 GPU、DSH 权限或剪映实际预览。手动执行步骤与剪辑单格式见 [SKILL.md](SKILL.md)。

## 编辑与交付

- 配色为 gold、mint、ice。密度为 normal、light、plain。人物背后大字、圈词、要点卡、对话和人数变化可按内容选择。文字可改，圈画路径和人像为透明视频。剪映版简化了一部分渐变和逐字动画。
- 人声按画面切点拆段，修改节奏要同步选中两轨。音乐单轨，提示音按落点拆段。改完检查音画同步、错别字、品牌数字及文字是否挡脸。
- 默认任务在用户目录 Videos/koubo-jobs。剪映通过绝对路径引用素材，请保留对应 exports 下的剪映素材目录，换电脑要带素材并重新链接。只在指定 --install 时把新草稿放入剪映目录。同名自动另存。
- 转写和媒体处理在本地执行。DSH 当前会话使用的模型可能收到逐句稿，请先确认素材使用权限。模型服务费用另计。技能不会自行发片。可选的 direct.py 会启动独立模型请求，普通 DSH 工作流不需要运行。
- 运行配置、视频、模型权重、账号和客户文稿均不在仓库中。可选 Remotion 审片流程另需字体及 Node 依赖，不影响剪映草稿生成。动效组件保留 [原作者 MIT 许可](scripts/render/kit/LICENSE)。
