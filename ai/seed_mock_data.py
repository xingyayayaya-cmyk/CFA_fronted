#!/usr/bin/env python
"""种子数据生成器（Mock 知识库）。

由于 Database1.0 当前为空，本脚本生成一套符合框架 02 schema 的样本真题与知识点卡片，
写入 cfa-bible/data/ 运行时目录，使「组题 → 作答 → 判分」闭环可离线运行。

后续你投喂真实 CFA 资料后，运行 ai/ingest.py（框架 P2）覆盖本目录即可，
应用代码无需改动（通过 KNOWLEDGE_DIR 配置指向）。

运行：python ai/seed_mock_data.py
"""
from __future__ import annotations

import json
import random
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
QUESTIONS_DIR = DATA / "questions"
KNOWLEDGE_DIR = DATA / "knowledge"


# ---------------------------------------------------------------------------
# 样本真题（符合 02 文档 3.1 schema）
# type: single_choice | multiple_choice | calculation | short_answer
# 客观题 answer 为选项字母（calculation 视为带数值选项的单选题，answer 同样为字母）
# ---------------------------------------------------------------------------

L1_QUESTIONS = [
    {
        "id": "L1-Q-000101", "level": 1, "topic": "Quantitative Methods",
        "subtopic": "Time Value of Money", "type": "calculation",
        "stem": "An ordinary annuity pays $1,000 at the end of each year for 5 years. The annual discount rate is 5%. The closest present value of this annuity is:",
        "options": ["A. $4,329.48", "B. $5,000.00", "C. $3,900.00", "D. $4,100.20"],
        "answer": "A",
        "answer_detail": "PV = 1000 × [1 - (1.05)^-5] / 0.05 = 1000 × 4.32948 = $4,329.48",
        "explanation": "考查普通年金现值公式。期末支付用普通年金（ordinary annuity），期初支付才用到期年金。",
        "difficulty": 1, "source": "CFA 2021 Mock AM (Mock)", "tags": ["TVM", "annuity"],
    },
    {
        "id": "L1-Q-000102", "level": 1, "topic": "Quantitative Methods",
        "subtopic": "Time Value of Money", "type": "single_choice",
        "stem": "Which of the following best describes the effective annual rate (EAR) of a 12% nominal rate compounded monthly?",
        "options": ["A. 12.00%", "B. 12.68%", "C. 11.50%", "D. 12.36%"],
        "answer": "B",
        "answer_detail": "EAR = (1 + 0.12/12)^12 - 1 = 1.126825 - 1 = 12.68%",
        "explanation": "EAR 考虑复利频率，按月复利高于名义利率。",
        "difficulty": 1, "source": "CFA L1 QBank (Mock)", "tags": ["EAR", "compounding"],
    },
    {
        "id": "L1-Q-000103", "level": 1, "topic": "Ethical and Professional Standards",
        "subtopic": "Code of Ethics", "type": "multiple_choice",
        "stem": "According to the CFA Institute Code of Ethics, which of the following actions are required of members? (Select all that apply)",
        "options": [
            "A. Act with integrity, competence, diligence",
            "B. Place the integrity of the profession above personal gain",
            "C. Always guarantee investment returns to clients",
            "D. Maintain and improve professional competence",
        ],
        "answer": "ABD",
        "answer_detail": "Code of Ethics requires integrity/competence/diligence (A), prioritizes profession integrity (B), and mandates maintaining competence (D). Guaranteeing returns (C) is prohibited.",
        "explanation": "道德准则要求诚信、专业胜任、将职业诚信置于个人利益之上；承诺收益是被禁止的。",
        "difficulty": 2, "source": "CFA L1 Ethics (Mock)", "tags": ["ethics", "code"],
    },
    {
        "id": "L1-Q-000104", "level": 1, "topic": "Ethical and Professional Standards",
        "subtopic": "Standard I: Professionalism", "type": "single_choice",
        "stem": "An analyst receives material non-public information (MNPI) about a company from a friend. The analyst should:",
        "options": [
            "A. Trade on it immediately before it becomes public",
            "B. Share it with clients who can benefit",
            "C. Not trade or cause others to trade on it; follow firm's compliance policy",
            "D. Use it only for long-term holdings",
        ],
        "answer": "C",
        "answer_detail": "MNPI must not be traded on or shared. Members must follow the firm's policies on material non-public information (Standard II(A) Material Nonpublic Information).",
        "explanation": "重大非公开信息禁止交易或促使他人交易，并应遵循公司合规流程。",
        "difficulty": 2, "source": "CFA L1 Ethics (Mock)", "tags": ["MNPI", "insider"],
    },
    {
        "id": "L1-Q-000105", "level": 1, "topic": "Economics",
        "subtopic": "Demand and Supply", "type": "single_choice",
        "stem": "If the price elasticity of demand is -0.4, demand is best described as:",
        "options": ["A. Elastic", "B. Inelastic", "C. Unit elastic", "D. Perfectly elastic"],
        "answer": "B",
        "answer_detail": "|Ed| = 0.4 < 1 → inelastic demand (quantity changes less than price).",
        "explanation": "弹性绝对值小于 1 为缺乏弹性（inelastic）。",
        "difficulty": 1, "source": "CFA L1 Economics (Mock)", "tags": ["elasticity", "demand"],
    },
    {
        "id": "L1-Q-000106", "level": 1, "topic": "Economics",
        "subtopic": "Fiscal and Monetary Policy", "type": "single_choice",
        "stem": "An expansionary monetary policy by a central bank most likely results in:",
        "options": [
            "A. Higher policy rates and a stronger currency",
            "B. Lower policy rates and a weaker currency",
            "C. Lower inflation permanently",
            "D. Reduced money supply",
        ],
        "answer": "B",
        "answer_detail": "Expansionary policy lowers policy rates and increases money supply, which tends to depreciate the currency.",
        "explanation": "扩张性货币政策降低利率、增加货币供给，通常使本币贬值。",
        "difficulty": 2, "source": "CFA L1 Economics (Mock)", "tags": ["monetary", "policy"],
    },
    {
        "id": "L1-Q-000107", "level": 1, "topic": "Financial Statement Analysis",
        "subtopic": "Inventories", "type": "single_choice",
        "stem": "Under rising prices, which inventory costing method reports the lowest COGS and the highest ending inventory under US GAAP?",
        "options": ["A. FIFO", "B. LIFO", "C. Weighted average", "D. Specific identification"],
        "answer": "A",
        "answer_detail": "FIFO assigns oldest (lower) costs to COGS → lowest COGS, highest ending inventory in inflation.",
        "explanation": "物价上涨时 FIFO 将最早（较低）成本计入 COGS，故 COGS 最低、期末存货最高。",
        "difficulty": 2, "source": "CFA L1 FSA (Mock)", "tags": ["inventory", "FIFO", "LIFO"],
    },
    {
        "id": "L1-Q-000108", "level": 1, "topic": "Financial Statement Analysis",
        "subtopic": "Ratios", "type": "calculation",
        "stem": "A company has net income of $200,000, total assets of $1,000,000, and total equity of $500,000. Its return on equity (ROE) is closest to:",
        "options": ["A. 20%", "B. 40%", "C. 10%", "D. 25%"],
        "answer": "B",
        "answer_detail": "ROE = Net Income / Equity = 200,000 / 500,000 = 40%",
        "explanation": "ROE = 净利润 / 股东权益。",
        "difficulty": 1, "source": "CFA L1 FSA (Mock)", "tags": ["ROE", "ratio"],
    },
    {
        "id": "L1-Q-000109", "level": 1, "topic": "Corporate Issuers",
        "subtopic": "Cost of Capital", "type": "single_choice",
        "stem": "The weighted average cost of capital (WACC) is best described as the:",
        "options": [
            "A. Return required by the company's customers",
            "B. Average after-tax cost of the company's long-term capital sources, weighted by market value",
            "C. Cost of the company's short-term debt only",
            "D. Maximum return a project must exceed to be rejected",
        ],
        "answer": "B",
        "answer_detail": "WACC = weighted average of after-tax cost of debt and cost of equity, weights by market value of capital.",
        "explanation": "WACC 是按市场价值加权的长期资本（债务与权益）税后平均成本。",
        "difficulty": 2, "source": "CFA L1 Corp (Mock)", "tags": ["WACC", "cost of capital"],
    },
    {
        "id": "L1-Q-000110", "level": 1, "topic": "Equity Investments",
        "subtopic": "Market Organization", "type": "single_choice",
        "stem": "A limit order to buy is most likely executed when the market price is:",
        "options": [
            "A. At or below the limit price",
            "B. At or above the limit price",
            "C. Exactly at the previous close",
            "D. Only at market open",
        ],
        "answer": "A",
        "answer_detail": "A buy limit order executes at the limit price or lower (better for buyer).",
        "explanation": "限价买入指令在市价等于或低于限价时成交。",
        "difficulty": 1, "source": "CFA L1 Equity (Mock)", "tags": ["limit order", "equity"],
    },
    {
        "id": "L1-Q-000111", "level": 1, "topic": "Fixed Income",
        "subtopic": "Bond Pricing", "type": "single_choice",
        "stem": "When market yields rise, the price of a fixed-rate bond most likely:",
        "options": ["A. Rises", "B. Falls", "C. Is unchanged", "D. Becomes par"],
        "answer": "B",
        "answer_detail": "Bond prices and yields move inversely; rising yields → falling prices.",
        "explanation": "债券价格与收益率反向变动，收益率上升则价格下跌。",
        "difficulty": 1, "source": "CFA L1 FI (Mock)", "tags": ["bond", "yield"],
    },
    {
        "id": "L1-Q-000112", "level": 1, "topic": "Fixed Income",
        "subtopic": "Yield Measures", "type": "calculation",
        "stem": "A bond with a 6% coupon paid annually has a face value of $1,000 and is priced at $950. Its current yield is closest to:",
        "options": ["A. 6.32%", "B. 5.70%", "C. 6.00%", "D. 7.00%"],
        "answer": "A",
        "answer_detail": "Current yield = Annual coupon / Price = 60 / 950 = 6.32%",
        "explanation": "当期收益率 = 年票息 / 价格。",
        "difficulty": 1, "source": "CFA L1 FI (Mock)", "tags": ["current yield", "bond"],
    },
    {
        "id": "L1-Q-000113", "level": 1, "topic": "Derivatives",
        "subtopic": "Forward Markets", "type": "single_choice",
        "stem": "At initiation, the value of a forward contract is typically:",
        "options": ["A. Positive to the long", "B. Zero", "C. Equal to the spot price", "D. Equal to the forward price"],
        "answer": "B",
        "answer_detail": "At inception, no cash changes hands and the forward value is zero (fair value).",
        "explanation": "远期合约在订立时价值为零（公平值，无初始现金流）。",
        "difficulty": 2, "source": "CFA L1 Derivatives (Mock)", "tags": ["forward", "value"],
    },
    {
        "id": "L1-Q-000114", "level": 1, "topic": "Portfolio Management",
        "subtopic": "Risk and Return", "type": "single_choice",
        "stem": "Diversification reduces portfolio risk primarily by eliminating:",
        "options": [
            "A. Systematic risk",
            "B. Unsystematic (idiosyncratic) risk",
            "C. Market risk",
            "D. Interest rate risk",
        ],
        "answer": "B",
        "answer_detail": "Diversification removes unsystematic risk; systematic risk remains.",
        "explanation": "分散化消除非系统性（特异）风险，系统性风险无法靠分散消除。",
        "difficulty": 1, "source": "CFA L1 PM (Mock)", "tags": ["diversification", "risk"],
    },
    {
        "id": "L1-Q-000115", "level": 1, "topic": "Portfolio Management",
        "subtopic": "CAPM", "type": "calculation",
        "stem": "The risk-free rate is 3%, the market return is 8%, and a stock's beta is 1.2. Its required return using CAPM is closest to:",
        "options": ["A. 9.0%", "B. 9.6%", "C. 8.0%", "D. 11.2%"],
        "answer": "A",
        "answer_detail": "E(r) = 3% + 1.2 × (8% - 3%) = 3% + 6% = 9.0%",
        "explanation": "CAPM: E(r) = Rf + β(Rm - Rf)。",
        "difficulty": 2, "source": "CFA L1 PM (Mock)", "tags": ["CAPM", "beta"],
    },
    {
        "id": "L1-Q-000116", "level": 1, "topic": "Alternative Investments",
        "subtopic": "Overview", "type": "multiple_choice",
        "stem": "Which of the following are typical characteristics of hedge funds? (Select all that apply)",
        "options": [
            "A. Often use leverage and short selling",
            "B. Typically highly liquid with daily redemption",
            "C. Usually subject to lighter regulation than mutual funds",
            "D. May charge performance fees",
        ],
        "answer": "ACD",
        "answer_detail": "Hedge funds commonly use leverage/shorts (A), are lightly regulated (C), and charge performance fees (D). They are generally illiquid with lock-ups (not B).",
        "explanation": "对冲基金常用杠杆与做空、监管较松、收取业绩报酬；通常流动性差并有锁定期。",
        "difficulty": 2, "source": "CFA L1 Alt (Mock)", "tags": ["hedge fund", "alternative"],
    },
    {
        "id": "L1-Q-000117", "level": 1, "topic": "Quantitative Methods",
        "subtopic": "Probability", "type": "single_choice",
        "stem": "For two independent events A and B, P(A and B) equals:",
        "options": ["A. P(A) + P(B)", "B. P(A) × P(B)", "C. P(A) + P(B) - P(A)×P(B)", "D. P(A | B)"],
        "answer": "B",
        "answer_detail": "Independent events: P(A ∩ B) = P(A) × P(B).",
        "explanation": "独立事件交集概率等于概率乘积。",
        "difficulty": 1, "source": "CFA L1 Quant (Mock)", "tags": ["probability"],
    },
    {
        "id": "L1-Q-000118", "level": 1, "topic": "Financial Statement Analysis",
        "subtopic": "Income Statement", "type": "short_answer",
        "stem": "Briefly explain the difference between operating leases and finance leases (capital leases) and how each affects the balance sheet under IFRS.",
        "options": [],
        "answer": "Operating leases are off-balance-sheet (right-of-use asset and lease liability not recognized, expense on P&L); finance leases capitalize a right-of-use asset and lease liability on the balance sheet, with depreciation and interest expense.",
        "answer_detail": "Under IFRS 16, most leases are recognized on the balance sheet via a right-of-use asset and lease liability. Operating lease = expense over term; finance lease = asset+liability recognized, depreciation + interest.",
        "explanation": "考查 IFRS 16 租赁确认：经营租赁费用化，融资租赁资本化（使用权资产+租赁负债）。",
        "difficulty": 3, "source": "CFA L1 FSA (Mock)", "tags": ["lease", "IFRS"],
    },
]

