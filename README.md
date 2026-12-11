# PswebYue 操作手册

> **在线界面（GitHub Pages）**：<https://xyc572.github.io/PswebYue/> —— 打开即是本项目的 `index.html` 界面，位于仓库 README 之上。在线版是**纯静态演示页**：界面与 15 个预设的完整提示词都能浏览（点预设会把 Style / Lyrics 填进参数面板），但生成 / 试听 / 日志需要本机运行 `start.bat` 后访问 `http://127.0.0.1:8765`。

本地独立运行的 YuE2 提示词实验台：写一段风格描述 + 歌词，生成一首歌。不改模型权重，只调提示词写法与生成参数。

- **根目录**：`E:\PswebYue`，引擎 / 模型 / 适配器全在本目录，**运行期不依赖 `E:\YuE2-Studio`**
- **环境**：Windows / RTX 3060 Ti 8GB / yue-server `67f59c1` / `YuE2-3B-Q8_0.gguf` / CUDA13
- **两个地址**：引擎 `127.0.0.1:18087`，前端 `http://127.0.0.1:8765`

> 本文只讲**怎么操作**。字段规则、参数边界、接口、实测数据放在末尾「参考」章节，按需要查。

---

## 一、快速开始（每次开机）

1. 双击 `E:\PswebYue\start.bat`。
2. 等约 12 秒：脚本先起引擎、做自检，再起前端。引擎窗口出现 `Self-test on CUDA0: ok` 与 `Listening on 127.0.0.1:18087` 即就绪。
3. 浏览器打开 **http://127.0.0.1:8765**。
4. 看页面右上角：**「引擎在线 · 67f59c1 · 48000Hz」+ 绿点**。若是「引擎离线」，见第五章。
5. 点一个预设按钮 → 点左栏 **「生成歌曲」** → 等右栏「结果」出现播放器 → 试听 / 下载。

`start.bat` 会先检查 18087 和 8765 是否已被占用；若提示 `Frontend already listening on 8765`，说明服务已经在跑，**直接刷新浏览器**即可，不要再开第二个实例。

---

## 二、界面地图

页面分左右两栏，所有操作都在这两栏完成。

| 位置 | 卡片 | 你要用的控件 |
|------|------|--------------|
| 左栏 | **创作输入** | 预设按钮组、Style 输入框 + 中文释义行、Lyrics、`ABC 乐谱` 折叠区、**「生成歌曲」** 按钮、任务状态与错误提示 |
| 左栏 | 实时日志 | 「连接引擎日志」按钮（接引擎 SSE，看写谱/演唱进度）、清空 |
| 左栏 | 请求 JSON / A/B 记录 | 请求 JSON 预览、复制 / 保存到文件、历史记录（载入参数 / 取回旧 Job 结果） |
| 右栏 | **生成参数** | CoT、输出格式、CFG、companion、时长 / seed / lm_seed、语义温度 / 重复惩罚 / top_p / top_k、steps / plan_retries / peak_clip、纯音乐开关、高级参数 |
| 右栏 | 生成参数 → **批量实验 · 变与不变** | 随机选择数、9 行「不变/随机/步进」规则表 + 幅度、批量生成 N 首、停止、候选列表 |
| 右栏 | **结果** | 播放器、结果信息、下载音频、取回当前 Job 结果 |

**Style 下方那行中文释义**是本地词典实时翻译（259 条，最长匹配，不联网、不调模型），用来确认引擎会读到哪些英文标签；未收录的词保留英文。

---

## 三、标准流程：出第一首歌

### Step 1 · 选起点
点左栏预设按钮（人声 / 器乐 / 翻唱三组），它会把 style、lyrics、abc、参数一次性填好；也可以全部自己写。预设只是"填入面板"，**填完仍可随意改**。

### Step 2 · 写 Style
一行英文标签、逗号分隔，顺序：

```
演唱语言 + 人声 → 曲风 → 情绪 → 速度 → 乐器(2–4 种) → 录音质感
```

