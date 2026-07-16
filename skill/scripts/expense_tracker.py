"""
AI 消费记账套件 (expense_tracker) - AI生活管家子模块
====================================================
智能记账 + 消费诊断 + AA 分账 + 催款消息

从原 ai-expense-tracker/scripts/main.py 搬运并适配为独立子模块。

使用:
    python expense_tracker.py          # 进入交互模式

已修复 bug:
    - classify_expense() 正确写入 expenses 列表（而非单个 entry）
"""

import json
import os
import re
import sys
import uuid
from datetime import datetime, date
from typing import Optional

import requests

from config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_BASE_URL,
    DEEPSEEK_MODEL,
    API_TIMEOUT,
    DATA_DIR,
    EXPENSES_FILE,
    BILLS_FILE,
    BUDGET_FILE,
    DEFAULT_CATEGORIES,
    CURRENCY_SYMBOL,
    THINKING_INTENSITY,
    THINKING_ENABLED,
)


# ============================================================
#  工具函数
# ============================================================

def _ensure_data_dir():
    """确保数据目录存在。"""
    os.makedirs(DATA_DIR, exist_ok=True)


def _load_json(filepath: str, default: list | dict) -> list | dict:
    """从 JSON 文件加载数据，文件不存在时返回默认值。"""
    if not os.path.exists(filepath):
        return default
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return default


def _save_json(filepath: str, data: list | dict) -> None:
    """将数据保存到 JSON 文件。"""
    _ensure_data_dir()
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _now() -> str:
    """返回当前 ISO 格式时间字符串。"""
    return datetime.now().isoformat()


def _today_str() -> str:
    """返回今天日期字符串 YYYY-MM-DD。"""
    return date.today().isoformat()