L2_QUESTIONS = [
    {
        "id": "L2-Q-000201", "level": 2, "topic": "Equity Investments",
        "subtopic": "Dividend Discount Models", "type": "calculation",
        "stem": "A stock pays a dividend of $2 next year (D1), the required return is 10%, and the constant growth rate is 5%. The intrinsic value using the Gordon Growth Model is closest to:",
        "options": ["A. $20.00", "B. $40.00", "C. $42.00", "D. $38.00"],
        "answer": "B",
        "answer_detail": "P0 = D1 / (r - g) = 2 / (0.10 - 0.05) = 2 / 0.05 = $40.00",
        "explanation": "戈登增长模型：P0 = D1 / (r - g)，要求 g < r。",
        "difficulty": 2, "source": "CFA L2 Equity (Mock)", "tags": ["GGM", "DDM"],
    },
    {
        "id": "L2-Q-000202", "level": 2, "topic": "Equity Investments",
        "subtopic": "Free Cash Flow Models", "type": "single_choice",
        "stem": "Which of the following is a key advantage of using free cash flow to equity (FCFE) for valuation?",
        "options": [
            "A. It is unaffected by capital structure",
            "B. It reflects cash available to equity holders after debt obligations",
            "C. It ignores reinvestment needs",
            "D. It equals net income plus depreciation",
        ],
        "answer": "B",
        "answer_detail": "FCFE = cash flow available to equity holders after accounting for debt financing and capital expenditures.",
        "explanation": "FCFE 是满足债务与再投资后可供权益持有人支配的现金流。",
        "difficulty": 2, "source": "CFA L2 Equity (Mock)", "tags": ["FCFE", "valuation"],
    },
    {
        "id": "L2-Q-000203", "level": 2, "topic": "Fixed Income",
        "subtopic": "Duration and Convexity", "type": "calculation",
        "stem": "A bond has modified duration of 6 and convexity of 80. If yields fall by 1% (0.01), the approximate percentage price change is closest to:",
        "options": ["A. +6.0%", "B. +6.4%", "C. +5.6%", "D. +7.0%"],
        "answer": "B",
        "answer_detail": "ΔP/P ≈ -Dur×Δy + 0.5×Convex×Δy² = -6×(-0.01) + 0.5×80×0.0001 = 0.06 + 0.004 = 0.064 = 6.4%",
        "explanation": "价格变动 ≈ -久期×Δy + 0.5×凸性×Δy²。",
        "difficulty": 3, "source": "CFA L2 FI (Mock)", "tags": ["duration", "convexity"],
    },
    {
        "id": "L2-Q-000204", "level": 2, "topic": "Fixed Income",
        "subtopic": "Credit Analysis", "type": "single_choice",
        "stem": "A bond with a high spread over the benchmark most likely indicates:",
        "options": [
            "A. Lower credit risk",
            "B. Higher credit risk or illiquidity",
            "C. A shorter maturity",
            "D. A government guarantee",
        ],
        "answer": "B",
        "answer_detail": "Wider spreads compensate investors for higher credit/liquidity risk.",
        "explanation": "较大的信用利差补偿更高的信用风险或流动性风险。",
        "difficulty": 2, "source": "CFA L2 FI (Mock)", "tags": ["spread", "credit"],
    },
    {
        "id": "L2-Q-000205", "level": 2, "topic": "Financial Statement Analysis",
        "subtopic": "Intercorporate Investments", "type": "single_choice",
        "stem": "Under the equity method, the investor recognizes its share of the investee's net income by:",
        "options": [
            "A. Recording dividend income when received",
            "B. Increasing the investment account and recognizing income",
            "C. Marking the investment to fair value through OCI",
            "D. Recognizing it only at disposal",
        ],
        "answer": "B",
        "answer_detail": "Equity method: investor increases the investment carrying amount and recognizes income for its share of investee earnings.",
        "explanation": "权益法下，投资者按持股比例增加投资账面价值并确认投资收益。",
        "difficulty": 2, "source": "CFA L2 FSA (Mock)", "tags": ["equity method"],
    },
    {
        "id": "L2-Q-000206", "level": 2, "topic": "Derivatives",
        "subtopic": "Option Pricing", "type": "calculation",
        "stem": "A European call has a premium of $4, strike $50, and the stock is at $55 at expiration. The payoff to the call holder is:",
        "options": ["A. $5", "B. $1", "C. $9", "D. $0"],
        "answer": "A",
        "answer_detail": "Payoff = max(0, S - X) = max(0, 55 - 50) = $5 (profit = 5 - 4 = $1, but payoff is $5).",
        "explanation": "看涨期权到期收益 = max(0, S - X) = 5。",
        "difficulty": 2, "source": "CFA L2 Derivatives (Mock)", "tags": ["call", "payoff"],
    },
    {
        "id": "L2-Q-000207", "level": 2, "topic": "Derivatives",
        "subtopic": "Put-Call Parity", "type": "single_choice",
        "stem": "Put-call parity for European options states that:",
        "options": [
            "A. C + X/(1+r)^T = P + S",
            "B. C + S = P + X",
            "C. P + X = C + S/(1+r)^T",
            "D. C - P = S - X/(1+r)^T",
        ],
        "answer": "A",
        "answer_detail": "Put-call parity: C + PV(X) = P + S, where PV(X) = X/(1+r)^T.",
        "explanation": "买卖权平价：C + PV(X) = P + S。",
        "difficulty": 3, "source": "CFA L2 Derivatives (Mock)", "tags": ["put-call parity"],
    },
    {
        "id": "L2-Q-000208", "level": 2, "topic": "Quantitative Methods",
        "subtopic": "Regression", "type": "single_choice",
        "stem": "In a simple linear regression, the coefficient of determination (R²) represents:",
        "options": [
            "A. The slope of the regression line",
            "B. The proportion of variance in the dependent variable explained by the independent variable",
            "C. The correlation coefficient",
            "D. The standard error of the estimate",
        ],
        "answer": "B",
        "answer_detail": "R² = explained variation / total variation in Y.",
        "explanation": "R² 表示因变量中被自变量解释的方差比例。",
        "difficulty": 2, "source": "CFA L2 Quant (Mock)", "tags": ["regression", "R2"],
    },
    {
        "id": "L2-Q-000209", "level": 2, "topic": "Corporate Issuers",
        "subtopic": "Capital Structure", "type": "single_choice",
        "stem": "According to Modigliani-Miller (no taxes, no bankruptcy costs), the value of the firm is:",
        "options": [
            "A. Maximized with 100% debt",
            "B. Independent of its capital structure",
            "C. Maximized with 100% equity",
            "D. Equal to EBIT multiplied by the cost of debt",
        ],
        "answer": "B",
        "answer_detail": "MM Proposition I (no taxes): firm value is independent of capital structure (irrelevance).",
        "explanation": "MM 定理（无税）：公司价值与资本结构无关。",
        "difficulty": 3, "source": "CFA L2 Corp (Mock)", "tags": ["MM", "capital structure"],
    },
    {
        "id": "L2-Q-000210", "level": 2, "topic": "Portfolio Management",
        "subtopic": "CAL and CML", "type": "single_choice",
        "stem": "The Capital Market Line (CML) is tangent to the efficient frontier at the:",
        "options": [
            "A. Minimum variance portfolio",
            "B. Market portfolio",
            "C. Risk-free asset only",
            "D. Max-return portfolio",
        ],
        "answer": "B",
        "answer_detail": "CML passes through the risk-free rate and is tangent at the market portfolio.",
        "explanation": "资本市场线在 Market Portfolio 处与有效前沿相切。",
        "difficulty": 3, "source": "CFA L2 PM (Mock)", "tags": ["CML", "market portfolio"],
    },
    {
        "id": "L2-Q-000211", "level": 2, "topic": "Equity Investments",
        "subtopic": "Residual Income", "type": "calculation",
        "stem": "A company has book equity of $500 million, ROE of 15%, and the required return on equity is 10%. Residual income for the year is closest to:",
        "options": ["A. $25 million", "B. $75 million", "C. $50 million", "D. $100 million"],
        "answer": "A",
        "answer_detail": "RI = NI - r×Equity = (0.15×500) - (0.10×500) = 75 - 50 = $25 million.",
        "explanation": "剩余收益 RI = 净利润 - 要求回报×权益 = (ROE - r)×权益。",
        "difficulty": 3, "source": "CFA L2 Equity (Mock)", "tags": ["residual income"],
    },
    {
        "id": "L2-Q-000212", "level": 2, "topic": "Fixed Income",
        "subtopic": "Yield Curve", "type": "short_answer",
        "stem": "Explain what an inverted yield curve typically signals about market expectations, and one limitation of using it to predict recessions.",
        "options": [],
        "answer": "An inverted curve (short rates > long rates) typically signals market expectations of future rate cuts and an impending economic slowdown/recession. A limitation: inversions can persist for long periods and are not a precise timing signal; they may also reflect factors other than growth expectations such as global demand for long-term safe assets.",
        "answer_detail": "Inverted curve → expected rate cuts / slowdown. Limitation: imprecise timing, can be driven by global flows, not just recession expectations.",
        "explanation": "考查收益率曲线倒挂的含义与预测局限。",
        "difficulty": 3, "source": "CFA L2 FI (Mock)", "tags": ["yield curve", "inversion"],
    },
]