示例：
```
Mandarin Chinese folk ballad, female vocal, gentle and longing, 76 BPM, acoustic guitar, soft erhu, sparse arrangement, intimate recording
```
只写一个主曲风，不换行、不写"曲风定位："这类说明句。写完看下方中文释义是否符合预期。

### Step 3 · 写 Lyrics
只用**英文段落标签**：`[Intro]` `[Verse]` `[Verse 2]` `[Pre-Chorus]` `[Chorus]` `[Bridge]` `[Interlude]` `[Outro]`；段落之间空一行，每行 8–16 字，副歌每次逐字重复。BPM、乐器、情绪一律不写进歌词。

歌词量决定时长：约 1 主歌 + 1 副歌 ≈ 40–60 秒；4 分钟要 2 主歌 + 2 副歌 + Bridge + Outro。

### Step 4 · ABC 留空
`ABC 乐谱` 折叠区**保持空白**，让引擎按 style 自己规划旋律（写谱）。这是提示词能影响旋律、调式、速度的前提。只有做翻唱 / 固定曲调时才填，见 4.4。

### Step 5 · 设生成参数
右栏「生成参数」按这组起步值：

| 控件 | 起步值 | 说明 |
|------|--------|------|
| CoT 规划模式 | `full` | 旋律 + 和弦，最"作曲化" |
| 输出格式 | `wav32` | 无损；只支持 mp3 / wav32 / wav16 |
| CFG 文本引导 | `1.6` | 贴词档 1.5–1.8，>2.5 会发硬 |
| Companion LoRA | `0.6` | 0.4–0.8 人声更稳 |
| 时长(秒) | **与歌词量匹配** | 歌词少设 90–130，别设 240 |
| seed | 固定一个 | 做 A/B 时保持不变 |
| 语义温度 / 重复惩罚 / top_p / top_k | `0.9 / 1.25 / 0.9 / 50` | 温度 0.85–0.95 更贴词，1.15+ 更意外 |
| steps | `32` | NAR 扩散步数 |
| 纯音乐开关 | 不勾（人声歌） | 器乐曲见 4.2 |

**关键边界**：CFG 与 companion **只作用于演唱/语义阶段**，写谱阶段固定 `CFG=1.00`。所以旋律、调式、拍号由 `abc` 是否为空 + `cot` 决定，改 CFG 救不了被锁死的谱。

### Step 6 · 生成与观察
点「生成歌曲」→ 左栏显示任务 id 与状态 → 想看细节就点「连接引擎日志」，日志会依次出现 `[AR] Score ...`（写谱）、`[Prompt] cot=...`、`[AR] Semantic prefill: CFG=1.60`、`[Pipeline] Done` → 右栏「结果」出现播放器与谱面信息。

### Step 7 · 留存
- 「复制请求 JSON」/「保存请求到文件」留下这一版的完整参数；
- 每首会自动写入 A/B 历史（浏览器 localStorage），之后可「载入参数」复现或「取回当前 Job 结果」；
- 「下载音频」保存 wav/mp3。

---

## 四、按目标选流程

### 4.1 普通话人声歌
按第三章标准流程即可。起点预设：`folk-female-longing`（女声民谣）、`folk-male-solemn`（男声山歌）、`guqin-wuxia`（古风武侠）。

### 4.2 纯器乐曲
1. 点任一器乐预设（`piano-solo` / `orchestral-symphonic` / `jazz-instrumental` / `electronic` / `cinematic-score` / `light-music` / `instrumental-folk`）；
2. 确认右栏「纯音乐」开关已勾上（启用 `yue2-instrumental` adapter）；
3. Lyrics 只保留英文段落标签、不写词；style 里带 `no vocals, no singing` 辅助引导；
4. 其余按标准流程提交。

没有 `no-vocals` 开关，靠 adapter 把 Vocal 声部处理为休止。采样温度：古典/钢琴 0.85–0.9，爵士/电子 1.0。