def _call_deepseek(system_prompt: str, user_prompt: str, response_format: Optional[dict] = None) -> str:
    """调用 DeepSeek API 获取 AI 回复。"""
    if not DEEPSEEK_API_KEY:
        raise ValueError(
            "未配置 DEEPSEEK_API_KEY！\n"
            "请创建 .env 文件并填入你的 DeepSeek API Key。\n"
            "获取地址：https://platform.deepseek.com/api_keys"
        )

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.7,
        "max_tokens": 2048,
        "reasoning_effort": THINKING_INTENSITY,
        "thinking": {"type": "enabled"},
    }

    if response_format:
        payload["response_format"] = response_format

    try:
        resp = requests.post(
            f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=API_TIMEOUT,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        raise ConnectionError(f"API 请求失败：{e}") from e


def _format_money(amount: float) -> str:
    """格式化金额显示。"""
    return f"{CURRENCY_SYMBOL}{amount:.2f}"


# ============================================================
#  模块1：消费记账
# ============================================================

def log_expense(description: str) -> dict:
    """一句话记账 —— AI 自动提取金额和分类。

    支持自然语言输入，例如：
        - "今天午饭花了25"
        - "打车去火车站28块"
        - "买了一件T恤99元"
    """
    system_prompt = (
        "你是一个智能记账助手。从用户的自然语言描述中提取消费信息，返回 JSON 格式。\n"
        f"可选的分类有：{', '.join(DEFAULT_CATEGORIES)}\n"
        "返回格式：{\"amount\": 数字, \"category\": \"分类名\", \"item\": \"消费项目\", \"necessity\": \"必要/想要/冲动\"}\n"
        "注意：amount 必须是数字，不要包含货币符号。如果无法提取金额，返回 {\"error\": \"无法识别金额\"}。"
    )

    result_text = _call_deepseek(
        system_prompt, description, response_format={"type": "json_object"}
    )

    try:
        result = json.loads(result_text)
    except json.JSONDecodeError as e:
        raise ValueError(f"AI 解析失败：{result_text}") from e

    if "error" in result:
        raise ValueError(result["error"])

    amount = float(result.get("amount", 0))
    category = result.get("category", "其他")
    item = result.get("item", description)
    necessity = result.get("necessity", "想要")

    expenses = _load_json(EXPENSES_FILE, [])
    entry = {
        "id": str(uuid.uuid4())[:8],
        "date": _today_str(),
        "time": _now(),
        "amount": amount,
        "category": category,
        "item": item,
        "necessity": necessity,
        "raw": description,
    }
    expenses.append(entry)
    _save_json(EXPENSES_FILE, expenses)

    return entry


def classify_expense(amount: float, category: str, necessity: str) -> dict:
    """手动记录一笔消费（用户自己指定分类）。

    [已修复] 正确写入 expenses 列表而非单个 entry。
    """
    if category not in DEFAULT_CATEGORIES:
        print(f"⚠️ 提示：'{category}' 不在默认分类中，将作为自定义分类添加。")

    if necessity not in ("必要", "想要", "冲动"):
        raise ValueError("necessity 必须为 '必要'、'想要' 或 '冲动'")

    expenses = _load_json(EXPENSES_FILE, [])
    entry = {
        "id": str(uuid.uuid4())[:8],
        "date": _today_str(),
        "time": _now(),
        "amount": amount,
        "category": category,
        "item": "",
        "necessity": necessity,
        "raw": f"手动录入 {category} {amount}元",
    }
    expenses.append(entry)          # 写入列表
    _save_json(EXPENSES_FILE, expenses)  # 保存完整列表
    return entry


def get_daily_summary(target_date: str = "") -> str:
    """查看某天的消费汇总。"""
    if not target_date:
        target_date = _today_str()

    expenses = _load_json(EXPENSES_FILE, [])
    day_expenses = [e for e in expenses if e.get("date") == target_date]

    if not day_expenses:
        return f"📅 {target_date} 没有消费记录。"

    total = sum(e["amount"] for e in day_expenses)
    lines = [f"📅 {target_date} 消费汇总", f"总支出：{_format_money(total)}", ""]

    by_category = {}
    for e in day_expenses:
        cat = e.get("category", "其他")
        by_category.setdefault(cat, []).append(e)

    for cat, items in sorted(by_category.items()):
        cat_total = sum(i["amount"] for i in items)
        lines.append(f"  [{cat}] {_format_money(cat_total)}")
        for item in items:
            lines.append(f"    · {item.get('item', '未命名')} {_format_money(item['amount'])}")

    return "\n".join(lines)


def get_monthly_report(month: str = "") -> str:
    """生成月度消费诊断报告 —— AI 分析必要/想要/冲动消费并给出省钱建议。"""
    if not month:
        month = date.today().isoformat()[:7]

    expenses = _load_json(EXPENSES_FILE, [])
    month_expenses = [e for e in expenses if e.get("date", "").startswith(month)]

    if not month_expenses:
        return f"📊 {month} 没有消费记录。"

    total = sum(e["amount"] for e in month_expenses)

    by_category = {}
    for e in month_expenses:
        cat = e.get("category", "其他")
        by_category.setdefault(cat, []).append(e)

    category_stats = {}
    for cat, items in by_category.items():
        category_stats[cat] = {
            "total": sum(i["amount"] for i in items),
            "count": len(items),
        }

    necessity_stats = {"必要": 0, "想要": 0, "冲动": 0}
    for e in month_expenses:
        nec = e.get("necessity", "想要")
        if nec in necessity_stats:
            necessity_stats[nec] += e["amount"]

    budgets = _load_json(BUDGET_FILE, {})

    data = {
        "month": month,
        "total_expense": round(total, 2),
        "category_stats": {k: round(v["total"], 2) for k, v in category_stats.items()},
        "necessity_stats": {k: round(v, 2) for k, v in necessity_stats.items()},
        "budgets": budgets,
        "top_categories": sorted(category_stats.items(), key=lambda x: x[1]["total"], reverse=True)[:5],
    }

    user_prompt = (
        f"请根据以下 {month} 月消费数据，生成一份中文的月度消费诊断报告。\n"
        f"数据：{json.dumps(data, ensure_ascii=False)}\n\n"
        "报告要求：\n"
        "1. 包含分类统计和占比\n"
        "2. 分析必要/想要/冲动消费的比例和问题\n"
        "3. 对比预算执行情况（如有）\n"
        "4. 给出 2-3 条具体的省钱建议\n"
        "5. 语气友好、有鼓励性，适合学生/年轻人\n"
        "6. 用 emoji 符号增强可读性"
    )

    system_prompt = "你是一个贴心的 AI 消费诊断师，擅长分析年轻人消费数据并给出实用建议。"

    report = _call_deepseek(system_prompt, user_prompt)

    report_dir = os.path.join(DATA_DIR, "reports")
    os.makedirs(report_dir, exist_ok=True)
    report_file = os.path.join(report_dir, f"report_{month}.md")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report)

    return report


def set_budget(category: str, amount: float) -> str:
    """设置某类别月度预算。"""
    budgets = _load_json(BUDGET_FILE, {})
    budgets[category] = round(amount, 2)
    _save_json(BUDGET_FILE, budgets)
    return f"✅ {category} 类别月度预算已设为 {_format_money(amount)}"