L3_QUESTIONS = [
    {
        "id": "L3-Q-000301", "level": 3, "topic": "Portfolio Management",
        "subtopic": "IPS Construction", "type": "short_answer",
        "stem": "List the key components of an Individual Investor's Investment Policy Statement (IPS) and briefly describe the 'constraints' section.",
        "options": [],
        "answer": "Key components: objectives (return & risk), constraints, investment guidelines, and governance. Constraints include liquidity, time horizon, tax concerns, legal/regulatory, and unique circumstances. The constraints section bounds what the portfolio can hold given the client's real-world limitations.",
        "answer_detail": "IPS = objectives + constraints + guidelines + governance. Constraints: liquidity, horizon, tax, legal, unique.",
        "explanation": "考查 IPS 结构，重点为约束条件（流动性、期限、税收、法律、特殊情形）。",
        "difficulty": 3, "source": "CFA L3 PM (Mock)", "tags": ["IPS", "constraints"],
    },
    {
        "id": "L3-Q-000302", "level": 3, "topic": "Portfolio Management",
        "subtopic": "Asset Allocation", "type": "single_choice",
        "stem": "Strategic asset allocation is best characterized as:",
        "options": [
            "A. Frequent tactical shifts to exploit market timing",
            "B. A long-term, policy mix based on the IPS and capital market expectations",
            "C. Selecting individual securities within an asset class",
            "D. Hedging currency exposure only",
        ],
        "answer": "B",
        "answer_detail": "SAA is the long-term policy portfolio derived from the IPS and CMAs.",
        "explanation": "战略资产配置是依据 IPS 与资本市场预期确定的长期政策组合。",
        "difficulty": 2, "source": "CFA L3 PM (Mock)", "tags": ["SAA", "asset allocation"],
    },
    {
        "id": "L3-Q-000303", "level": 3, "topic": "Portfolio Management",
        "subtopic": "Behavioral Finance", "type": "single_choice",
        "stem": "The disposition effect refers to investors' tendency to:",
        "options": [
            "A. Sell winners too early and hold losers too long",
            "B. Diversify across too many assets",
            "C. Overreact to good news symmetrically",
            "D. Ignore sunk costs",
        ],
        "answer": "A",
        "answer_detail": "Disposition effect: realization of gains too quickly and holding losses too long (loss aversion + mental accounting).",
        "explanation": "处置效应：过早卖出盈利、过久持有亏损。",
        "difficulty": 2, "source": "CFA L3 PM (Mock)", "tags": ["behavioral", "disposition"],
    },
    {
        "id": "L3-Q-000304", "level": 3, "topic": "Wealth Planning",
        "subtopic": "Taxation", "type": "calculation",
        "stem": "An investor in a 30% tax bracket earns $10,000 of qualified dividend income (taxed at 15%). The after-tax income is closest to:",
        "options": ["A. $8,500", "B. $7,000", "C. $9,000", "D. $8,000"],
        "answer": "A",
        "answer_detail": "Tax = 10,000 × 15% = 1,500; after-tax = 10,000 - 1,500 = $8,500.",
        "explanation": "合格股息按 15% 税率：税后 = 10,000×(1-0.15) = 8,500。",
        "difficulty": 2, "source": "CFA L3 Wealth (Mock)", "tags": ["tax", "dividend"],
    },
    {
        "id": "L3-Q-000305", "level": 3, "topic": "Risk Management",
        "subtopic": "VaR", "type": "single_choice",
        "stem": "A 95% one-day VaR of $1 million means:",
        "options": [
            "A. The maximum loss will never exceed $1 million",
            "B. There is a 5% chance the loss exceeds $1 million in one day",
            "C. The average loss is $1 million",
            "D. Losses are capped at $1 million with 95% probability",
        ],
        "answer": "B",
        "answer_detail": "VaR: with 95% confidence, the loss over the horizon will not exceed $1M; equivalently 5% chance of exceeding it.",
        "explanation": "95% VaR=100万：单日亏损超过100万的概率约5%。",
        "difficulty": 2, "source": "CFA L3 Risk (Mock)", "tags": ["VaR", "risk"],
    },
    {
        "id": "L3-Q-000306", "level": 3, "topic": "Portfolio Management",
        "subtopic": "Performance Evaluation", "type": "single_choice",
        "stem": "The Sharpe ratio measures:",
        "options": [
            "A. Excess return per unit of systematic risk (beta)",
            "B. Excess return per unit of total risk (standard deviation)",
            "C. Active return per unit of tracking error",
            "D. Return per unit of downside risk",
        ],
        "answer": "B",
        "answer_detail": "Sharpe = (Rp - Rf) / σp → excess return per unit of total risk.",
        "explanation": "夏普比率 = (Rp-Rf)/σ，单位总风险的超额收益。",
        "difficulty": 2, "source": "CFA L3 PM (Mock)", "tags": ["Sharpe", "performance"],
    },
    {
        "id": "L3-Q-000307", "level": 3, "topic": "Alternative Investments",
        "subtopic": "Private Equity", "type": "single_choice",
        "stem": "A key difference between venture capital and buyout (LBO) private equity is:",
        "options": [
            "A. VC invests in early-stage firms; buyouts acquire mature, often control stakes",
            "B. VC never takes equity",
            "C. Buyouts are always public companies",
            "D. VC has no governance rights",
        ],
        "answer": "A",
        "answer_detail": "VC = early-stage/growth equity; buyouts = control acquisitions of mature firms using leverage.",
        "explanation": "VC 投早期成长企业；并购基金（LBO）杠杆收购成熟企业控股权。",
        "difficulty": 2, "source": "CFA L3 Alt (Mock)", "tags": ["PE", "VC", "LBO"],
    },
    {
        "id": "L3-Q-000308", "level": 3, "topic": "Derivatives",
        "subtopic": "Swaps", "type": "single_choice",
        "stem": "In an interest rate swap, the fixed-rate payer benefits when:",
        "options": [
            "A. Interest rates rise",
            "B. Interest rates fall",
            "C. The swap is terminated early",
            "D. Credit spreads narrow",
        ],
        "answer": "A",
        "answer_detail": "If rates rise, the fixed payer pays a lower fixed rate than the prevailing floating rate → benefits.",
        "explanation": "利率互换中，固定利率支付方在利率上升时受益。",
        "difficulty": 2, "source": "CFA L3 Derivatives (Mock)", "tags": ["swap", "rates"],
    },
    {
        "id": "L3-Q-000309", "level": 3, "topic": "Ethical and Professional Standards",
        "subtopic": "Standard III: Duties to Clients", "type": "short_answer",
        "stem": "Explain the duty of loyalty, prudence, and care (Standard III(A)) and how it relates to the prudent investor rule.",
        "options": [],
        "answer": "Standard III(A) requires members to act with loyalty, prudence, and care in the best interest of clients, consistent with the prudent investor rule: diversify, consider total portfolio, and avoid conflicts. It means putting client interests above the member's own and the firm's.",
        "answer_detail": "III(A): loyalty/prudence/care; aligns with prudent investor rule (diversification, total portfolio view, no conflicts).",
        "explanation": "考查对客户忠诚、审慎、谨慎义务与审慎投资者规则。",
        "difficulty": 3, "source": "CFA L3 Ethics (Mock)", "tags": ["III(A)", "fiduciary"],
    },
]

