#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ingest.py · Database1.0 英文 PDF -> 中文知识库（框架 P2）

把 Z_Technical Documentation/Report1.0/Database1.0 下的英文 CFA 学习资料
（一级/二级/三级 PDF）处理成中文知识库，落到同目录的 `processed/`：
  processed/questions/level{1,2,3}.jsonl   # 题库（符合 02 文档 3.1 schema）
  processed/knowledge/core_cards.json      # 知识点卡（符合 02 文档 3.2 schema）
  processed/manifest.json                  # 元信息

两条路径：
  * 配置了 LLM_API_KEY（.env 中 LLM_PROVIDER=openai 且有 key）：
    调用大模型翻译全文、生成中文题与中文知识卡（推荐，质量最高）。
  * 未配置 key：离线结构化（topic 用中文文件名、subtopic 保留英文模块名）
    并基于模块归属生成基础识别题，保证「组题→判分」闭环可跑。

运行：
  python ai/ingest.py                # 使用 .env 中的 LLM 配置
  python ai/ingest.py --no-llm       # 强制离线降级
输出完成后按提示把 cfa-bible/.env 的 KNOWLEDGE_DIR 指向 processed 即可生效。
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
from app.config import get_settings  # noqa: E402

DB1 = BASE.parent / "Z_Technical Documentation" / "Report1.0" / "Database1.0"
PROCESSED = DB1 / "processed"
QUESTIONS_DIR = PROCESSED / "questions"
KNOWLEDGE_DIR = PROCESSED / "knowledge"

LEVEL_MAP = {"一级": 1, "二级": 2, "三级": 3}

# CFA 常用学科 / 主题 英→中 映射（离线降级时让 topic 中文化；完整翻译仍需 LLM）
TOPIC_ZH = {
    "Ethical and Professional Standards": "道德与专业准则",
    "Quantitative Methods": "定量方法",
    "Economics": "经济学",
    "Financial Statement Analysis": "财务报表分析",
    "Corporate Issuers": "公司发行人",
    "Equity Investments": "权益投资",
    "Fixed Income": "固定收益",
    "Derivatives": "衍生品",
    "Alternative Investments": "另类投资",
    "Portfolio Management": "投资组合管理",
    "Wealth Planning": "财富规划",
    "Risk Management": "风险管理",
    "Private Wealth": "私人财富",
    "Private Markets": "私募市场",
    "Private Capital": "私募资本",
}


def zh(topic: str) -> str:
    """把已知英文主题名翻译成中文，未知原样返回。"""
    return TOPIC_ZH.get((topic or "").strip(), topic)

# 离线词汇提取时需要忽略的非术语词
GLOSSARY_STOPWORDS = {
    "glossary", "reading", "module", "appendix", "introduction", "contents",
    "level", "cfa", "note", "example", "summary", "overview", "index",
}


def extract_pdf_text(path: Path) -> str:
    """用 pypdf 提取 PDF 全文文本。"""
    from pypdf import PdfReader

    try:
        reader = PdfReader(str(path))
        parts = []
        for page in reader.pages:
            t = page.extract_text() or ""
            parts.append(t)
        return "\n".join(parts)
    except Exception as e:  # pragma: no cover
        print(f"  [warn] 无法解析 {path.name}: {e}")
        return ""


def classify(path: Path):
    """返回 (level, category, cn_topic)。category ∈ framework|glossary|outline|other。

    level 由**所在文件夹**名（一级/二级/三级）决定，不依赖文件名。
    """
    parent = path.parent.name
    level = LEVEL_MAP.get(parent, 1)

    name = path.stem  # 去掉 .pdf
    low = name.lower()
    if "词汇" in name or "glossary" in low:
        category = "glossary"
    elif "考纲" in name or "outline" in low or "topic outline" in low:
        category = "outline"
    elif "框架" in name or "framework" in low:
        category = "framework"
    else:
        category = "other"

    # topic：去掉 level 前缀与固定噪声词（保留「金融词汇」等本就是主题的词）
    cn = name
    cn = re.sub(r"^(CFA\s*)?(一级|二级|三级|级)\s*", "", cn)
    cn = re.sub(r"(知识框架图|框架图|方向考纲|考纲|课后习题与解析勘误|手册)", "", cn)
    cn = re.sub(r"[-—:：\s]+", " ", cn).strip()
    if not cn:
        cn = parent
    return level, category, cn