def check_budget() -> str:
    """检查所有类别的预算执行情况。"""
    budgets = _load_json(BUDGET_FILE, {})
    if not budgets:
        return "📋 尚未设置任何预算。使用 set_budget() 设置吧！"

    expenses = _load_json(EXPENSES_FILE, [])
    current_month = date.today().isoformat()[:7]
    month_expenses = [e for e in expenses if e.get("date", "").startswith(current_month)]

    spent = {}
    for e in month_expenses:
        cat = e.get("category", "其他")
        spent[cat] = spent.get(cat, 0) + e["amount"]

    lines = ["📋 预算执行情况", ""]
    for cat, budget in sorted(budgets.items()):
        actual = round(spent.get(cat, 0), 2)
        ratio = (actual / budget * 100) if budget > 0 else 0
        if ratio > 100:
            status = f"🔴 超出 {ratio - 100:.0f}%！"
        elif ratio > 80:
            status = f"🟡 已用 {ratio:.0f}%"
        else:
            status = f"🟢 {ratio:.0f}%"

        lines.append(f"  [{cat}] 已花 {_format_money(actual)} / {_format_money(budget)}  {status}")

    return "\n".join(lines)


# ============================================================
#  模块2：AA 分账
# ============================================================

def create_bill(event: str, total_amount: float, payer: str) -> dict:
    """创建一笔集体消费账单。"""
    bills = _load_json(BILLS_FILE, [])
    bill = {
        "bill_id": f"BILL-{uuid.uuid4().hex[:4].upper()}",
        "event": event,
        "total_amount": round(total_amount, 2),
        "payer": payer,
        "created_at": _now(),
        "participants": [{"name": payer, "paid": total_amount, "settled": True}],
        "split_amount": 0,
        "settled": False,
    }
    bills.append(bill)
    _save_json(BILLS_FILE, bills)

    print(f"📄 已创建账单 {bill['bill_id']}，总金额 {_format_money(total_amount)}，付款人：{payer}")
    print("   请使用 add_participant() 添加参与者。")
    return bill


def _find_bill(bill_id: str) -> dict:
    """按 bill_id 查找账单。"""
    bills = _load_json(BILLS_FILE, [])
    for b in bills:
        if b["bill_id"] == bill_id:
            return b
    raise ValueError(f"未找到账单：{bill_id}")


def _save_bill(updated: dict) -> None:
    """更新指定账单到文件。"""
    bills = _load_json(BILLS_FILE, [])
    for i, b in enumerate(bills):
        if b["bill_id"] == updated["bill_id"]:
            bills[i] = updated
            break
    _save_json(BILLS_FILE, bills)


def add_participant(bill_id: str, name: str) -> str:
    """向账单添加一位参与者。"""
    bill = _find_bill(bill_id)
    for p in bill["participants"]:
        if p["name"] == name:
            return f"⚠️ {name} 已经是参与者了。"
    bill["participants"].append({"name": name, "paid": 0, "settled": False})
    _save_bill(bill)
    return f"✅ 已添加参与者：{name}"


def add_participants(bill_id: str, names: list[str]) -> str:
    """批量添加参与者。"""
    added = []
    for name in names:
        result = add_participant(bill_id, name)
        if result.startswith("✅"):
            added.append(name)
    return f"✅ 已添加 {len(added)} 位参与者：{', '.join(added)}"


def calculate_split(bill_id: str) -> str:
    """AI 自动计算每人应付金额（支持自定义分账规则）。"""
    bill = _find_bill(bill_id)
    total = bill["total_amount"]
    participants = bill["participants"]
    payer = bill["payer"]

    debtors = [p for p in participants if p["name"] != payer]
    if not debtors:
        return "没有需要分摊的参与者（只有付款人自己）。"

    count = len(debtors)
    per_person = round(total / (count + 1), 2)
    # 真正的舍入差额：total 减去所有人（含付款人）应付之和
    penny_diff = round(total - per_person * (count + 1), 2)

    bill["split_amount"] = per_person
    _save_bill(bill)

    lines = [
        f"💰 账单 {bill['bill_id']}（{bill['event']}）",
        f"总金额：{_format_money(total)}",
        f"参与人数：{len(participants)}人（含付款人 {payer}）",
        f"每人应付：{_format_money(per_person)}",
        "",
        "分摊明细：",
    ]

    for p in debtors:
        lines.append(f"  · {p['name']}：应付 {_format_money(per_person)}  {'✅ 已付清' if p['settled'] else '⏳ 未付'}")

    lines.append(f"\n💡 {payer} 已垫付全部，其他人转给 {payer} 即可。")

    if penny_diff != 0:
        last_amount = round(per_person + penny_diff, 2)
        lines.append(f"\n⚠️ 说明：因除不尽（差额{_format_money(penny_diff)}），{debtors[-1]['name']} 应付 {_format_money(last_amount)}")

    return "\n".join(lines)