# ---------------------------------------------------------------------------
# 知识点卡片（符合 02 文档 3.2 schema）
# ---------------------------------------------------------------------------

KNOWLEDGE_CARDS = [
    {
        "id": "L1-K-000001", "level": 1, "topic": "Quantitative Methods",
        "subtopic": "Time Value of Money",
        "title": "Ordinary Annuity vs Annuity Due",
        "summary": "普通年金期末支付，现值 = PMT×[1-(1+r)^-n]/r；到期年金期初支付，现值 = 普通年金×(1+r)。",
        "key_formulas": ["PV_ordinary = PMT × [1-(1+r)^-n]/r", "PV_due = PV_ordinary × (1+r)"],
        "common_pitfalls": ["混淆期初/期末支付", "把年金现值当成永续年金"],
        "source_ref": "L1-Q-000101",
    },
    {
        "id": "L2-K-000002", "level": 2, "topic": "Equity Investments",
        "subtopic": "Dividend Discount Models",
        "title": "Gordon Growth Model (GGM)",
        "summary": "P0 = D1/(r-g)，适用于永续、稳定增长的股权估值；要求 g < r。",
        "key_formulas": ["P0 = D1/(r-g)", "D1 = D0×(1+g)"],
        "common_pitfalls": ["忘记 g 必须小于 r", "误用 D0 而非 D1"],
        "source_ref": "L2-Q-000201",
    },
    {
        "id": "L2-K-000003", "level": 2, "topic": "Fixed Income",
        "subtopic": "Duration and Convexity",
        "title": "Duration & Convexity Price Approximation",
        "summary": "价格变动 ≈ -久期×Δy + 0.5×凸性×Δy²；久期衡量利率敏感性，凸性修正久期的线性近似误差。",
        "key_formulas": ["ΔP/P ≈ -D_mod×Δy + 0.5×C×Δy²"],
        "common_pitfalls": ["忽略凸性修正导致大幅波动时误差大", "混淆麦考利久期与修正久期"],
        "source_ref": "L2-Q-000203",
    },
    {
        "id": "L3-K-000004", "level": 3, "topic": "Portfolio Management",
        "subtopic": "IPS Construction",
        "title": "IPS Constraints Framework",
        "summary": "约束条件五大类：流动性(Liquidity)、时间跨度(Time Horizon)、税收(Tax)、法律/监管(Legal)、特殊情形(Unique)。",
        "key_formulas": [],
        "common_pitfalls": ["遗漏税收或特殊情形约束", "把目标与约束混淆"],
        "source_ref": "L3-Q-000301",
    },
]


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"  wrote {len(rows):>3} rows -> {path.relative_to(BASE)}")