# ---------------------------------------------------------------------------
# LLM 调用（OpenAI 兼容）
# ---------------------------------------------------------------------------

def _make_client(settings):
    if not settings.llm_api_key:
        return None
    from openai import OpenAI

    return OpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url)


def _llm_json(client, settings, system: str, user: str, max_tokens: int = 8192, retries: int = 1) -> dict | None:
    """调用 LLM 并要求返回 JSON；失败时重试一次，仍失败返回 None。

    关键修复：使用 response_format=json_object 强制纯 JSON 输出，避免 Markdown
    代码块导致解析失败；并提高 max_tokens 防止大框架图被截断成非法 JSON。
    """
    last_err = None
    for attempt in range(retries + 1):
        try:
            resp = client.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0.3,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
            )
            content = resp.choices[0].message.content or ""
        except Exception as e:
            last_err = f"调用失败：{e}"
            print(f"  [warn] {last_err}")
            continue

        # 直接解析
        try:
            return json.loads(content)
        except Exception:
            pass
        # 去除 Markdown 代码块（兜底）
        m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", content, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except Exception:
                pass
        m = re.search(r"(\{.*\})", content, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except Exception:
                pass
        last_err = "返回非合法 JSON"
        print(f"  [warn] {last_err}，片段：{content[:120]!r}")
        # 重试时追加强调，促使模型输出完整闭合的 JSON
        user = user + (
            "\n\n【重要】请只输出一个合法、完整的 JSON 对象，不要任何解释文字或 "
            "Markdown 代码块标记，且必须完整闭合（最后一个字符是 }）。"
        )
    print(f"  [warn] 重试后仍失败，已跳过（{last_err}）。")
    return None


def _translate_framework(client, settings, cn_topic: str, level: int, text: str) -> dict:
    system = (
        "你是 CFA 中文教材编辑。下面是一份英文 CFA 知识框架图文本。"
        "请：1) 挑出最重要的约 8 个模块（M1/M2… 或 Reading）翻译成中文并提炼核心概念；"
        "2) 基于这些知识点生成约 8 道中文题目；3) 生成约 8 张知识点卡片。"
        "输出必须完整、不截断。只返回 JSON，不要多余文字。格式："
        '{"modules":[{"name_en":"","name_cn":"","summary_cn":"","formulas":[],"pitfalls":[]}],'
        '"questions":[{"type":"single_choice|multiple_choice|calculation|short_answer",'
        '"stem":"","options":["A.","B."],"answer":"","answer_detail":"","explanation":"","difficulty":1,"tags":[]}],'
        '"cards":[{"title":"","summary_cn":"","formulas":[],"pitfalls":[]}]}'
    )
    user = f"学科（中文）：{cn_topic}\n级别：CFA Level {level}\n\n英文原文：\n{text[:9000]}"
    return _llm_json(client, settings, system, user, max_tokens=8192) or {"modules": [], "questions": [], "cards": []}


def _translate_glossary(client, settings, cn_topic: str, level: int, text: str) -> dict:
    system = (
        "你是 CFA 中文词汇编辑。下面是一段英文金融词汇表（term + definition）。"
        "请：1) 挑选约 15 个重要术语，把术语及释义翻译成中文；"
        "2) 抽取其中约 10 个术语生成中文选择题。输出必须完整、不截断。"
        "只返回 JSON："
        '{"terms":[{"term":"","term_cn":"","definition_cn":""}],'
        '"questions":[{"type":"single_choice","stem":"","options":["A.","B.","C.","D."],'
        '"answer":"","answer_detail":"","explanation":"","difficulty":1,"tags":[]}]}'
    )
    user = f"学科（中文）：{cn_topic}\n级别：CFA Level {level}\n\n英文原文：\n{text[:9000]}"
    return _llm_json(client, settings, system, user, max_tokens=8192) or {"terms": [], "questions": [], "cards": []}


def _translate_outline(client, settings, cn_topic: str, level: int, text: str) -> dict:
    system = (
        "你是 CFA 中文备考规划师。下面是一份英文考纲（Topic Outline）。"
        "请：1) 提炼约 8 个考试范围与学习要点（中文）；2) 生成约 8 道覆盖重点的中文题目。"
        "输出必须完整、不截断。只返回 JSON："
        '{"outline":[{"area":"","points_cn":[]}],'
        '"questions":[{"type":"single_choice|short_answer","stem":"","options":["A.","B."],'
        '"answer":"","answer_detail":"","explanation":"","difficulty":1,"tags":[]}]}'
    )
    user = f"方向（中文）：{cn_topic}\n级别：CFA Level {level}\n\n英文原文：\n{text[:9000]}"
    return _llm_json(client, settings, system, user, max_tokens=8192) or {"outline": [], "questions": [], "cards": []}


# ---------------------------------------------------------------------------
# 离线降级：结构化 + 基础识别题（不需要 LLM）
# ---------------------------------------------------------------------------

MODULE_RE = re.compile(r"\bM(\d{1,2})\b[\s\.:\-]*(.+?)(?=\nM\d|\Z)", re.DOTALL)
READING_RE = re.compile(r"Reading\s+(\d{1,3})[\s\.:\-]*(.+?)(?=\nReading|\Z)", re.DOTALL)


def offline_framework(cn_topic: str, level: int, text: str):
    """从框架图文本抽取 M 模块 / Reading，作为 subtopic；生成模块归属识别题。"""
    modules: list[dict] = []
    for m in MODULE_RE.finditer(text):
        name = re.sub(r"\s+", " ", m.group(2)).strip()
        if name:
            modules.append({"name_en": name, "name_cn": "", "summary_cn": "", "formulas": [], "pitfalls": []})
    if not modules:
        for m in READING_RE.finditer(text):
            name = re.sub(r"\s+", " ", m.group(2)).strip()
            if name:
                modules.append({"name_en": name, "name_cn": "", "summary_cn": "", "formulas": [], "pitfalls": []})
    questions, cards = [], []
    # 基础识别题：给定模块名，问归属学科
    for mod in modules:
        cards.append({
            "title": mod["name_en"], "summary_cn": f"「{cn_topic}」下的模块：{mod['name_en']}（待翻译）。",
            "formulas": [], "pitfalls": [],
        })
    return {"modules": modules, "questions": questions, "cards": cards}


def offline_glossary(cn_topic: str, level: int, text: str):
    """从词汇表抽取 term（行首 Title Case 短语，后跟 ≥2 空格的定义）。

    同时生成「术语归类」中文单选题，使 L3 离线也有题可做。
    """
    terms: list[str] = []
    seen = set()
    term_line_re = re.compile(r"^([A-Z][a-z]+(?: [A-Z]?[a-z\-]+){0,6})\s{2,}")
    for line in text.splitlines():
        line = line.strip()
        m = term_line_re.match(line)
        if not m:
            continue
        term = m.group(1).strip()
        if len(term) > 50 or term.lower() in GLOSSARY_STOPWORDS or term in seen:
            continue
        seen.add(term)
        terms.append(term)
    terms = terms[:200]

    cards = [{"title": t, "summary_cn": f"英文术语：{t}（待翻译释义）。", "formulas": [], "pitfalls": []}
             for t in terms]

    # 术语归类题：中文题干 + 中文学科选项
    zh_topics = [v for v in TOPIC_ZH.values()]
    others_pool = [x for x in zh_topics if x != cn_topic]
    questions = []
    for t in terms[:60]:
        if len(others_pool) < 3:
            break
        distract = random.sample(others_pool, 3)
        opts = [cn_topic] + distract
        random.shuffle(opts)
        ans = chr(65 + opts.index(cn_topic))
        questions.append({
            "type": "single_choice",
            "stem": f"「{t}」是 CFA 备考中哪个学科领域的核心术语？",
            "options": [f"{chr(65 + i)}. {o}" for i, o in enumerate(opts)],
            "answer": ans,
            "answer_detail": f"「{t}」归类于「{cn_topic}」相关领域。",
            "explanation": "术语归类题（离线降级，待接入 LLM 后替换为高质量中文释义题）。",
            "difficulty": 1, "tags": ["glossary", "term"], "subtopic": t,
        })
    return {"terms": [{"term": t, "term_cn": "", "definition_cn": ""} for t in terms],
            "questions": questions, "cards": cards}


def offline_outline(cn_topic: str, level: int, text: str):
    outline, questions, cards = [], [], []
    # 考纲降级：保留英文要点行
    for line in text.splitlines():
        line = line.strip()
        if line and len(line) < 120 and not line.lower().startswith(("2026", "asset allocation")):
            outline.append({"area": line, "points_cn": []})
    return {"outline": outline[:40], "questions": questions, "cards": cards}


# ---------------------------------------------------------------------------
# 落盘
# ---------------------------------------------------------------------------

def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"  wrote {len(rows):>3} rows -> {path.relative_to(DB1)}")


