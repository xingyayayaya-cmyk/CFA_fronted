"""Prompt 模板（框架 04 · 4.2 判分 Prompt 模板）。"""
from __future__ import annotations


SYSTEM_GRADER = (
    "你是一位严谨的 CFA 考官，熟悉 CFA 一级/二级/三级考纲与约考口径。"
    "请依据题目、标准答案与考生作答，给出可解释的判分结果与改进建议。"
    "始终以 JSON 输出，不要输出多余文字。"
)


def grade_short_answer_prompt(level: int, q: dict, user_answer: str, max_score: int) -> str:
    """主观/简答判分 Prompt（框架 04 模板）。"""
    return f"""请依据以下信息对【主观/简答】题判分。

[考生级别] {level}
[题目] {q.get('stem', '')}
[标准答案] {q.get('answer', '')}
[参考答案解析] {q.get('answer_detail', '') or q.get('explanation', '')}
[考生作答] {user_answer}

评分规则(Rubric):
1. 完全正确 → 给满分（{max_score}），并说明关键得分点。
2. 部分正确 → 按要点给分(0~{max_score}之间)，列出遗漏/错误点。
3. 错误 → 0 分，指出概念误区。
4. 简答需结合知识点判断，而非字面匹配。

请严格以 JSON 输出:
{{
  "score": <0~{max_score} 的数值>,
  "is_correct": <true|false>,
  "key_points": ["得分点1", "..."],
  "missed_points": ["遗漏点1", "..."],
  "analysis": "<逐题解析>",
  "suggestion": "<针对性的改进建议>",
  "weak_knowledge": ["薄弱知识点1", "..."]
}}"""


def analyze_objective_prompt(level: int, q: dict, user_answer: str, is_correct: bool, max_score: int, score: float) -> str:
    """客观题解析/建议 Prompt：客观题分数已由系统确定性比对得出，LLM 仅生成解释与建议。"""
    verdict = "正确" if is_correct else "错误"
    return f"""考生作答已判定为【{verdict}】（得分 {score}/{max_score}）。请生成该客观题的解析与改进建议。

[考生级别] {level}
[题目] {q.get('stem', '')}
[标准答案] {q.get('answer', '')}
[参考答案解析] {q.get('answer_detail', '') or q.get('explanation', '')}
[考生作答] {user_answer}

请严格以 JSON 输出:
{{
  "key_points": ["关键得分点1", "..."],
  "missed_points": ["{'无' if is_correct else '考生遗漏/错误点1'}", "..."],
  "analysis": "<结合标准答案的逐题解析>",
  "suggestion": "<针对性的改进建议>",
  "weak_knowledge": ["{'无' if is_correct else q.get('subtopic', '相关知识点')}"]
}}"""


def framework_prompt(level: int, topics: list[str]) -> str:
    return (
        f"你是 CFA 教学专家。请基于以下 CFA Level {level} 学科列表，"
        f"为每个学科补充 2-4 个核心知识点（subtopic），并以层级化 Markdown 框架树形式输出：\n"
        + "\n".join(f"- {t}" for t in topics)
    )


def quick_lecture_prompt(level: int, topic: str, subtopic: str) -> str:
    return (
        f"你是 CFA 讲师。请为 CFA Level {level} 的考点「{topic} / {subtopic}」写一段 3-5 分钟的速讲 Markdown："
        "包含定义、关键公式（若有）、一个记忆口诀或易错点、一个简短示例。中文输出。"
    )


def study_guide_prompt(level: int, topics: list[str]) -> str:
    return (
        f"你是 CFA 备考规划师。请为 CFA Level {level} 考生生成一份导学包 Markdown："
        "包含学习目标、按周划分的学习路线（建议 4-6 周）、各学科建议学时、以及推荐的学习顺序（先框架梳理再百题精练）。"
        f"涉及学科：{', '.join(topics)}。"
    )