### 4.3 粤语歌
1. 点 `cantopop-ballad` 或 `cantopop-upbeat`，或把 style 开头写成 `Cantonese Cantopop ballad ...`（**不要**写 `Mandarin`）；
2. 歌词用粤语口语字：唔 / 佢 / 咗 / 嘅 / 冇 / 返嚟 / 边度 / 几时 / 我哋；
3. CFG 提到 **1.7**、语义温度 **0.85–0.9**、companion 0.6（粤语声调多，咬字更难）；
4. 时长给足（预设里 120/150 秒），短时长配长歌词会 `truncated`；
5. 想转粤曲/粤剧：`Cantopop` 换 `Cantonese opera`，乐器加 guzheng / pipa，速度降到 60–70 BPM。

语言靠标签不靠开关：`style` 原样进引擎 `[Tags]` 段、`lyrics` 进 `[Lyrics]` 段，`/tokenize-text` 实测粤语字词完整保留。

### 4.4 翻唱 / 固定曲调
1. 点翻唱组预设（`cover-folk-original` / `cover-jazz-reimagined` / `cover-cantopop`），或自己把合法 ABC 粘进 `ABC 乐谱` 折叠区；
2. `cot` 保持 `full`；style 与歌词照常写；
3. 提交 —— 引擎**跳过整个写谱阶段**，直接按给定谱面演唱（10 秒音频约 10.6 秒出，日志无一行 `[AR] Score`）。

三个翻唱预设共用**同一段 ABC、`seed=3740363146` 和同样的采样参数**，只改 style 与 lyrics，可直接对比同一曲调的不同演绎。

**边界**：`abc` 非空后，拍号 / 速度 / 调式由谱面 `M:` / `Q:` / `K:` 决定，style 里写 `76 BPM` 改不动谱面，和弦进行也固定。ABC 格式见参考 6.3。

### 4.5 批量实验（变与不变）
位置：右栏「生成参数」卡片底部的「批量实验 · 变与不变」区块。

1. 先把上方「生成参数」和左栏 Style/Lyrics 调到基准值；
2. 设「随机选择数」N（1–10）；
3. 在 9 行规则表里给每个变量选 **不变 / 随机 / 步进** 并填幅度：不变=面板当前值，随机=当前值 ± 幅度，步进=当前值 + i × 幅度（i 从 0 起）；seed 忽略幅度（取新随机种子）；
4. 点「批量生成 N 首」→ 串行提交，每首完成后立刻列出试听 / 下载与谱面；「停止」在当前任务结束后生效。

规则表里**没有数值输入框**：9 项基准值全部取自本面板上方，这里只定义"变与不变"，不存在两套设置。默认 seed=随机、其余=不变；想做标准 A/B 就把某一个变量设「步进」、seed 设「不变」。Style、Lyrics 以及 `cot` / 输出格式 / ABC / adapter / lm_seed / plan_retries / peak_clip 一律恒定。

### 4.6 A/B 对比
1. 固定 seed、歌词、`cot=full`、空 abc；
2. 一次只改一个变量（例如 CFG 1.6 → 1.7，或换一种 style 写法），各出一版；
3. 每版用「保存请求到文件」留档，历史记录会自动保存完整参数；
4. 听三个点：**咬字是否清楚、段落是否按标签走、乐器是否出现**。

同一 seed 在不同机器/引擎上不保证一致，A/B 只在本机做。批量实验的「步进」模式就是把这个流程自动化。

---

## 五、出问题怎么办