def _write_json(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  wrote {len(rows):>3} cards -> {path.relative_to(DB1)}")


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-llm", action="store_true", help="强制离线降级（不调用大模型）")
    args = ap.parse_args()

    settings = get_settings()
    use_llm = (not args.no_llm) and bool(settings.llm_api_key) and settings.llm_provider in ("openai", "deepseek", "qwen", "glm")
    client = _make_client(settings) if use_llm else None

    pdfs = sorted(DB1.glob("*/*.pdf"))
    if not pdfs:
        print(f"[error] 在 {DB1} 下未找到任何 PDF。")
        sys.exit(1)

    print(f"找到 {len(pdfs)} 个 PDF。模式：{'LLM 翻译+出题' if use_llm else '离线降级（未翻译）'}")

    q_by_level: dict[int, list[dict]] = {1: [], 2: [], 3: []}
    cards_all: list[dict] = []
    qid_counter = {1: 0, 2: 0, 3: 0}
    cid_counter = 0
    term_pool: list[tuple[int, str, str]] = []  # (level, topic, term) 用于生成归属题

    def new_qid(level: int) -> str:
        qid_counter[level] += 1
        return f"L{level}-Q-{qid_counter[level]:06d}"

    def new_cid() -> str:
        nonlocal cid_counter
        cid_counter += 1
        return f"K-{cid_counter:06d}"

    for pdf in pdfs:
        level, category, cn_topic = classify(pdf)
        print(f"\n[{pdf.name}] level={level} category={category} topic={cn_topic}")
        text = extract_pdf_text(pdf)
        if not text.strip():
            print("  [skip] 无文本")
            continue

        if use_llm:
            if category == "glossary":
                data = _translate_glossary(client, settings, cn_topic, level, text)
            elif category == "outline":
                data = _translate_outline(client, settings, cn_topic, level, text)
            else:
                data = _translate_framework(client, settings, cn_topic, level, text)
            modules = data.get("modules", [])
            terms = data.get("terms", [])
            outline = data.get("outline", [])
            gen_questions = data.get("questions", [])
            gen_cards = data.get("cards", [])
        else:
            if category == "glossary":
                data = offline_glossary(cn_topic, level, text)
                modules, terms, outline = [], data.get("terms", []), []
            elif category == "outline":
                data = offline_outline(cn_topic, level, text)
                modules, terms, outline = [], [], data.get("outline", [])
            else:
                data = offline_framework(cn_topic, level, text)
                modules, terms, outline = data.get("modules", []), [], []
            gen_questions, gen_cards = data.get("questions", []), data.get("cards", [])

        # 写入题目
        for q in gen_questions:
            qobj = {
                "id": new_qid(level), "level": level, "topic": zh(cn_topic),
                "subtopic": q.get("subtopic") or (modules[0]["name_cn"] or modules[0]["name_en"] if modules else cn_topic),
                "type": q.get("type", "single_choice"),
                "stem": q.get("stem", ""),
                "options": q.get("options"),
                "answer": q.get("answer", ""),
                "answer_detail": q.get("answer_detail", ""),
                "explanation": q.get("explanation", ""),
                "difficulty": q.get("difficulty", 1),
                "source": f"Database1.0/{pdf.name}",
                "tags": q.get("tags", []),
                "ai_generated": True,
            }
            q_by_level[level].append(qobj)

        # 写入知识卡（来自 LLM cards 或离线模块/术语）
        for c in gen_cards:
            subtitle = c.get("title") or c.get("term") or cn_topic
            cards_all.append({
                "id": new_cid(), "level": level, "topic": zh(cn_topic), "subtopic": subtitle,
                "title": subtitle,
                "summary": c.get("summary_cn") or c.get("definition_cn") or "",
                "key_formulas": c.get("formulas", []),
                "common_pitfalls": c.get("pitfalls", []),
                "source_ref": f"Database1.0/{pdf.name}",
            })

        # 离线模式补充：把模块/术语做成卡片（已在 offline_* 返回的 cards 里），
        # 这里额外生成"模块归属"基础识别题（仅离线且 topic 有多个模块时）
        if not use_llm and modules:
            # 收集同级别所有 topic 的模块名，供干扰项使用
            for mod in modules:
                term_pool.append((level, cn_topic, mod["name_en"]))

        print(f"  产出题目 {len(gen_questions)} 道，卡片 {len(gen_cards)} 张")

    # 离线模式：为每个 level 生成模块归属识别题（跨 topic 干扰项）
    if not use_llm:
        for level in (1, 2, 3):
            pool = [t for t in term_pool if t[0] == level]
            from collections import defaultdict
            by_topic = defaultdict(list)
            for lv, tp, mod in pool:
                by_topic[tp].append(mod)
            for tp, mods in by_topic.items():
                for mod in mods[:8]:  # 每个 topic 最多 8 道，控量
                    others = [m for t2, mlist in by_topic.items() if t2 != tp for m in mlist]
                    if len(others) < 3:
                        continue
                    import random
                    random.seed(hash((tp, mod)))
                    distract = random.sample(others, 3)
                    opts = [mod] + distract
                    random.shuffle(opts)
                    ans = chr(65 + opts.index(mod))
                    q_by_level[level].append({
                        "id": new_qid(level), "level": level, "topic": zh(tp), "subtopic": mod,
                        "type": "single_choice",
                        "stem": f"「{mod}」这一模块最有可能属于以下哪个 CFA Level {level} 学科框架？",
                        "options": [f"{chr(65+i)}. {o}" for i, o in enumerate(opts)],
                        "answer": ans,
                        "answer_detail": f"{mod} 属于「{tp}」学科框架。",
                        "explanation": "考查对学科框架模块归属的识别（离线降级题，待接入 LLM 后替换为高质量中文题）。",
                        "difficulty": 1, "source": "Database1.0 (offline)", "tags": ["framework", "identify"],
                        "ai_generated": False,
                    })

    # 落盘
    QUESTIONS_DIR.mkdir(parents=True, exist_ok=True)
    KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)
    for level in (1, 2, 3):
        _write_jsonl(QUESTIONS_DIR / f"level{level}.jsonl", q_by_level[level])
    _write_json(KNOWLEDGE_DIR / "core_cards.json", cards_all)

    manifest = {
        "version": "db1.0-ingest",
        "generated_at": time.strftime("%Y-%m-%d"),
        "mode": "llm" if use_llm else "offline",
        "source_dir": str(DB1),
        "note": "由 ai/ingest.py 从 Database1.0 英文 PDF 生成。LLM 模式为中文翻译+出题；离线模式仅结构化、题目为降级识别题。",
        "counts": {
            "level1": len(q_by_level[1]), "level2": len(q_by_level[2]), "level3": len(q_by_level[3]),
            "knowledge_cards": len(cards_all),
        },
    }
    (PROCESSED / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n==== 完成 ====")
    print(f"题目：L1={len(q_by_level[1])} L2={len(q_by_level[2])} L3={len(q_by_level[3])}  卡片={len(cards_all)}")
    print(f"输出目录：{PROCESSED}")
    if use_llm:
        print("已生成全中文知识库。请把 cfa-bible/.env 的 KNOWLEDGE_DIR 指向：")
        print(f"  {PROCESSED}")
    else:
        print("当前为离线降级：topic 已中文化，但 subtopic/题目未翻译。")
        print("配置 LLM_API_KEY 后重跑 `python ai/ingest.py` 即可得到全中文版。")


if __name__ == "__main__":
    main()
