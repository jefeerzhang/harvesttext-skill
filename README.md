# HarvestText Skill（中文文本挖掘）

把 [HarvestText](https://github.com/blmoistawinde/HarvestText)（v0.8.2.1，无监督/弱监督中文文本挖掘库）封装成可复用的 Claude Code 技能。独立 git 项目，可版本管理、可作为 plugin 安装。

## 能力

| 命令 | 作用 |
|---|---|
| `clean` | 文本清洗（URL / email / 微博@ / HTML / 繁体→简体） |
| `sent` | 分句 |
| `seg` | 分词（可选词性标注） |
| `entities` | 实体链接（别名归一，拼音/单字容错） |
| `sentiment` | 情感分析（种子词建词典 + 逐句打分） |
| `keywords` | 关键词抽取（jieba_tfidf / textrank） |
| `summary` | TextRank 摘要 |
| `discover` | 新词发现 |
| `graph` | 实体共现网络 |
| `paragraphs` | TextTiling 自动分段 |
| `demo` | 内置示例全流程验证 |

输入：`--text "单条"` / `--file <txt|csv|json>` / stdin；输出：UTF-8 JSON。
内置资源：清华情感词典（默认种子）、百度停用词、清华领域词典（`--domain-types`）。

## 环境要求

- Python ≥ 3.9（开发环境 3.11.15）
- 依赖仅 `harvesttext` 一个（自带 jieba/networkx/pandas/scikit-learn 等）

> 注意：命名实体识别 / 依存句法 / 三元组抽取依赖 pyhanlp（Python ≤ 3.8），本技能不封装。

## 安装

### 1. 创建环境

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1

# macOS / Linux / Git Bash
sh scripts/setup.sh
```

### 2. 验证

```powershell
.venv\Scripts\python scripts\ht.py demo
```

### 3. 作为 Claude Code 技能安装

把本项目目录链接/复制到用户技能目录，所有会话即可用：

```bash
# Windows（目录 junction，与源同步）
cmd //c mklink /J "C:\Users\jefee\.claude\skills\harvesttext" "C:\Users\jefee\Downloads\harvesttext-skill"
```

或作为 plugin：`/plugin marketplace add https://github.com/jefeerzhang/harvesttext-skill` 后安装。

## 使用示例

```bash
# 情感分析（默认清华词典种子）
.venv\Scripts\python scripts\ht.py sentiment --file reviews.csv --field 评论

# 关键词（textrank，带分数）
.venv\Scripts\python scripts\ht.py keywords --topk 10 --method textrank --with-score --file docs.txt --per-line

# 实体链接（配实体词典）
.venv\Scripts\python scripts\ht.py entities --entities ents.json --text "武球王又进球了"
```

## 测试

```bash
.venv\Scripts\python -m pytest tests/ -v
```

## 项目结构

```
├── .claude-plugin/      # plugin 清单（可发布）
├── scripts/
│   ├── ht.py            # 主 CLI（单文件，无第三方依赖以外依赖）
│   ├── setup.ps1        # Windows 安装
│   └── setup.sh         # POSIX 安装
├── tests/test_cli.py    # pytest 冒烟
├── SKILL.md             # 技能说明（Claude 读取）
└── requirements.txt
```

## License

MIT
