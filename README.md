# koubo-motion 商业口播剪辑 Skill

在 Windows 上用 DeepSeek Harness（DSH）处理中文单人竖屏口播。本地转写，当前对话选词和设计动效，脚本输出 MP4 预览、分轨剪映草稿、审片表和可返修的剪辑单。支持手动标词。默认保留完整有效内容，剪辑要求以用户为准。

**[打开中文使用手册与 20 条常用提示词](references/guide.md)**　从首次试剪、指定重点词到局部返修和自制动效。想一键复制提示词，可将 [离线版 guide.html](references/guide.html) 下载到电脑，用浏览器打开。已安装的用户可直接打开技能目录下的 references/guide.html。

## 直接发给 DSH 的安装指令

> 请安装或更新 https://github.com/JoydogGit/koubo-motion 到我的 DSH 用户技能目录 ~/.dsh/skills/koubo-motion。先读 README，核对来源，备份已有版本，保留本地配置和任务。按说明检查依赖，允许用 winget 补齐 Git、Python 3.12 和 FFmpeg，用 scripts/setup.ps1 -InstallTools -Demo 安装并运行演示。遇到系统授权、协议确认、下载受阻或草稿目录不确定时告诉我。请报告检查结果和演示路径，不要读取我的客户素材或发布视频。

先安装 DSH 和剪映专业版，在剪映里新建并关闭一个本地草稿，记下设置里的草稿保存目录。下载模型需要网络和数 GB 可用空间。每个任务还会生成标准化视频、透明动效和预览，建议另留充足空间。初次配置后新开 DSH 对话，技能不在插件开关列表中。

## Windows 10/11 x64 安装步骤

在 PowerShell 运行，每步成功后再继续。缺 Git 时可在用户同意后用 winget install -e --id Git.Git 安装，重开终端。无 winget 时先手动准备 Git、Python 3.12 x64 和 FFmpeg 7 或更高版本，确保 ffmpeg 和 ffprobe 都能从 PATH 找到。需要 libass、libx264、aac 和 prores_ks。

~~~powershell
$skill = "$HOME\.dsh\skills\koubo-motion"
git clone https://github.com/JoydogGit/koubo-motion.git "$skill"
powershell.exe -NoProfile -File "$skill\scripts\setup.ps1" -InstallTools -Demo
~~~

更新时先检查 git remote -v 和 git status。来源匹配且没有本地改动时在技能目录运行 git pull --ff-only 后重跑安装。已有非 Git 目录或本地修改时先完整备份到技能目录外，保留修改并与新副本核对，勿强制覆盖。系统策略阻止脚本时依所在单位规则获取许可。

- -InstallTools 会通过 winget 安装缺少的 Python 和 FFmpeg 并接受对应软件包和源协议。不同意时自行安装后省略该参数。已有版本太低时按检查结果手动升级。
- 自动识别不到唯一的剪映草稿目录时，加 -DraftRoot "D:\实际草稿目录" 重试。只在首次配置时生效。已有配置需先检查 ~/.dsh/koubo-runtime/local.json 里的 root、python 和 jobs。不会修改登录、会员或剪映版本。
- 默认建立独立 Python 环境，按 [requirements.txt](requirements.txt) 安装依赖。缺失时从 Hugging Face 下载 Systran/faster-whisper-large-v3 到 ~/.cache/whisper-models/large-v3，另从 Google 下载 MediaPipe 分割模型和从 GitHub 下载 Noto Sans SC 可变字体到 ~/.dsh/koubo-runtime。网络中断后可重试。字体或分割模型校验失败时先核查来源和版本。剪映内金陵体需由本机剪映提供，商用前自行核对所用字体和素材授权。
- -CheckOnly 仅检查环境。-Demo 在临时目录用合成素材生成约 14 秒示例并检查分轨、时长和动效，看到 PASS 后查看预览。演示不写入剪映草稿库，不调用聊天模型。首次真片另外验证转写和剪映打开效果。
- 语音识别可用 CPU。安装脚本不配置显卡驱动。视频由本地脚本处理，交给 DSH 的逐词稿会按其模型设置处理，使用客户内容前请确认授权。

## 使用

> 用 koubo-motion 商业 V2 剪这条竖屏口播，保留内容，只收气口。普通字幕去掉逗号句号，重点字另起轨。优先用我标的词，其余你自己选。适当用打字机和拖影，配轻音效，复听复查后给我预览和剪映草稿。

读 [SKILL.md](SKILL.md) 和 [V2 剪辑单与审片流程](references/commercial.md)。支持接近 9:16 的 SDR 视频。普通字幕和原生重点字可分别改字，打字机、拖影等复杂动效是带透明通道的独立视频片段，可以移动和删除。改复杂花字时让 DSH 修改原任务的 plan.json 副本并重建。保留原片、任务和缓存，草稿引用本地文件，不可只拷草稿文件夹到另一台电脑。新快照不合并手工修改，不会自动拆分旧工程。

预览与工程共用剪辑时间线，剪映字体、关键帧插值和解码效果可能不同。交付前在实际剪映版本复查首尾、字幕、透明背景和音量。当前对话无需额外 API 密钥，模型调用按所用服务计费。旧版独立调用有计量日志时可用 scripts/usage.py 核算。

旧版 V02 浓缩短片流程仍保留。可选 Remotion 审片流程另需字体及 Node 依赖，商业 V2 无需 Node。动效组件保留 [原作者 MIT 许可](scripts/render/kit/LICENSE)。仓库不包含客户素材、模型权重和本机配置。
