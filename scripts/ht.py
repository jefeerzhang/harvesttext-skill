#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ht.py — HarvestText 中文文本挖掘 CLI（技能封装入口）

用法：
    python ht.py <command> [options]

输入：
    --text "..."          单条文本
    --file <path>         txt（整篇为一文档，或 --per-line 按行）/ csv / json
    （未指定时读取 stdin，视为单文档）

输出：JSON 到 stdout（UTF-8），错误走 stderr，失败返回非零退出码。

命令：clean sent seg entities sentiment keywords summary discover graph paragraphs demo
"""
import argparse
import csv
import json
import sys


def ensure_utf8_io():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def import_harvesttext():
    """延迟导入，未安装时给出可操作提示。"""
    try:
        from harvesttext import HarvestText
        return HarvestText
    except ImportError:
        sys.stderr.write(
            "harvesttext 未安装。请先运行 setup：\n"
            "    powershell -ExecutionPolicy Bypass -File scripts/setup.ps1\n"
            "或: sh scripts/setup.sh\n"
        )
        sys.exit(2)


# ---------- 输入 ----------

def read_docs(args):
    """把输入规整为文档列表（list[str]）。"""
    if args.text is not None:
        return [args.text]
    if args.file:
        path = args.file
        if path.lower().endswith(".json"):
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                data = data.get(args.field, [])
                if isinstance(data, str):
                    data = [data]
            docs = []
            for item in data:
                if isinstance(item, str):
                    docs.append(item)
                elif isinstance(item, dict):
                    val = item.get(args.field)
                    if val is not None:
                        docs.append(str(val))
            return docs
        if path.lower().endswith(".csv"):
            docs = []
            with open(path, encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    val = row.get(args.field)
                    if val is not None:
                        docs.append(val)
            return docs
        # 默认按纯文本
        with open(path, encoding="utf-8-sig") as f:
            content = f.read()
        if args.per_line:
            return [line for line in content.splitlines() if line.strip()]
        return [content]
    # stdin
    text = sys.stdin.read()
    return [text] if text.strip() else []


# ---------- 工具 ----------

def make_ht(args):
    HT = import_harvesttext()
    ht = HT()
    if args.entities:
        with open(args.entities, encoding="utf-8") as f:
            spec = json.load(f)
        entity_mention_dict = {}
        entity_type_dict = {}
        for entity, val in spec.items():
            if isinstance(val, dict):
                entity_type_dict[entity] = val.get("type", "实体")
                entity_mention_dict[entity] = val.get("mentions", [entity])
            else:
                entity_type_dict[entity] = "实体"
                mentions = val if isinstance(val, list) else [val]
                entity_mention_dict[entity] = mentions or [entity]
        ht.add_entities(entity_mention_dict, entity_type_dict)
    if args.domain_types:
        from harvesttext.resources import get_qh_typed_words
        typed = get_qh_typed_words()
        chosen = {t: w for t, w in typed.items() if t in args.domain_types}
        ht.add_typed_words(chosen)
    return ht


def stopwords():
    from harvesttext.resources import get_baidu_stopwords
    return get_baidu_stopwords()


def default_sent_seeds():
    from harvesttext.resources import get_qh_sent_dict
    sdict = get_qh_sent_dict()
    return list(sdict.get("pos", [])), list(sdict.get("neg", []))


# ---------- 命令 ----------

def cmd_clean(args):
    ht = make_ht(args)
    docs = read_docs(args)
    cleaned = [
        ht.clean_text(
            d,
            remove_url=not args.no_url,
            email=not args.no_email,
            weibo_at=not args.no_at,
            t2s=args.t2s,
        )
        for d in docs
    ]
    return {"docs": cleaned}


def cmd_sent(args):
    ht = make_ht(args)
    docs = read_docs(args)
    out = [{"sentences": ht.cut_sentences(d)} for d in docs]
    return {"docs": out}


def cmd_seg(args):
    ht = make_ht(args)
    docs = read_docs(args)
    sw = stopwords()
    out = []
    for d in docs:
        if args.pos:
            out.append({"tokens": [[w, f] for w, f in ht.posseg(d, stopwords=sw)]})
        else:
            out.append({"tokens": ht.seg(d, stopwords=sw)})
    return {"docs": out}


def cmd_entities(args):
    ht = make_ht(args)
    docs = read_docs(args)
    out = []
    for d in docs:
        links = []
        for span, (entity, etype) in ht.entity_linking(
            d,
            pinyin_tolerance=args.pinyin or None,
            char_tolerance=args.char or None,
        ):
            links.append({"span": span, "entity": entity, "type": etype})
        out.append({"entities": links})
    return {"docs": out}


def cmd_sentiment(args):
    ht = make_ht(args)
    docs = read_docs(args)
    sents = [s for d in docs for s in ht.cut_sentences(d)]
    if not sents:
        return {"docs": [], "sent_dict": {}}
    pos_seeds = args.pos_seeds or default_sent_seeds()[0]
    neg_seeds = args.neg_seeds or default_sent_seeds()[1]
    sent_dict = ht.build_sent_dict(
        sents,
        min_times=args.min_times,
        scale=args.scale,
        pos_seeds=pos_seeds,
        neg_seeds=neg_seeds,
    )
    # 只输出情感绝对值最大的前 N 个词，避免刷屏
    ranked = sorted(
        ((w, float(s)) for w, s in sent_dict.items() if abs(s) != float("inf")),
        key=lambda kv: -abs(kv[1]),
    )[: args.top_words]
    out_docs = []
    for d in docs:
        scored = []
        for s in ht.cut_sentences(d):
            try:
                score = ht.analyse_sent(s)
            except Exception:
                score = None
            scored.append({"text": s, "score": score})
        out_docs.append({"sentences": scored})
    return {"sent_dict": dict(ranked), "docs": out_docs}


def cmd_keywords(args):
    ht = make_ht(args)
    docs = read_docs(args)
    out = []
    for d in docs:
        kw = ht.extract_keywords(
            d,
            topK=args.topk,
            with_score=args.with_score,
            method=args.method,
        )
        if args.with_score:
            out.append({"keywords": [{"word": w, "score": s} for w, s in kw]})
        else:
            out.append({"keywords": kw})
    return {"docs": out}


def cmd_summary(args):
    ht = make_ht(args)
    docs = read_docs(args)
    sw = stopwords()
    out = []
    for d in docs:
        sents = ht.cut_sentences(d)
        summ = ht.get_summary(
            sents,
            topK=args.topk,
            stopwords=sw,
            avoid_repeat=args.avoid_repeat,
            with_importance=False,
        )
        out.append({"summary": summ})
    return {"docs": out}


def cmd_discover(args):
    ht = make_ht(args)
    docs = read_docs(args)
    out = []
    # auto_param=True 时库会重算阈值，此时手动参数一律不传；manual 时只传用户给的非空参数
    kwargs = {"auto_param": not args.manual, "max_word_len": args.max_word_len}
    if args.manual:
        for key in ("min_freq", "min_entropy", "min_aggregation"):
            val = getattr(args, key)
            if val is not None:
                kwargs[key] = val
    for d in docs:
        info = ht.word_discover(d, **kwargs)
        words = []
        for word, row in info.iterrows():
            rec = {"word": word}
            for col in ("freq", "left_ent", "right_ent", "agg", "score"):
                if col in info.columns:
                    val = row[col]
                    rec[col] = round(float(val), 4) if val is not None else None
            words.append(rec)
        out.append({"new_words": words})
    return {"docs": out}


def cmd_graph(args):
    ht = make_ht(args)
    docs = read_docs(args)
    used_types = [t.strip() for t in args.types.split(",") if t.strip()] if args.types else []
    G = ht.build_entity_graph(docs, min_freq=args.min_freq, used_types=used_types)
    edges = []
    for u, v, data in G.edges(data=True):
        edges.append({"source": u, "target": v, "weight": data.get("weight", 1)})
    return {"nodes": sorted(G.nodes()), "edges": edges}


def cmd_paragraphs(args):
    ht = make_ht(args)
    docs = read_docs(args)
    out = []
    for d in docs:
        paras = ht.cut_paragraphs(d, num_paras=args.num_paras)
        out.append({"paragraphs": paras})
    return {"docs": out}


def cmd_demo(args):
    """内置示例：跑通清洗→分句→分词→情感→关键词，验证安装。"""
    ht = make_ht(args)
    sample = (
        "上港的武磊和恒大的郜林，谁是中国最好的前锋？那当然是武磊武球王了，"
        "他是射手榜第一，原来是弱点的单刀也有了进步。这个赛季武磊状态火热！"
    )
    entity_mention_dict = {
        "武磊": ["武磊", "武球王"],
        "郜林": ["郜林"],
        "上海上港": ["上港"],
        "广州恒大": ["恒大"],
    }
    entity_type_dict = {
        "武磊": "球员",
        "郜林": "球员",
        "上海上港": "球队",
        "广州恒大": "球队",
    }
    ht.add_entities(entity_mention_dict, entity_type_dict)
    result = {
        "clean": ht.clean_text(sample),
        "sentences": ht.cut_sentences(sample),
        "tokens": ht.seg(sample),
        "entities": [
            {"span": span, "entity": e, "type": t}
            for span, (e, t) in ht.entity_linking(sample)
        ],
        "keywords": ht.extract_keywords(sample, topK=5),
        "summary": ht.get_summary(ht.cut_sentences(sample), topK=1),
    }
    return result


# ---------- 入口 ----------

def build_parser():
    p = argparse.ArgumentParser(prog="ht", description="HarvestText 中文文本挖掘 CLI")
    sub = p.add_subparsers(dest="command", required=True)

    def add_input(sp, extra=None):
        sp.add_argument("--text", help="单条文本")
        sp.add_argument("--file", help="输入文件（txt/csv/json）")
        sp.add_argument("--field", default="text", help="csv/json 文本字段名（默认 text）")
        sp.add_argument("--per-line", action="store_true", help="txt 按行切分为多文档")
        sp.add_argument("--entities", help="实体词典 json：{实体: [别名...]} 或 {实体: {type, mentions}}")
        sp.add_argument("--domain-types", help="加载清华领域词典的指定类型，逗号分隔（如 IT,财经,法律）")
        if extra:
            extra(sp)

    sp = sub.add_parser("clean", help="文本清洗")
    add_input(sp, lambda s: (
        s.add_argument("--no-url", action="store_true", help="保留 URL"),
        s.add_argument("--no-email", action="store_true", help="保留 email"),
        s.add_argument("--no-at", action="store_true", help="保留微博 @"),
        s.add_argument("--t2s", action="store_true", help="繁体转简体"),
    ))

    sp = sub.add_parser("sent", help="分句")
    add_input(sp)

    sp = sub.add_parser("seg", help="分词")
    add_input(sp, lambda s: s.add_argument("--pos", action="store_true", help="输出词性标注"))

    sp = sub.add_parser("entities", help="实体链接（需 --entities 词典）")
    add_input(sp, lambda s: (
        s.add_argument("--pinyin", type=int, default=0, help="拼音容错"),
        s.add_argument("--char", type=int, default=0, help="单字容错"),
    ))

    sp = sub.add_parser("sentiment", help="情感分析")
    add_input(sp, lambda s: (
        s.add_argument("--pos-seeds", nargs="+", default=None, help="褒义种子词"),
        s.add_argument("--neg-seeds", nargs="+", default=None, help="贬义种子词"),
        s.add_argument("--min-times", type=int, default=1, help="词最小出现次数（默认 1，大语料可设 5+）"),
        s.add_argument("--scale", choices=["None", "0-1", "+-1"], default="None", help="情感值缩放"),
        s.add_argument("--top-words", type=int, default=200, help="sent_dict 输出词数上限"),
    ))

    sp = sub.add_parser("keywords", help="关键词抽取")
    add_input(sp, lambda s: (
        s.add_argument("--topk", type=int, default=10),
        s.add_argument("--method", choices=["jieba_tfidf", "textrank"], default="jieba_tfidf"),
        s.add_argument("--with-score", action="store_true"),
    ))

    sp = sub.add_parser("summary", help="TextRank 摘要")
    add_input(sp, lambda s: (
        s.add_argument("--topk", type=int, default=3),
        s.add_argument("--avoid-repeat", action="store_true"),
    ))

    sp = sub.add_parser("discover", help="新词发现")
    add_input(sp, lambda s: (
        s.add_argument("--manual", action="store_true", help="手动参数（不自动调参）"),
        s.add_argument("--max-word-len", type=int, default=6),
        s.add_argument("--min-freq", type=float, default=None),
        s.add_argument("--min-entropy", type=float, default=None),
        s.add_argument("--min-aggregation", type=float, default=None),
    ))

    sp = sub.add_parser("graph", help="实体共现网络")
    add_input(sp, lambda s: (
        s.add_argument("--min-freq", type=int, default=0),
        s.add_argument("--types", default=None, help="限定实体类型，逗号分隔"),
    ))

    sp = sub.add_parser("paragraphs", help="自动分段")
    add_input(sp, lambda s: s.add_argument("--num-paras", type=int, default=None))

    sp = sub.add_parser("demo", help="内置示例验证")
    add_input(sp)

    return p


def main():
    ensure_utf8_io()
    parser = build_parser()
    args = parser.parse_args()
    try:
        handler = globals()["cmd_" + args.command]
        result = handler(args)
    except BrokenPipeError:
        sys.stderr.close()
        sys.exit(0)
    except Exception as e:
        sys.stderr.write("错误: %s\n" % e)
        sys.exit(1)
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