| 现象 | 原因 | 怎么做 |
|------|------|--------|
| `提交失败：WinError 10061 由于目标计算机积极拒绝` | **引擎进程不在了**，18087 无监听，代理返回 502 | 右上角会显示「引擎离线 · 请重新运行 start.bat」（15 秒心跳）。`netstat -ano \| findstr 18087` 无 LISTENING 即确认；**重新双击 start.bat**，等自检日志出现 `Listening on 127.0.0.1:18087` 再提交 |
| 请求忽好忽坏、状态栏/日志不一致 | 8765 被两个 python 同时监听，请求随机分流 | `netstat -ano \| findstr 8765` 看 LISTENING 行，停掉多余实例只留一个；`start.bat` 已有拦截，别从终端再手动起第二个 |
| 日志出现 `Semantic song 0: N tokens (truncated)` | 歌词量少于时长，后半段被截断 | 减小时长，或补足歌词段落；别在歌词很少时设 240 秒 |
| `unknown output format` | 输出格式写了 flac 等不支持值 | 只用 `mp3` / `wav32` / `wav16` |
| 生成特别慢（约 1.5 分钟 vs 32 秒） | CUDA 没加载，回退 Vulkan | 确认 `YUE_CUDA_BACKEND` 是 **DLL 完整路径** `E:\PswebYue\engine\cuda13\ggml-cuda.dll`；日志应有 `Self-test on CUDA0: ok`。start.bat 会自动设置 |
| 提示词"不起作用"、每首旋律都一样 | `abc` 非空被锁谱（历史 13 首共用同一 ABC 即此因）；或 CFG=1.00、companion=0 | 清空 ABC、用 `full`、CFG 1.6、companion 0.6；**注意 CFG 只管演唱阶段，改不了旋律** |
| 段落没按标签走 | 中文段落标签 / 歌词里写了 BPM、乐器 | 只用英文段落标签，风格信息全放 style |

---

## 六、参考

### 6.1 预设清单（15 个）

`presets/` 下每个 JSON 都是完整请求，可直接作为 `yue-server` 的 request body。前端按「人声 / 器乐 / 翻唱」三组显示按钮：预设可用 `_group` 显式指定，未指定时按是否带 `adapters` 判定人声或器乐（`app/server.py` 的 `_preset_list`）。

**人声（5）**：`cantopop-ballad`（粤语抒情·女声）、`cantopop-upbeat`（粤语中快板·男声）、`folk-female-longing`（女声民谣·思念）、`folk-male-solemn`（男声山歌·苍凉）、`guqin-wuxia`（古风武侠）

**器乐（7）**：`piano-solo`、`orchestral-symphonic`、`jazz-instrumental`、`electronic`、`cinematic-score`、`light-music`、`instrumental-folk`

**翻唱（3）**：`cover-folk-original`、`cover-jazz-reimagined`、`cover-cantopop`

格式要点：`output_format` 只支持 mp3/wav32/wav16（预设统一 wav32）；采样参数用嵌套 `semantic_sampling`，不是扁平 `semantic_temperature`；`_label` 是中文显示名，`_note` 是说明，下划线开头字段引擎忽略。

### 6.2 字段与参数速查

| 字段 | 位置 | 规则 |
|------|------|------|
| `style` | 创作输入 | 英文逗号分隔单行；语言/人声 → 曲风 → 情绪 → 速度 → 乐器 → 质感 |
| `lyrics` | 创作输入 | 英文段落标签 + 歌词，段落间空行；不写风格信息 |
| `abc` | 创作输入（折叠） | 日常留空；翻唱/续写才填，且 `cot=full` 或 `melody` |
| `cot` | 生成参数 | `full` 旋律+和弦 / `melody` 仅旋律 / `off` 无谱 |
| `cfg_scale` | 生成参数 | 贴词 1.5–1.8；**只作用演唱阶段**，写谱恒 1.00 |
| `companion_scale` | 生成参数 | 0.4–0.8 稳人声；NAR 演唱增强 LoRA |
| `duration` | 生成参数 | 与歌词量匹配 |
| `seed` / `lm_seed` | 生成参数 | A/B 时固定 |
| `semantic_sampling` | 生成参数 | temperature / top_p / top_k / repetition_penalty / min_tokens / max_tokens |
| `steps` | 生成参数 | NAR 扩散步数，默认 32 |
| `adapters` | 生成参数「纯音乐」 | 勾选即启用 `yue2-instrumental` |

### 6.3 ABC 谱面格式（翻唱用）