def generate_message(bill_id: str, tone: str = "友好") -> str:
    """AI 生成催款消息。"""
    bill = _find_bill(bill_id)
    debtors = [p for p in bill["participants"] if not p["settled"] and p["name"] != bill["payer"]]

    if not debtors:
        return "🎉 所有人都已付清，不需要催款！"

    per_person = bill.get("split_amount", 0)
    if per_person == 0:
        debtor_count = len([p for p in bill["participants"] if p["name"] != bill["payer"]])
        per_person = round(bill["total_amount"] / (debtor_count + 1), 2) if debtor_count > 0 else 0

    debtor_names = "、".join(p["name"] for p in debtors)

    system_prompt = (
        "你是一个贴心的 AA 催款助手。根据语气要求生成催款消息。\n"
        "- 友好：温和礼貌，带 😊 表情\n"
        "- 正式：礼貌得体，适合不熟的人\n"
        "- 幽默：轻松有趣，适合好朋友\n"
        "消息要包含事件名称、金额和收款人姓名。"
    )

    user_prompt = (
        f"事件：{bill['event']}，金额：{per_person}元，收款人：{bill['payer']}，"
        f"欠款人：{debtor_names}，语气：{tone}。"
        "请生成一段催款消息。"
    )

    return _call_deepseek(system_prompt, user_prompt)


def settle_up(bill_id: str, name: str, amount_paid: float) -> str:
    """记录某人已付款。"""
    bill = _find_bill(bill_id)

    for p in bill["participants"]:
        if p["name"] == name:
            p["paid"] = round(amount_paid, 2)
            p["settled"] = True
            _save_bill(bill)

            all_settled = all(pp["settled"] for pp in bill["participants"])
            if all_settled:
                bill["settled"] = True
                _save_bill(bill)
                return f"✅ {name} 已付清 {_format_money(amount_paid)} 🎉 所有参与者都已结清！"

            return f"✅ {name} 已付清 {_format_money(amount_paid)}"

    raise ValueError(f"未在账单 {bill_id} 中找到参与者：{name}")


# ============================================================
#  命令行交互模式
# ============================================================

def _show_help():
    """显示帮助信息。"""
    print("""
📖 AI 消费记账套件 - 帮助
═══════════════════════════════
💳 记一笔：
  午饭花了25            一句话记账（自然语言）
  手动 餐饮 35 必要     手动记录消费

📊 查看与报告：
  看报告 / 今天          查看今日消费汇总
  月报 2026-07           查看月度诊断报告

💰 预算：
  设置餐饮预算1500       设置预算
  检查预算              查看预算执行情况

🤝 AA 分账：
  创建账单 火锅 380 我   创建集体账单
  加 张三、李四、王五     添加参与者
  算账 BILL-XXXX        计算每人应付
  催款 BILL-XXXX 友好    生成催款消息
  结清 BILL-XXXX 张三 95 记录某人已付

❓ 帮助 / help           显示此帮助
  退出 / exit / quit     退出程序
═══════════════════════════════
""")


