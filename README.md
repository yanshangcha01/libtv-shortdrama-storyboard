# LibTV Short-Drama Storyboard

> 把一段剧本自动变成 **LibTV 画布上建好的分镜节点**：分析爽感 → 提修改意见 → 敲定脚本 → 拆锚点（角色/场景/道具）→ 拆分镜 → 自动创建好所有生图/生视频节点并写好提示词。**生成按钮留给人类点。**

这是一个**自包含、可移植**的工作流框架。它逆向还原自一个验证过的 LibTV「爆款短剧」skill，目的是让你（或任何一个 AI agent）拿到**任意**剧本，都能复现同样的结果——而不依赖某个特定助手的个人记忆，也不绑定任何具体剧情。

> ⚠️ **本仓库不含任何具体剧情**。所有示例均为**占位符模板**（`examples/template/`），你只需把自己的剧本填进去即可。这是一套「分析技术」，不是某一部戏。

---

## 它能做什么

输入一段剧本（网文、自由格式脚本、四幕混排文本都行），自动产出：

| 产物 | 说明 |
|------|------|
| **结构化分析摘要** | 题材双标签、核心冲突、四幕情绪弧线、角色/场景/道具清单 |
| **修改意见** | 钩子够不够、弧线断层、台词爽感、节奏建议（**先停下来等人敲定**） |
| **锚点清单** | 每个角色/场景/道具一张"定妆照"生图节点的 prompt 来源 |
| **分镜表** | 每个镜头含内容片段、引用锚点、镜头描述、台词、时长 |
| **建好的节点** | 通过 `libtv` CLI 在指定画布上创建：锚点→生图节点，分镜→生视频节点，引用边自动连好 |

不自动生成视频（`-r/--run` 永不调用）。最后一步永远是列节点清单给你审阅，点生成的鼠标在你手上。

---

## 目录结构

```
libtv-shortdrama-storyboard/
├── README.md                 # ← 你在这
├── SKILL.md                  # agent 入口：支持 skill 的 agent 直接加载
├── AGENT_WORKFLOW.md         # 5 步详细工作流（人类/agent 都可读）
├── LICENSE
├── .gitignore
├── prompts/                  # 知识库（核心"大脑"，与剧情无关）
│   ├── analyzer.md           # 剧本分析引擎：从自由文本提取结构化信息（规则 A-E）
│   ├── anchor_template.md     # 锚点清单模板（角色/场景/道具定妆描述写法）
│   ├── storyboard_template.md # 分镜表模板（6 元素镜头公式）
│   └── node_prompts.md       # 生图/生视频 prompt 组装规则 + 拍摄手法词库
├── scripts/
│   └── create_nodes.py       # 读 manifest → 调 libtv CLI 批量建节点（不生成）
├── examples/
│   └── template/             # 占位符模板（不含具体剧情，填空即用）
│       ├── script.txt        #   剧本占位模板
│       ├── analysis.md       #   分析摘要占位模板
│       ├── anchors.md        #   锚点清单占位模板
│       ├── storyboard.md     #   分镜表占位模板
│       ├── nodes_manifest.json # 供脚本消费的最终产物（先替换占位符）
│       └── README.md
└── docs/
    └── ARCHITECTURE.md       # 完整逻辑链路还原（从剧本到节点的数据流）
```

---

## 快速开始

### 前置条件

1. **安装并登录 `libtv` CLI**
   ```bash
   # 安装方式见 LibTV 官方文档；登录：
   libtv login web          # 会弹浏览器，扫码/确认后回调完成
   libtv account info       # 确认已登录
   ```
2. **准备一个画布（project）**
   ```bash
   libtv project list        # 找到目标画布 uuid，或新建一个
   ```

### 方式 A：让 agent 跑（推荐）

把本仓库给任意支持 skill 的 agent（WorkBuddy / Claude 等），加载 `SKILL.md` 即可。然后：

> 你：「这是剧本 `examples/template/script.txt`（已填好我的剧情），建到画布 `<uuid>` 上」

agent 会按 5 步流水线执行：分析 → 提意见等你敲定 → 拆锚点/分镜 → 调 `scripts/create_nodes.py` 建节点 → 列清单给你。

### 方式 B：自己按文档跑

1. 复制 `examples/template/` 重命名为你的项目，把里面的 `{{...}}` 占位符替换成你的剧本；
2. 读 `AGENT_WORKFLOW.md` 和 `prompts/analyzer.md`，按规则分析你的剧本；
3. 照 `prompts/anchor_template.md` 和 `storyboard_template.md` 产出锚点清单与分镜表；
4. 把它们整理成 `nodes_manifest.json`（格式见 `examples/template/nodes_manifest.json`）；
5. 运行脚本：
   ```bash
   python3 scripts/create_nodes.py \
     --project <画布uuid> \
     --manifest 你的项目/nodes_manifest.json
   ```
6. 打开画布逐项审阅节点和提示词，满意后手动点生成。

---

## 设计原则（也是为什么它可移植）

- **5 步流水线固定**：输入 → 分析引擎 → 锚点清单 → 分镜表 → 建节点。换任何题材都套这套。
- **逻辑与题材解耦**：镜头语言库、固定后缀、一致性机制、模型参数**全部保留**；改题材只换"主体描述/动作/台词"四处填空。
- **中间产物可读可改**：分析摘要、锚点清单、分镜表都是 `.md`，人在每一步都能介入修改。
- **一致性靠引用不靠重写**：分镜不重新描述人物长相，只引用锚点图 → 人脸/场景不跳变。
- **生成权永远在人类**：脚本和 skill 都明确禁止自动触发生成。

---

## 已知边界

- `libtv` CLI **没有**读取/创建「skill」的命令，它只操作画布与节点。本项目的"skill 能力"是**用画布节点复现**的，不是调用 LibTV 技能系统。
- `libtv` 的 `custom` 节点类型 CLI 不支持读写；本项目只用 `image` / `video` 节点。
- 模型名锁定为 `Lib Image`（生图）与 `Seedance 2.0 VIP`（生视频，支持音画同步）；若你的账号无该 VIP 模型，请在 manifest 里换成可用模型。

## License

[MIT](./LICENSE)