引擎吃的多声部写法，见任一 cover 预设的 `abc` 字段：

```
X:1  T:  M:4/4  L:1/16  Q:1/4=76
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins   clef=treble name="Ins Melody" snm="Inst."
K:Em
% intro / % verse / % outro        <- 段落标记，对应 lyrics 的 [Intro]/[Verse]/[Outro]
V: Vocal  "Em"z8"D6"z8|...          <- 和弦标注 + 休止 z（人声旋律不写在这里）
V: Ins    E,2E,G,B,EGBF4G4|...      <- 实际器乐音符
```

`V: Vocal` 声部用休止 `z` 占位、只给和弦进行，人声旋律仍由语义阶段生成；`V: Ins` 承载伴奏/旋律音符。`L:1/16` + `M:4/4` 表示每小节 16 个十六分音符单位，自定义谱面时音符时值要凑齐。内置谱面是项目内自建的和弦进行，不含商业曲目；翻录他人作品请自行确认权利。

### 6.4 启动、等价命令与 CUDA

双击 `start.bat` 即可。手动等价命令（路径全在 `E:\PswebYue` 内）：

```
:: 终端 1 — 引擎
cd /d E:\PswebYue\engine
set YUE_CUDA_BACKEND=E:\PswebYue\engine\cuda13\ggml-cuda.dll
yue-server.exe --model E:\PswebYue\models\YuE2-3B-Q8_0.gguf ^
  --vae E:\PswebYue\models\YuE2-Vae-F32.gguf ^
  --companion E:\PswebYue\models\nar_lora_joint_v9.safetensors ^
  --adapters E:\PswebYue\adapters --host 127.0.0.1 --port 18087

:: 终端 2 — 前端
cd /d E:\PswebYue
python app\server.py --engine-port 18087 --port 8765
```

`YUE_CUDA_BACKEND` 必须是 **DLL 完整路径**而非 `cuda13` 构建名。设置后日志出现 `ggml_cuda_init: found 1 CUDA devices (8191 MiB)` 与 `Self-test on CUDA0: ok`；不设则回退 Vulkan（能跑但慢）。自定义端口用 `--engine-port` / `--port` / `--engine-host`，改引擎端口时 `start.bat` 的 `ENGINE_PORT` 要同步。

### 6.5 接口（yue-server 67f59c1）

前端一律经 `/api/*` 代理访问引擎：

- `GET /health` → `{"status":"ok"}`；`GET /props` → 默认参数与可用 adapter
- `POST /synth` → `{"id":"..."}`；`GET /job?id=xx` → `{"status":"running|done","tracks_ready":N}`（`done` 时 `tracks_ready` 仍为 0，别用它判断完成）
- `GET /job?id=xx&result=0` → `multipart/mixed; boundary=yue2-batch-boundary`：JSON(abc/seeds/semantic) + 音频 + latent 三段
- 其他：`/logs`（SSE）、`/evict`、`/transcribe`、`/tokenize`、`/tokenize-text`、`/vae`
- 前端代理额外提供 `GET /api/presets`、静态托管 `/presets/*` 与 `/samples/*`、`GET /api/logs` 流式转发；**完整透传 Content-Type**（含 multipart boundary）

### 6.6 项目结构

```
E:\PswebYue\
  README.md               # 本手册
  index.html               # 根目录副本：GitHub Pages 静态演示页（由 build_pages_index.py 生成）
  build_pages_index.py     # 生成上面这份副本：内嵌 15 个预设，短路所有 /api/* 请求
  .nojekyll                # 禁用 Jekyll，保证 index.html 原样发布
  start.bat                # 一键启动「引擎 + 前端」
  engine\            # 854 MB：yue-server.exe + DLL + cuda12/cuda13 + cublas + runtime.json
  models\            # 5.2 GB：YuE2-3B-Q8_0 / YuE2-Vae-F32 / nar_lora_joint_v9 / MERT / SheetSage2
  adapters\          # 134 MB：yue2-instrumental LoRA
  app\server.py      # 静态托管 + API 代理 + SSE + 预设清单
  app\index.html     # 前端界面（参数面板 / 预设 / 中文释义 / 批量实验 / A-B 记录 / 试听）
  presets\           # 15 个完整请求 JSON
  samples\           # 实测样例音频
```

