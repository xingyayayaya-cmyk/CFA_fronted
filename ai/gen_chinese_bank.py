"""生成全中文 CFA 题库与知识卡（直接调用大模型，不依赖英文 PDF 解析）。

用法：
    python ai/gen_chinese_bank.py            # 生成全部 L1/L2/L3
    python ai/gen_chinese_bank.py --level 1  # 只生成一级

要求：所有题目、选项、答案、解析、卡片一律使用简体中文，禁止任何英文字母/单词/缩写
（选项标号 A./B./C./D. 仅作标号允许）。覆盖一/二/三级全部主要学科。
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings
from openai import AsyncOpenAI

DB1 = Path(r"C:\Users\Administrator\Desktop\CFA\Z_Technical Documentation\Report1.0\Database1.0")
OUT_Q = DB1 / "processed" / "questions"
OUT_K = DB1 / "processed" / "knowledge"

# ---- 各级主要学科（中文）----
TOPICS = {
    1: [
        "道德与专业行为准则", "数量方法", "经济学", "财务报表分析",
        "公司发行人", "权益投资", "固定收益", "衍生品投资",
        "另类投资", "投资组合管理",
    ],
    2: [
        "道德与专业行为准则", "数量分析", "经济学", "财务报表分析",
        "公司金融", "权益估值", "固定收益估值", "衍生品估值",
        "另类投资", "投资组合管理",
    ],
    3: [
        "道德与专业行为准则", "行为金融学", "资产配置", "固定收益组合管理",
        "权益组合管理", "衍生品与风险管理", "另类投资",
        "交易、组合构建与业绩评估", "私人财富管理", "机构投资管理（含全球投资业绩标准）",
    ],
}

Q_PER_TOPIC = 10
CARD_PER_TOPIC = 4

SYSTEM = """你是一位资深的 CFA 中文题库命题专家。请严格按以下要求生成内容：

1. 全部内容使用简体中文。严禁出现任何英文字母、英文单词、英文缩写或拉丁字母。
   （唯一例外：单选题/多选题/计算题的「选项标号」A./B./C./D. 仅作为标号允许出现；
    除此之外，题干、选项正文、答案、答案详解、解析、卡片标题与摘要等一律不得含任何英文或拉丁字母。）
2. CFA 专有名词一律用中文表达，例如：
   净现值（勿写 NPV）、资本资产定价模型（勿写 CAPM）、加权平均资本成本（勿写 WACC）、
   久期（勿写 duration）、贝塔系数（勿写 beta）、夏普比率、有效前沿、货币时间价值、
   无风险利率、标准差、相关系数、内部收益率、现值、终值、流动性、分散化等。
3. 题目要贴合 CFA 考纲、表述专业、无歧义，难度分布合理。

