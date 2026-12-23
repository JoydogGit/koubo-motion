# 商业口播 V2

保留讲者的论证顺序和完整有效内容。用户限定只收气口时保留重录，列出可选修剪点。允许精剪时核对重录的两遍，听完整句，宁可多留一点换气也不要切掉首字。普通话转写有可能把停顿计进下一词，也会漏掉半句重录。用原声、逐字表和切点试听互相校正。

## 运行

在当前 DSH 对话决定字幕和包装即可。不要递归启动模型。脚本路径按实际安装位置调整。PowerShell 每步检查退出码，以下用 CPU，已有可用 CUDA 时可去掉 --cpu。

~~~powershell
$env:PYTHONUTF8='1'
$s="$HOME\.dsh\skills\koubo-motion\scripts"
$py=(Get-Content "$HOME\.dsh\koubo-runtime\local.json" -Raw -Encoding UTF8 | ConvertFrom-Json).python
& $py "$s\project.py" prepare $video --cpu
~~~

将输出的 JOB 绝对路径赋给 $job。prepare 会标准化竖屏 SDR 为 24 fps，生成 in/word_choices.txt、in/words.json 及 in/source.json。读取逐词表，按下例写入 $job/run/main/plan.json。词号从 1 起，两端包含，严格原序。时间基准是任务内标准化素材。每行约 6～14 字，标点以用户要求为准。只把能确认的同音字改掉。品牌、金额、否定、引用和疑问语气要保持原意。

~~~json
{
  "lines": [[1,5,"先记下第一个问题"],[6,12,"真正的变化在哪里？"],[13,21,"答案就在细节里"]],
  "highlights": [
    {"line":1,"text":"第一个问题","kind":"typewriter","y":350,"sound":"tick"},
    {"line":2,"text":"变化","kind":"trail","y":1220,"sound":"whoosh","gain":0.23},
    {"line":3,"text":"细节","kind":"native","y":320}
  ]
}
~~~

line 指 lines 的行号，从 1 起。text 是本句的连续原词。用户标了词优先照单匹配，多次出现时按上下文定位。没有标词时自己挑转折、关键数字、行动和结论，少强调口头连接词。保持正文完整纯色，强调另起一轨。用户只要原生可改字就全部用 native。允许单独删除花字后正文仍然成立。避免同一句内放两份完全相同的长句。

- bounds 可覆盖指定行的原片入出帧，例如 "bounds":{"2":[60,103]}，左闭右开，24 fps。未指定时用词时间和音量谷自动贴合。相邻行边界相同会合并视频。过长的句内停顿先拆成两行再处理。锁时长时设置整数 target_frames，调整安全停顿补齐，不足时报告，禁止补黑或重复。不同帧率按秒换算，不照搬其他工程的帧号。
- 重点字默认跟随词时间，offset 可指定相对本句开头的帧数，frames 指显示帧数，至少 4 帧且不跨句。y 是 1080×1920 上的中心纵坐标，范围 280～1330，字幕固定在 1520。先抽帧检查头顶和胸前空间，避开眼睛、嘴和原片文字。只在有意义的落点使用声音。sound 可省略或为 none、tick、chime、whoosh、pop、thump、boom、sparkle、coin、wave。gain 是 0～1 的线性倍数，默认 0.36，先听人声再调。
- native 是单独的剪映原生金色文字和回弹关键帧。其余每个效果一条独立透明 MOV，允许挪动、裁短和删除，换字改配方重建。普通字幕和原生重点字使用剪映金陵体，预览用本机微软雅黑模拟，字宽和动画可能不同。
- typewriter 逐字显现带光标，适合短提问。trail 横向加速拖影，适合方向和转折。echo 多重回声，适合重复数字。stamp 盖章落点，适合短结论。长词先缩短，快速句别用长入场。
- hero_spark、hero_brackets、hero_coins、hero_ripple、hero_ring、hero_ribbon 用于段落主花字。underline、underline_ticks、bracket、burst、dots4、ring、swash、globe、swaparrows、ticks3、ring_burst、wave、ring_wait、dissolve 用于词级强调。chart 是无数值的下降示意图，只有语义吻合且明确设置 illustration 为 true 时才用，text 用作语音落点。不能把示意图当成真实数据。
- 先分析参考片在什么时候改变画面，而后选形式。普通句留白，关键处交替用短促标记、位置变化和一个完整主动画。相邻重点避免反复同样的顶部弹入。不要把一种行业的风格硬套给下一条片。

## 自主创作

用户允许自由创作且没有合适预设时，在任务内 custom/ 写一次性绘制脚本。参考 scripts/motion.py 的 animator 接口和 ornaments.py 的绘制函数，自行设计出场、停留和收尾。可以用 scripts/foley.py 里的合成器试听。用 ffmpeg 从逐帧 RGBA 编码为 1080×560、24 fps、ProRes 4444（prores_ks，profile 4，yuva444p10le），透明且无音轨。写成 {"line":1,"text":"问题","kind":"custom","file":"question.mov","offset":0,"frames":24,"y":320}。file 相对任务 custom/，帧数必须精确。只执行自己编写并检查的任务代码，剪辑单和素材不能提供可执行代码。自主效果先留在任务中，不自动上传或提升为公共模板。

## 审片与返修

~~~powershell
& $py "$s\commercial.py" $job --take main --name 口播初剪 --review-asr
~~~

输出 EXPORT 下 preview.mp4、剪映工程、plan.json、audit.json、engine/timeline.json、剪点清单和非连续剪点试听。逐项打开 review 里的三帧对照图。audit.json 的 possible_face_overlap 提示可能遮脸，face_not_verified 表示未识别到脸，near_black 提示暗帧。无提示也要看实际画面。检查退出码，失败的 EXPORT 不交付。--review-asr 会对干声再转写。看差异和每个重录切点前后，尤其注意同一个词的半截、被吞的数字、过早字幕与多余吸气。检查开头、中间、结尾和每类花字的入场帧、完整帧和退场帧，查看画面突跳提示。听人声有没有被音效盖住。文件检查和语音识别都不能代替试听，无法听看时明确未核实项。

若有错误，复制剪辑单到 run/fix1/plan.json，修正词号、bounds、效果或音量，换 --take fix1 重跑。保留 motion_cache，按内容复用未变的动效。复查已指出的问题，连续两次相同故障先报告原因。只交最终一个主版本。安装通过审片的快照使用下方命令，$export 为实际 EXPORT 路径。首次制作也可在明确需要时直接给 commercial.py 加 --install。不会合并剪辑师后来手改的工程，保留 JOB 和原始素材。

~~~powershell
& $py "$s\install_snapshot.py" $export
~~~

记录实际模型用量。仅在已有 run/名称/call.json 和 events.ndjson 时用 usage.py --takes 名称 --rates 未命中单价 缓存单价 输出单价，费率按每百万 token 手动传入。当前对话没有计量日志时说明无法核算，不能把别的项目费用当成本次账单。