本地服务**始终读取 `app\index.html`**；根目录 `index.html` 是发布副本，由 `python build_pages_index.py` 生成：内嵌全部预设、短路所有 `/api/*` 请求（在线版不会再请求到 github.io 的 404 页面），并加一行「在线预览模式」提示。**改动 `app/index.html` 或 `presets/*.json` 后重跑该脚本再提交**。根目录的 `index.html` 与 `README.md` 并列，启用 Pages 后即为站点首页；仓库右上角 About 的 Website 链接与 README 顶部入口都指向它。

关键文件已用 sha256 与源目录比对一致（`yue-server.exe`、`ggml-vulkan.dll`、`YuE2-3B-Q8_0.gguf` MATCH）；运行期日志中 `YuE2-Studio` 出现 0 次。

> **从 GitHub clone 时请注意**：仓库只含上表中的 `README.md`、`index.html`、`build_pages_index.py`、`start.bat`、`app\`、`presets\` 以及小体积配置 / 样例（约 300 KB）。`engine\`、`models\`、`adapters\*.safetensors`、`samples\*.wav` 共约 **6.4 GB**（最大单文件 3.63 GB），超过 GitHub 单文件 100 MB 硬上限，已由 `.gitignore` 排除，需按下表自行下载放置后才能运行 `start.bat`。路径全部相对项目根目录，补齐后依然是「完全本地独立、不依赖 YuE2-Studio」的运行方式。

**二进制资产下载清单**（按 `start.bat` 实际加载顺序；标「可选」的不影响生成歌曲）：

| 放到哪里 | 文件 | 大小 | 下载地址 |
|---|---|---|---|
| `models\` | `YuE2-3B-Q8_0.gguf` | 3.81 GB | Hugging Face [`Serveurperso/YuE2-GGUF`](https://huggingface.co/Serveurperso/YuE2-GGUF/tree/main) |
| `models\` | `YuE2-Vae-F32.gguf` | 530 MB | 同上仓库（VAE 只有 F32 版） |
| `models\` | `nar_lora_joint_v9.safetensors` | 134 MB | Hugging Face [`Mothersuperior/yue2-mothersuperior-realaudio-tokenizer-v4`](https://huggingface.co/Mothersuperior/yue2-mothersuperior-realaudio-tokenizer-v4) —— Joint-v9 的 NAR 解码 LoRA，取**非** `_comfyui` 版 |
| `models\`（可选） | `MERT-v2-FullSong-Q8_0.gguf` | 902 MB | 同 `Serveurperso/YuE2-GGUF`；仅 `/transcribe`、`/tokenize` 用到 |
| `models\`（可选） | `SheetSage2-Q8_0.gguf` | 106 MB | 同上；仅扒谱用到 |
| `adapters\yue2-instrumental\` | `ar_lora_inst_v3abc.bf16.safetensors` | 133 MB | 仓库 [`Mothersuperior/YuE2-instrumental-cot-full-loras`](https://huggingface.co/Mothersuperior/YuE2-instrumental-cot-full-loras)，[固定版本直链](https://huggingface.co/Mothersuperior/YuE2-instrumental-cot-full-loras/resolve/947f2f4b28978b2b6c3e316e6a87925c76bf3c4b/ar_lora_inst_v3abc.bf16.safetensors)，sha256 `e408fd3148b75b1165f7ddbf63db575d83bb6402a0b5f876fcb767dbcb2c5414` |
| `engine\` | `yue-server.exe` + 全套 ggml/cuda DLL + `cuda12\` `cuda13\` | 854 MB | 上游 [`ServeurpersoCom/yue2.cpp`](https://github.com/ServeurpersoCom/yue2.cpp) 的 Windows 构建（`runtime.json` 记 commit `67f59c140c1d98fc69af8936792cfd8c78767938`）；最快是从已有的 YuE2-Studio 整合包 `resources\yue2-cpp` 整目录复制过来（仅为获取途径，运行期不依赖它） |
| `engine\` | `cublas64_13.dll` / `cublasLt64_13.dll` | 51 / 439 MB | [NVIDIA 官方 redist 直链](https://developer.download.nvidia.com/compute/cuda/redist/libcublas/windows-x86_64/libcublas-windows-x86_64-13.5.1.27-archive.zip)，sha256 `c946e1c825e05895747a95ed4fee18030b08052c09783b9b7b19818fd2e31f58` |

要点：

- 上游 `yue2.cpp` README 给的 GGUF 页就是 `Serveurperso/YuE2-GGUF`，文件名与本项目**完全一致**；不要换成 BF16 / Q6_K / Q5_K_M，`start.bat` 写死了 Q8_0 + F32。
- 可只拉需要的文件，例如 `pip install -U huggingface_hub` 后执行 `hf download Serveurperso/YuE2-GGUF --local-dir models --include "YuE2-3B-Q8_0.gguf" "YuE2-Vae-F32.gguf"`。国内访问 `huggingface.co` 不畅时把域名换成 `hf-mirror.com` 即可（YuE2-Studio 的 `studio-settings.json` 里也是这么做的）。
- `adapters\yue2-instrumental\adapter.json` 与 `ar_lora_inst_v3abc.bf16.safetensors.json`（含来源 URL 和 sha256）已在仓库里，不用另找。
- `samples\*.wav` 是本地实测产物，不入库；仓库里保留 469 KB 的 `sample-folk-30s.mp3` 作试听样例。
- 原始 YuE2 权重许可为 `cc-by-nc-4.0`（**非商用**），`Mothersuperior` 系列 LoRA 以各自仓库许可为准。

放齐后目录结构应与上表一致，双击 `start.bat` 即可。

### 6.7 实测基线（2026-12-11）

- 空 `abc` / `cot=full` / `cfg=1.6` / `companion=0.6` 的民谣请求：谱面 `M:4/4 Q=72–75 K:Eb`，style 的 76 BPM 被采纳，摆脱历史锁定谱 `M:3/4 Q=61 K:F`；日志 `Semantic prefill CFG=1.60`、`Score prefill CFG=1.00`。
- 器乐 `piano-solo` 30s：adapter `yue2-instrumental: 196 tensors`、`Semantic prefill CFG=1.60`，谱面 `M:4/4 Q=70 K:Bb`，wav 正常。
- 粤语 `cantopop-ballad` 30s：`Semantic prefill CFG=1.70`，谱面 `M:4/4 Q=75 K:Bb`。
- 翻唱 `cover-jazz-reimagined` 10s：12 秒完成、multipart 3.9MB、日志无 `[AR] Score`。
- CUDA13 独立引擎 30s 任务约 32 秒完成（Vulkan 约 1.5 分钟）。
- 批量 2 首（CFG 步进 1.6→1.7）：日志分别 `CFG=1.60` / `CFG=1.70`，各取回 3.8MB wav。
- 参数生成逻辑单测 10 项全通过；15 个预设的 Style 中文释义无英文残留。

### 6.8 不建议做的事

- 不要把 BPM / 乐器 / 情绪写进 `lyrics`，不要用中文段落标签。
- 不要一次堆多个互相冲突的曲风，不要在歌词很少时设 240 秒。
- 不要手动改 `studio-settings.json` 的 `assistant.own_rules`（当前 `provider: none`，助手未启用）。
- 不要开第二个前端实例（端口复用会导致请求随机分流）。

---

参考来源：YuE2 官方文档（generation.md / protocol.py）、yue2.cpp 参数表、YUE2 // GROOVE `GENERATION_CREATIVITY_KNOBS.md`。