def _parse_cli_input(text: str):
    """解析命令行输入并执行对应操作。"""
    text = text.strip()
    if not text:
        return

    if text in ("帮助", "help", "h", "？", "?"):
        _show_help()
        return

    if text in ("退出", "exit", "quit", "q"):
        print("👋 再见！记得省钱哦～")
        sys.exit(0)

    # --- AA 分账 ---

    m = re.match(r"创建账单\s+(.+?)\s+(\d+(?:\.\d+)?)\s+(.+)", text)
    if m:
        event = m.group(1).strip()
        amount = float(m.group(2))
        payer = m.group(3).strip()
        bill = create_bill(event, amount, payer)
        print(f"📄 账单编号：{bill['bill_id']}")
        return

    m = re.match(r"加\s+(.+)", text)
    if m:
        names_str = m.group(1).strip()
        names = re.split(r"[、,，\s]+", names_str)
        names = [n.strip() for n in names if n.strip()]
        bills = _load_json(BILLS_FILE, [])
        open_bills = [b for b in bills if not b.get("settled", False)]
        if not open_bills:
            print("⚠️ 没有未结算的账单，请先创建账单。")
            return
        bill_id = open_bills[-1]["bill_id"]
        result = add_participants(bill_id, names)
        print(result)
        return

    m = re.match(r"算账\s*(BILL-\w+)?", text)
    if m:
        bill_id = m.group(1)
        if not bill_id:
            bills = _load_json(BILLS_FILE, [])
            open_bills = [b for b in bills if not b.get("settled", False)]
            if not open_bills:
                print("⚠️ 没有未结算的账单。")
                return
            bill_id = open_bills[-1]["bill_id"]
        try:
            result = calculate_split(bill_id)
            print(result)
        except ValueError as e:
            print(f"⚠️ {e}")
        return

    m = re.match(r"催款\s*(BILL-\w+)?\s*(友好|正式|幽默)?", text)
    if m:
        bill_id = m.group(1)
        tone = m.group(2) or "友好"
        if not bill_id:
            bills = _load_json(BILLS_FILE, [])
            open_bills = [b for b in bills if not b.get("settled", False)]
            if not open_bills:
                print("⚠️ 没有未结算的账单。")
                return
            bill_id = open_bills[-1]["bill_id"]
        try:
            msg = generate_message(bill_id, tone)
            print(f"\n💬 {msg}\n")
        except ValueError as e:
            print(f"⚠️ {e}")
        return

    m = re.match(r"结清\s*(BILL-\w+)?\s+(.+?)\s+(\d+(?:\.\d+)?)", text)
    if m:
        bill_id = m.group(1)
        name = m.group(2).strip()
        amount = float(m.group(3))
        if not bill_id:
            bills = _load_json(BILLS_FILE, [])
            open_bills = [b for b in bills if not b.get("settled", False)]
            if not open_bills:
                print("⚠️ 没有未结算的账单。")
                return
            bill_id = open_bills[-1]["bill_id"]
        try:
            result = settle_up(bill_id, name, amount)
            print(result)
        except ValueError as e:
            print(f"⚠️ {e}")
        return

    # --- 预算 ---

    m = re.match(r"设置(.+?)预算\s*(\d+(?:\.\d+)?)", text)
    if m:
        category = m.group(1).strip()
        amount = float(m.group(2))
        result = set_budget(category, amount)
        print(result)
        return

    if text in ("检查预算", "查看预算", "预算检查"):
        result = check_budget()
        print(result)
        return

    # --- 查看报告 ---

    if text in ("看报告", "今天", "今日", "今日汇总"):
        result = get_daily_summary()
        print(result)
        return

    m = re.match(r"月报\s*(\d{4}-\d{2})?", text)
    if m:
        month = m.group(1) or ""
        result = get_monthly_report(month)
        print(result)
        return

    # --- 手动记账 ---

    m = re.match(r"手动\s+(.+?)\s+(\d+(?:\.\d+)?)\s*(必要|想要|冲动)?", text)
    if m:
        category = m.group(1).strip()
        amount = float(m.group(2))
        necessity = m.group(3) or "想要"
        entry = classify_expense(amount, category, necessity)
        print(f"📝 已记录：{category} {_format_money(entry['amount'])}（{necessity}）")
        return

    # --- 一句话记账（兜底） ---

    try:
        entry = log_expense(text)
        print(
            f"📝 已记录：{entry['category']}-{entry['item']} {_format_money(entry['amount'])}"
        )
    except ValueError as e:
        print(f"⚠️ {e}")
        print("   输入 '帮助' 查看可用命令，或重新描述你的消费。")


def run_expense_tracker():
    """消费记账主入口（供 main.py 调用）"""
    print("=" * 50)
    print("  💰 AI 消费记账套件 v1.0")
    print("  智能记账 + 消费诊断 + AA 分账 + 催款消息")
    print("=" * 50)
    print("  输入 '帮助' 查看命令列表，'退出' 结束程序。")
    print()

    while True:
        try:
            text = input("💰 > ").strip()
            _parse_cli_input(text)
            print()
        except KeyboardInterrupt:
            print("\n👋 再见！")
            break
        except Exception as e:
            print(f"⚠️ 出错了：{e}")
            print()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--mode" and len(sys.argv) > 2 and sys.argv[2] == "api":
        print("API 模式已就绪，可通过 import 调用各函数。")
    else:
        run_expense_tracker()