def _write_json(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  wrote {len(rows):>3} cards -> {path.relative_to(BASE)}")


def main() -> None:
    random.seed(42)
    QUESTIONS_DIR.mkdir(parents=True, exist_ok=True)
    KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)

    print("Generating mock knowledge base (Database1.0 placeholder) ...")
    _write_jsonl(QUESTIONS_DIR / "level1.jsonl", L1_QUESTIONS)
    _write_jsonl(QUESTIONS_DIR / "level2.jsonl", L2_QUESTIONS)
    _write_jsonl(QUESTIONS_DIR / "level3.jsonl", L3_QUESTIONS)
    _write_json(KNOWLEDGE_DIR / "core_cards.json", KNOWLEDGE_CARDS)

    # manifest.json（框架 02 要求）
    manifest = {
        "version": "mock-1.0",
        "generated_at": "2026-08-04",
        "note": "Mock seed data for prototype. Replace with real CFA materials via ai/ingest.py.",
        "counts": {
            "level1": len(L1_QUESTIONS),
            "level2": len(L2_QUESTIONS),
            "level3": len(L3_QUESTIONS),
            "knowledge_cards": len(KNOWLEDGE_CARDS),
        },
    }
    (DATA / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Done. Mock knowledge base ready at", DATA.relative_to(BASE))


if __name__ == "__main__":
    main()
