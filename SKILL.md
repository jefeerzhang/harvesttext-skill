---
name: harvesttext
description: 中文文本挖掘（封装 HarvestText）：清洗、分句分词、实体链接、情感分析、关键词/摘要、新词发现、自动分段。适用于中文语料（评论、舆情、问卷开放题、文献摘要）的无监督/弱监督分析，无需标注数据。用户要分析/挖掘/清洗/统计中文文本时使用。
---

# HarvestText 中文文本挖掘

对用户提供的中文文本（单条或语料文件）做无监督文本挖掘。全部通过 `scripts/ht.py` CLI 调用。

## 首次使用（自检）

1. 检查 `<SKILL 所在目录>/.venv` 是否存在（Windows 看 `Scripts\python.exe`，其他看 `bin/python`）。
2. 不存在 → 先跑安装：
   - Windows：`powershell -ExecutionPolicy Bypass -File scripts/setup.ps1`
   - macOS/Linux/Git Bash：`sh scripts/setup.sh`
3. 跑 `python scripts/ht.py demo` 验证，返回 JSON 即就绪。

> 运行命令统一用项目 venv 的 python：Windows 为 `.venv\Scripts\python`，其他为 `.venv/bin/python`。

## 命令速查

统一约定：
- 输入：`--text "单条"` / `--file <txt|csv|json>` / stdin（默认）。
- `--file` 细节：json 接受字符串列表或字典列表（`--field` 指定文本字段，默认 `text`）；csv 用 `--field` 列；txt 默认整篇为一文档，`--per-line` 按行切分。
- 输出：UTF-8 JSON 到 stdout。中文可直接读；词性/情感等结构字段详见下表。

| 命令 | 作用 | 关键参数 |
|---|---|---|
| `clean` | 清洗（URL/email/@/HTML/繁→简） | `--t2s` 繁体转简；`--no-url --no-email --no-at` 保留原样 |
| `sent` | 分句 | — |
| `seg` | 分词 | `--pos` 追加词性标注（`[词,词性]` 对） |
| `entities` | 实体链接（别名→标准名归一） | 必带 `--entities <json>`；`--pinyin N`/`--char N` 容错 |
| `sentiment` | 情感：种子词建词典+逐句打分 | `--pos-seeds 好 --neg-seeds 差`；`--scale 0-1\|+-1`；不传种子用清华词典默认 |
| `keywords` | 关键词抽取 | `--topk`；`--method jieba_tfidf\|textrank`；`--with-score` |
| `summary` | TextRank 摘要 | `--topk`；`--avoid-repeat` |
| `discover` | 新词发现 | `--manual` 手动调参（`--min-freq/--min-entropy/--min-aggregation`） |
| `graph` | 实体共现网络（输出节点+边） | 必带 `--entities`；`--min-freq`；`--types 球员,球队` 限类型 |
| `paragraphs` | TextTiling 自动分段 | `--num-paras N` |
| `demo` | 内置示例全流程，验证安装 | — |

## 实体词典格式（--entities）

JSON，两种写法任选：
```json
{
  "武磊": ["武磊", "武球王"],
  "郜林": {"type": "球员", "mentions": ["郜林", "郜飞机"]}
}
```
`entities` / `graph` 命令前先让用户确认或直接提供该词典；可用 `discover` 发现的新词辅助补词典。

## 领域词典

`--domain-types IT,财经,法律,饮食,动物,医药,历史人名,地名,成语,食物` 可加载清华 THUOCL 领域词典增强分词。

## 限制（v1）

- **命名实体识别 / 依存句法 / 三元组抽取不可用**：依赖 pyhanlp（要求 Python ≤ 3.8），本环境 3.11。需要时用 `entities`（词典法）替代 NER。
- 英语支持有限，不封装。
- 无监督方法效果依赖词典/语料质量；冷启动用内置清华情感词典 + 百度停用词。

## 典型流程示例

用户给一段评论文本/语料文件时：
1. `clean`（可选 `--t2s`）去噪
2. `seg` 或 `sent` 看结构
3. 有已知实体 → `entities`（配 `--entities`）
4. `sentiment` 打分 → `keywords`/`summary` 提炼 → 需要关系时 `graph`