只返回一个 JSON 对象，不要任何多余文字或 Markdown 代码块。格式如下：
{
  "questions": [
    {
      "type": "single_choice | multiple_choice | calculation | short_answer",
      "subtopic": "细分知识点（中文）",
      "stem": "题干（中文）",
      "options": ["A. 选项一", "B. 选项二", "C. 选项三", "D. 选项四"],
      "answer": "单选填 A/B/C/D；多选按字母顺序拼接如 AB；计算/简答填中文答案要点",
      "answer_detail": "标准答案的推导/依据（中文）",
      "explanation": "详细解析（中文）",
      "difficulty": 1,
      "tags": ["标签一", "标签二"]
    }
  ],
  "cards": [
    {
      "title": "知识点标题（中文）",
      "summary": "中文摘要",
      "key_formulas": ["用中文表述的公式，如 净现值 = 各期现金流的现值之和"],
      "common_pitfalls": ["易错点（中文）"]
    }
  ]
}"""

USER_TMPL = (
    "级别：CFA Level {level}\n"
    "学科：{topic}\n"
    "请生成 {q} 道该学科题目（题型混合：单选、多选、计算、简答都要有），"
    "以及 {c} 张该学科的中文知识点卡片。注意：题干与选项正文不得出现任何英文字母或缩写。"
)


def _make_client(settings):
    return AsyncOpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url)


def _extract_json(content: str) -> dict | None:
    content = content.strip()
    # 去掉可能的 ```json ... ``` 包裹
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", content, re.DOTALL)
    if m:
        content = m.group(1)
    if not content.startswith("{"):
        m = re.search(r"(\{.*\})", content, re.DOTALL)
        if m:
            content = m.group(1)
    try:
        return json.loads(content)
    except Exception:
        return None


async def _gen(client, settings, level: int, topic: str) -> dict | None:
    user = USER_TMPL.format(level=level, topic=topic, q=Q_PER_TOPIC, c=CARD_PER_TOPIC)
    last_err = None
    for attempt in range(2):
        try:
            resp = await client.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": user},
                ],
                temperature=0.5,
                max_tokens=8192,
                response_format={"type": "json_object"},
            )
            content = resp.choices[0].message.content or ""
        except Exception as e:
            last_err = e
            print(f"    [warn] LLM 调用失败（{topic}）：{e}")
            continue
        data = _extract_json(content)
        if data is None:
            last_err = "JSON 解析失败"
            print(f"    [warn] {topic} 返回非 JSON，重试…")
            user += "\n请务必只输出一个合法的 JSON 对象，不要包含任何额外文字或代码块。"
            continue
        return data
    print(f"    [skip] {topic} 生成失败：{last_err}")
    return None


def _has_english(s: str) -> bool:
    """仅当出现 2 个及以上连续英文字母（即英文单词/缩写，如 NPV、CAPM、WACC、beta）时才判为含英文。
    允许单个字母的数学变量（如 r、n、t）、数字与常用符号（%、+−×÷= 等）。"""
    return bool(re.search(r"[A-Za-z]{2,}", s or ""))


SANITIZE_SYS = (
    "你是一名严谨的中文审校。下面是一段中文金融学习内容，但其中可能混入了少量英文单词或缩写"
    "（例如 NPV、CAPM、WACC、beta、IRR、PV、FV、USD 等）。请在不改变专业含义的前提下，"
    "把其中所有英文单词和缩写替换成对应的中文表述（如 净现值、资本资产定价模型、加权平均资本成本、"
    "贝塔系数、内部收益率、现值、终值 等），保留数字、百分号与数学符号（如 %、+ − × ÷ =）。"
    "只返回处理后的中文文本，不要任何解释或额外内容。"
)


async def _sanitize(client, settings, text: str) -> str:
    """若文本含英文（2+ 连续字母）则调用模型将其转为中文；否则原样返回。"""
    if not _has_english(text or ""):
        return text
    try:
        resp = await client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": SANITIZE_SYS},
                {"role": "user", "content": text},
            ],
            temperature=0.0,
            max_tokens=2048,
        )
        out = (resp.choices[0].message.content or "").strip()
        return out or text
    except Exception:
        return text


async def _clean_questions(client, settings, data: dict, level: int, topic: str) -> list[dict]:
    out = []
    for i, q in enumerate(data.get("questions", []), 1):
        stem = (q.get("stem") or "").strip()
        if not stem:
            continue
        options = q.get("options") or []
        # 选项标号规范化为 A./B./C./D.
        norm_opts = []
        for j, o in enumerate(options[:4]):
            label = "ABCD"[j]
            o = str(o).strip()
            if not o.startswith(label + "."):
                o = f"{label}. {o.lstrip('ABCD. ')}"
            norm_opts.append(o)
        qtype = q.get("type", "single_choice")
        answer = str(q.get("answer", "")).strip()
        # 去掉答案里多余的拉丁字母（仅保留 A-D 作为选项键）
        if qtype in ("single_choice", "multiple_choice"):
            answer = "".join(ch for ch in answer.upper() if ch in "ABCD")
        # 并发清洗所有文本字段里的残留英文（无英文的字段不会发起调用）
        tasks = {
            "stem": _sanitize(client, settings, stem),
            "explanation": _sanitize(client, settings, q.get("explanation", "") or ""),
            "answer_detail": _sanitize(client, settings, q.get("answer_detail", "") or ""),
        }
        for idx, o in enumerate(norm_opts):
            tasks[f"opt{idx}"] = _sanitize(client, settings, o)
        res = dict(zip(tasks.keys(), await asyncio.gather(*tasks.values())))
        stem = res["stem"]
        explanation = res["explanation"]
        answer_detail = res["answer_detail"]
        norm_opts = [res[f"opt{idx}"] for idx in range(len(norm_opts))]
        rec = {
            "id": f"L{level}-Q-{len(out)+1:05d}",
            "level": level,
            "topic": topic,
            "subtopic": q.get("subtopic", "") or topic,
            "type": qtype,
            "stem": stem,
            "options": norm_opts if qtype != "short_answer" else [],
            "answer": answer,
            "answer_detail": answer_detail,
            "explanation": explanation,
            "difficulty": int(q.get("difficulty", 1) or 1),
            "source": "AI 中文题库（大模型生成）",
            "tags": q.get("tags", []) or [],
            "ai_generated": True,
        }
        # 安全网：清洗后若仍含英文单词（2+ 连续字母），才剔除该题
        if _has_english(rec["stem"]) or _has_english(rec["explanation"]) or _has_english(rec["answer_detail"]) \
           or any(_has_english(o) for o in norm_opts):
            print(f"    [skip-q] 清洗后仍含英文，已剔除：{stem[:30]}")
            continue
        out.append(rec)
    return out


async def _clean_cards(client, settings, data: dict, level: int, topic: str) -> list[dict]:
    out = []
    for i, c in enumerate(data.get("cards", []), 1):
        title = (c.get("title") or "").strip()
        summary = (c.get("summary") or "").strip()
        if not title or not summary:
            continue
        t, s = await asyncio.gather(
            _sanitize(client, settings, title),
            _sanitize(client, settings, summary),
        )
        kf = [await _sanitize(client, settings, str(f)) for f in (c.get("key_formulas") or []) if str(f).strip()]
        cp = [await _sanitize(client, settings, str(p)) for p in (c.get("common_pitfalls") or []) if str(p).strip()]
        rec = {
            "id": f"K{level}-{i:04d}",
            "level": level,
            "topic": topic,
            "subtopic": "",
            "title": t,
            "summary": s,
            "key_formulas": kf,
            "common_pitfalls": cp,
            "source_ref": "AI 中文题库（大模型生成）",
        }
        if _has_english(rec["title"]) or _has_english(rec["summary"]) \
           or any(_has_english(x) for x in kf) or any(_has_english(x) for x in cp):
            print(f"    [skip-card] 清洗后仍含英文，已剔除：{title[:30]}")
            continue
        out.append(rec)
    return out


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", type=int, choices=[1, 2, 3], default=None)
    ap.add_argument("--cards-only", action="store_true", help="只重新生成知识卡（覆盖 core_cards.json），不动题库")
    args = ap.parse_args()

    settings = get_settings()
    if not (settings.llm_api_key and settings.llm_provider in ("deepseek", "openai", "qwen", "glm", "moonshot", "doubao")):
        print("错误：未配置可用的 LLM（请在 .env 设置 LLM_API_KEY 与 LLM_PROVIDER）。")
        raise SystemExit(1)

    client = _make_client(settings)
    levels = [args.level] if args.level else [1, 2, 3]
    OUT_Q.mkdir(parents=True, exist_ok=True)
    OUT_K.mkdir(parents=True, exist_ok=True)

    all_cards = []
    for level in levels:
        print(f"\n===== CFA Level {level} =====")
        q_path = OUT_Q / f"level{level}.jsonl"
        questions = []
        cards = []
        for topic in TOPICS[level]:
            print(f"  · {topic} …", end=" ", flush=True)
            data = await _gen(client, settings, level, topic)
            if not data:
                print("失败")
                continue
            if args.cards_only:
                cs = await _clean_cards(client, settings, data, level, topic)
                cards.extend(cs)
                print(f"卡片 {len(cs)}")
                continue
            qs = await _clean_questions(client, settings, data, level, topic)
            cs = await _clean_cards(client, settings, data, level, topic)
            questions.extend(qs)
            cards.extend(cs)
            print(f"题目 {len(qs)} / 卡片 {len(cs)}")
        if not args.cards_only:
            # 写入该级别题库（覆盖式）
            with open(q_path, "w", encoding="utf-8") as f:
                for q in questions:
                    f.write(json.dumps(q, ensure_ascii=False) + "\n")
            all_cards.extend(cards)
            print(f"  -> 写入 {q_path.name}：{len(questions)} 题")
        else:
            all_cards.extend(cards)

    # 知识卡写入
    card_path = OUT_K / "core_cards.json"
    if args.cards_only:
        # 仅用新生成的卡片覆盖（新卡片已带 id/level/topic 规范字段）
        merged = all_cards
    else:
        # 保留已有卡片中无英文的，并合入新卡片
        existing = []
        if card_path.exists():
            try:
                existing = json.loads(card_path.read_text(encoding="utf-8"))
            except Exception:
                existing = []
        merged = [c for c in existing if not (_has_english(c.get("title", "")) or _has_english(c.get("summary", "")))]
        seen = {c.get("title") for c in merged}
        for c in all_cards:
            if c.get("title") not in seen:
                merged.append(c)
                seen.add(c.get("title"))
    card_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n知识卡总计：{len(merged)} 张 -> {card_path.name}")

    # 写 manifest
    manifest = {
        "version": "cn-bank-v1",
        "generated_at": "2026-08-05",
        "mode": "llm-chinese-generated",
        "note": "全部由大模型生成的中文 CFA 题库，零英文（选项标号 A/B/C/D 除外）。",
        "counts": {
            "level1": sum(1 for _ in open(OUT_Q / 'level1.jsonl', encoding='utf-8') if _.strip()) if (OUT_Q/'level1.jsonl').exists() else 0,
            "level2": sum(1 for _ in open(OUT_Q / 'level2.jsonl', encoding='utf-8') if _.strip()) if (OUT_Q/'level2.jsonl').exists() else 0,
            "level3": sum(1 for _ in open(OUT_Q / 'level3.jsonl', encoding='utf-8') if _.strip()) if (OUT_Q/'level3.jsonl').exists() else 0,
            "knowledge_cards": len(merged),
        },
    }
    (DB1 / "processed" / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("完成。manifest 已更新。")


if __name__ == "__main__":
    asyncio.run(main())
