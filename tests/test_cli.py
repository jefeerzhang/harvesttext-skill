# -*- coding: utf-8 -*-
"""ht.py CLI 冒烟测试：每个命令返回合法 JSON，且关键字段非空。"""
import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HT = os.path.join(ROOT, "scripts", "ht.py")


def venv_python():
    if sys.platform == "win32":
        return os.path.join(ROOT, ".venv", "Scripts", "python.exe")
    return os.path.join(ROOT, ".venv", "bin", "python")


PY = venv_python()
VENV_READY = os.path.exists(PY)

pytestmark = pytest.mark.skipif(
    not VENV_READY, reason=".venv 未安装，先运行 scripts/setup.ps1 或 setup.sh"
)

SAMPLE = "上港的武磊和恒大的郜林，谁是中国最好的前锋？那当然是武磊武球王了，他是射手榜第一。"


def run(cmd, *args, text=None):
    argv = [PY, HT, cmd]
    argv.extend(args)
    if text is not None:
        argv.extend(["--text", text])
    proc = subprocess.run(
        argv, capture_output=True, text=True, encoding="utf-8", timeout=180
    )
    assert proc.returncode == 0, f"{cmd} 失败: {proc.stderr}"
    return json.loads(proc.stdout)


def test_demo():
    out = run("demo")
    assert out["tokens"]
    assert out["sentences"]
    assert out["keywords"]


def test_clean():
    out = run("clean", text="我的邮箱是abc@demo.com，欢迎联系 http://t.cn/x")
    assert "abc@demo.com" not in out["docs"][0]
    assert "http" not in out["docs"][0]


def test_sent():
    out = run("sent", text="第一句。第二句！第三句")
    assert len(out["docs"][0]["sentences"]) >= 3


def test_seg():
    out = run("seg", text=SAMPLE)
    assert isinstance(out["docs"][0]["tokens"], list)
    out_pos = run("seg", "--pos", text=SAMPLE)
    assert out_pos["docs"][0]["tokens"][0] and len(out_pos["docs"][0]["tokens"][0]) == 2


def test_sentiment():
    out = run("sentiment", "--pos-seeds", "第一", "--neg-seeds", "不行", text=SAMPLE)
    assert "sent_dict" in out and "docs" in out


def test_keywords():
    out = run("keywords", "--topk", "3", text=SAMPLE)
    assert len(out["docs"][0]["keywords"]) >= 1
    out_sc = run("keywords", "--topk", "3", "--with-score", text=SAMPLE)
    assert "score" in out_sc["docs"][0]["keywords"][0]


def test_summary():
    out = run("summary", "--topk", "2", text=SAMPLE + "武磊状态火热，进球如麻。")
    assert len(out["docs"][0]["summary"]) >= 1


def test_discover():
    out = run("discover", text="喜宝喜宝喜宝，喜宝真好看，我来看喜宝。")
    words = out["docs"][0]["new_words"]
    assert any("喜宝" in w["word"] for w in words)


def test_entities(tmp_path):
    spec = tmp_path / "ents.json"
    spec.write_text(
        json.dumps({"武磊": ["武磊", "武球王"], "郜林": ["郜林"]}),
        encoding="utf-8",
    )
    out = run("entities", "--entities", str(spec), text=SAMPLE)
    ents = out["docs"][0]["entities"]
    assert any(e["entity"] == "武磊" for e in ents)


def test_paragraphs():
    text = "第一段内容。第二段内容。第三段内容。"
    out = run("paragraphs", "--num-paras", "3", text=text)
    assert len(out["docs"][0]["paragraphs"]) >= 1


def test_graph(tmp_path):
    spec = tmp_path / "ents.json"
    spec.write_text(
        json.dumps({"武磊": ["武磊"], "郜林": ["郜林"]}),
        encoding="utf-8",
    )
    out = run(
        "graph",
        "--entities",
        str(spec),
        text="武磊和郜林是队友，武磊和郜林都是前锋。",
    )
    assert "edges" in out and "nodes" in out
