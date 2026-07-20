# Agent 工作流：从剧本到 LibTV 分镜节点

本文是 **SKILL.md 的执行细节版本**。任何 agent 照本文 + `prompts/` 模板即可独立完成全流程，无需额外知识。仓库不含具体剧情，所有示例均为占位符，填入任意剧本即可复用。

---

## 0. 前置检查（每次开始先做）

```bash
libtv account info 2>&1 | grep -v NODE_TLS | grep -v trace-warnings   # 确认已登录
libtv project list 2>&1 | grep -v NODE_TLS | grep -v trace-warnings   # 确认目标画布 uuid
```

- 未登录 → `libtv login web`（弹浏览器，需人类授权，不要替人类跳过）
- 没有画布 → 让人类新建一个并给 uuid，或 `libtv project create --name "..."`
- 拿到 `<PROJECT_UUID>` 后才能建节点

---

## 第①步：收剧本

- 接受任意格式：标准剧本、网文段落、四幕混排文本（如 `examples/template/script.txt`）。
- 不需要用户写标准格式。**分析引擎会自己从乱文本提取结构**。
- 若用户没给明确题材，先按剧本内容判断，不要追问过多（用到才问）。

---

## 第②步：分析引擎 + 提修改意见（⚠️ 先停，等人敲定）

读 `prompts/analyzer.md`，用里面的规则 A-E 从剧本提取结构化信息，输出**分析摘要**：

```yaml
题材: <主类型> × <元素类型>          # 双标签，如「神豪逆袭 × 美食情怀」
核心冲突: <一句话>
情绪弧线:                            # 四幕爽感公式
  - 第一幕: <压抑铺垫>
  - 第二幕: <爽感释放/打脸>
  - 第三幕: <身份反转/觉醒>
  - 第四幕: <装逼收尾>
主要角色: [<主角>, <反派>, <配角1>, <配角2>...]
场景: [<主场景>, ...]
道具: [<核心道具>, ...]
```

**然后主动提修改意见**（基于 `prompts/analyzer.md` 的质量检查清单）：
- 钩子够不够强？第一幕能不能 3 秒内让人想看下去？
- 情绪弧线有没有断层 / 爽点密度够不够？
- 台词是否"掷地有声"（短句+感叹号）？反派是否够可恨？
- 节奏建议：哪些幕该拉长（慢动作爽点），哪些该干脆（收尾）

⚠️ **到此必须停下来，把摘要 + 修改意见交给人类审阅，等人说"敲定/按这个来"再继续。** 不要直接建节点。

---

## 第③步：锚点清单（anchors）

人类敲定后，读 `prompts/anchor_template.md`，产出锚点清单。每个锚点 = 一个生图节点：

- **角色锚点**（A1, A2…）：每个主要角色一张。描述格式见模板（年龄性别国籍开头 → 服装LOGO细节 → 面部三要素 → 反差感）。
- **场景锚点**（B1…）：复用的主场景一张（空旷无人物，纯当背景）。
- **道具锚点**（C1…）：承载剧情、反复出现的关键物体一张（微距特写）。

视觉风格全局规范（写进每个锚点 prompt 末尾，见 `prompts/node_prompts.md` 固定后缀）：
```
写实风格，电影级光影，纯黑背景（人物）/ 带环境光（场景），9:16竖幅，禁止文字水印。
```

保存为 `anchors.md`（或写入 manifest 的 `anchors` 数组）。

---

## 第④步：分镜表（storyboard）

读 `prompts/storyboard_template.md`，按幕拆镜头。每个镜头 = 一个生视频节点：

- **内容片段**：直接从剧本摘录
- **引用锚点**：该镜出现哪些角色/场景/道具 → 对应锚点 id
- **镜头描述**：6 元素公式（景别 + 运镜 + 主体动作 + 构图 + 光影 + 氛围），直接成为视频 prompt
- **台词**：写进镜头描述末尾 `台词掷地有声："短句1！短句2？短句3！"`（靠 Seedance 合成）；画外旁白单独标注
- **时长**：8~15s，按镜头类型分配（见模板时长表）

保存为 `storyboard.md`（或写入 manifest 的 `shots` 数组）。

---

## 第⑤步：批量建节点（CLI，不生成）

把 anchors + shots 整理成 `nodes_manifest.json`（格式见 `examples/template/nodes_manifest.json`），然后：

```bash
python3 scripts/create_nodes.py \
  --project <PROJECT_UUID> \
  --manifest nodes_manifest.json
```

脚本会：
1. 逐个建 anchor 生图节点 → 收集真实 node id
2. 把 shot.prompt 里的 `{{Node <anchorId>}}` 替换为真实 id
3. 逐个建 shot 生视频节点，用 `--left` 连对应锚点（一致性）
4. **绝不**加 `-r/--run`
5. 打印节点清单（id + 名称 + 引用关系）供人类审阅

> 防护：若 shot.prompt 引用了某锚点但 `anchor_refs` 漏写，脚本自动补连，避免建节点被拒。

**也可以手写命令**（仅调试用）：
```bash
libtv node create -p <PROJECT_UUID> -t image --name "A1-角色：{{主角名}}" \
  --prompt "{{年龄}}{{性别}}... 9:16竖幅+电影级光影+写实风格+纯黑背景+禁止文字水印" \
  -s model="Lib Image" -s ratio="9:16"

libtv node create -p <PROJECT_UUID> -t video --name "分镜01-..." \
  --prompt "{{主场景}}{{Node <B1_id>}}，{{主角名}}{{Node <A1_id>}}... 9:16竖幅+电影级光影+写实风格+无字幕无水印" \
  -s model="Seedance 2.0 VIP" -s ratio="9:16" -s duration=10 \
  --left <B1_id> --left <A1_id>
```

---

## 第⑥步：交给人类

脚本跑完，**列出节点清单**给人类：
- 锚点节点 N 个（角色/场景/道具）
- 分镜节点 M 个（含各自引用的锚点）
- 明确告知：**节点已建好、提示词已写好，请去画布逐项审阅，满意后手动点生成。**

不要替人类点生成。

---

## 改题材指南（换任何题材都套这套）

**完全保留（不用动）**：5 步结构、分析规则、锚点/分镜格式、6 元素镜头公式、固定后缀、一致性机制、模型参数。

**只需替换（填空）**：
- 题材双标签词库
- 锚点角色描述（新角色外貌服装）
- 分镜内容片段（新剧本）
- 镜头描述（新情节的运镜光影）

参考 `examples/template/` 把对应字段替换即可。

---

## 故障排查

| 现象 | 处理 |
|------|------|
| `libtv: command not found` | 未安装 CLI，按 LibTV 官方文档安装 |
| `401 未登录` | `libtv login web` 重新授权 |
| 节点建了但人脸跳变 | 确认 shot 的 `--left` 连了对应角色锚点，prompt 里用了 `{{Node <id>}}` |
| 视频没有声音 | 确认 manifest/video 模型支持 `enableSound`（Seedance 2.0 VIP 支持），台词已写进 prompt |
| 想换模型 | 改 manifest 里 `image_model` / `video_model` 字段 |
| 建节点报引用锚点缺失 | 检查 shot.prompt 里的 `{{Node X}}` 是否在 `anchor_refs` 中（脚本会自动补连，但仍建议手动核对） |
