"""
AI 旅行规划师 (travel_planner) - AI生活管家子模块
===================================================
行程规划 + 预算管理 + 注意事项 + 目的地推荐

从原 ai-travel-planner/scripts/main.py 搬运并适配为独立子模块。
适配说明：统一使用共享 config 中的 DEEPSEEK_API_KEY 等命名。

使用:
    python travel_planner.py             # 进入交互模式
    python travel_planner.py --help      # 查看帮助
"""

import os
import sys
import json
import uuid
import argparse
from datetime import datetime
from typing import Optional

import requests
from dotenv import load_dotenv

from config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_BASE_URL,
    DEEPSEEK_MODEL,
    API_TIMEOUT,
    DATA_DIR,
    THINKING_INTENSITY,
    THINKING_ENABLED,
    validate_config,
)


# ============================================================
#  数据层：JSON 文件存储
# ============================================================


def _ensure_data_dir():
    """确保数据存储目录存在。"""
    os.makedirs(DATA_DIR, exist_ok=True)


def _trip_path(trip_id: str) -> str:
    """返回指定 trip_id 对应的 JSON 文件路径。"""
    return os.path.join(DATA_DIR, f"{trip_id}.json")


def _load_trip(trip_id: str) -> dict:
    """从 JSON 文件加载旅行计划数据。"""
    path = _trip_path(trip_id)
    if not os.path.exists(path):
        raise FileNotFoundError(f"未找到旅行计划：{trip_id}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_trip(data: dict):
    """将旅行计划数据保存到 JSON 文件。"""
    _ensure_data_dir()
    path = _trip_path(data["trip_id"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _generate_trip_id() -> str:
    """生成唯一的旅行计划 ID。"""
    date_str = datetime.now().strftime("%Y%m%d")
    short_uuid = uuid.uuid4().hex[:6]
    return f"trip_{date_str}_{short_uuid}"


# ============================================================
#  AI 层：调用 DeepSeek API
# ============================================================


def _call_deepseek(prompt: str, system_prompt: str = None) -> str:
    """调用 DeepSeek API 进行文本生成。"""
    valid, msg = validate_config()
    if not valid:
        raise ValueError(msg)

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 4096,
        "reasoning_effort": THINKING_INTENSITY,
        "thinking": {"type": "enabled"},
    }

    try:
        resp = requests.post(
            f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=API_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except requests.exceptions.Timeout:
        raise ConnectionError("API 请求超时，请检查网络连接或稍后重试。")
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code
        if status == 401:
            raise ConnectionError("API Key 无效或已过期，请检查配置。")
        elif status == 429:
            raise ConnectionError("API 请求频率过高，请稍后重试。")
        else:
            raise ConnectionError(f"API 返回错误 (HTTP {status}): {e.response.text}")
    except requests.exceptions.ConnectionError:
        raise ConnectionError("无法连接到 API 服务器，请检查网络连接。")
    except (KeyError, json.JSONDecodeError) as e:
        raise ConnectionError(f"API 返回数据格式异常: {e}")


_SYSTEM_ITINERARY = """你是一位专业的旅行规划师。你的任务是生成详细、合理、有趣的旅行行程规划。

要求：
1. 按天输出，每一天包含上午、下午、晚上三个时段
2. 每个时段包含：地点、活动描述、预估费用（元）
3. 结合用户偏好考虑节奏（不赶/慢慢逛/穷游/带老人小孩等）
4. 推荐当地特色美食
5. 输出格式为 JSON 数组，格式严格如下：
[
  {
    "day": 1,
    "date": "第1天",
    "periods": [
      {"time": "上午", "place": "地点名", "activity": "活动描述", "cost": 金额},
      {"time": "下午", "place": "地点名", "activity": "活动描述", "cost": 金额},
      {"time": "晚上", "place": "地点名", "activity": "活动描述", "cost": 金额}
    ]
  }
]
6. 只在最终结果中输出 JSON，不要输出其他文字。"""

_SYSTEM_BUDGET = """你是一位旅行财务顾问。根据用户的旅行计划生成详细的预算明细。

要求：
1. 分类包含：交通（大交通+市内交通）、住宿、餐饮、门票/娱乐、购物/其他、备用金
2. 每个分类要有简要说明
3. 总预算要与用户设定的预算大致匹配
4. 备用金建议占总预算的10-15%
5. 输出格式为 JSON，格式如下：
{
  "交通": {"amount": 金额, "note": "说明"},
  "住宿": {"amount": 金额, "note": "说明"},
  "餐饮": {"amount": 金额, "note": "说明"},
  "门票": {"amount": 金额, "note": "说明"},
  "购物": {"amount": 金额, "note": "说明"},
  "备用金": {"amount": 金额, "note": "说明"},
  "总计": 总金额
}
6. 只在最终结果中输出 JSON，不要输出其他文字。"""

_SYSTEM_PREPARATION = """你是一位旅行准备顾问。根据目的地列出出发前需要准备的事项。

要求：
1. 证件类（身份证、护照、签证等）
2. 天气与穿搭建议
3. 必备药品
4. 电子设备（充电器、充电宝等）
5. 其他注意事项
6. 输出格式为 JSON 数组，每个元素包含 category 和 items 字段：
[
  {"category": "证件类", "items": ["身份证", "护照"]},
  {"category": "穿搭建议", "items": ["薄外套", "舒适运动鞋"]}
]
7. 只在最终结果中输出 JSON，不要输出其他文字。"""

_SYSTEM_TIPS = """你是一位当地旅行达人。根据目的地提供旅行注意事项和避坑建议。

要求：
1. 当地风俗与禁忌
2. 安全提醒
3. 常见消费陷阱
4. 最佳旅行时间
5. 特色美食推荐
6. 交通出行建议
7. 输出格式为 JSON，包含 category 和 content 字段：
[
  {"category": "风俗禁忌", "content": "内容描述"},
  {"category": "安全提醒", "content": "内容描述"}
]
8. 只在最终结果中输出 JSON，不要输出其他文字。"""


# ============================================================
#  核心功能
# ============================================================


def set_trip(
    destination: str,
    days: int,
    budget: float,
    preferences: str = "",
) -> dict:
    """设置旅行基本信息，创建一个新的旅行计划。"""
    trip_data = {
        "trip_id": _generate_trip_id(),
        "destination": destination,
        "days": days,
        "budget": budget,
        "preferences": preferences,
        "created_at": datetime.now().isoformat(),
        "itinerary": [],
        "budget_detail": {},
        "preparation": [],
        "notes": [],
    }
    _save_trip(trip_data)
    print(f"✅ 已创建旅行计划！ID: {trip_data['trip_id']}")
    return trip_data


def generate_itinerary(trip_id: str) -> list:
    """AI 生成每日详细行程。"""
    trip = _load_trip(trip_id)

    prompt = (
        f"请为以下旅行生成详细行程规划：\n"
        f"目的地：{trip['destination']}\n"
        f"天数：{trip['days']}天\n"
        f"总预算：{trip['budget']}元\n"
        f"个人偏好：{trip['preferences'] or '无特殊偏好'}\n"
    )

    print(f"🤔 正在为 {trip['destination']} 生成行程...")
    try:
        result = _call_deepseek(prompt, _SYSTEM_ITINERARY)
        itinerary = json.loads(result)
        trip["itinerary"] = itinerary
        _save_trip(trip)
        print(f"✅ 行程已生成！共 {len(itinerary)} 天行程。")
        return itinerary
    except json.JSONDecodeError:
        print("⚠️ AI 返回的行程格式异常，已保存原始文本。")
        trip["itinerary_raw"] = result
        _save_trip(trip)
        return result
    except (ValueError, ConnectionError) as e:
        print(f"❌ 生成行程失败：{e}")
        return []


def generate_budget(trip_id: str) -> dict:
    """生成预算明细。"""
    trip = _load_trip(trip_id)

    prompt = (
        f"请为以下旅行生成预算明细：\n"
        f"目的地：{trip['destination']}\n"
        f"天数：{trip['days']}天\n"
        f"总预算：{trip['budget']}元\n"
        f"行程：{json.dumps(trip.get('itinerary', []), ensure_ascii=False)}\n"
    )

    print("💰 正在生成预算明细...")
    try:
        result = _call_deepseek(prompt, _SYSTEM_BUDGET)
        budget_detail = json.loads(result)
        trip["budget_detail"] = budget_detail
        _save_trip(trip)
        print("✅ 预算明细已生成！")
        return budget_detail
    except json.JSONDecodeError:
        print("⚠️ AI 返回的预算格式异常，已保存原始文本。")
        trip["budget_detail_raw"] = result
        _save_trip(trip)
        return {}
    except (ValueError, ConnectionError) as e:
        print(f"❌ 生成预算失败：{e}")
        return {}


def add_note(trip_id: str, note: str):
    """添加个人备注到旅行计划。"""
    trip = _load_trip(trip_id)
    note_entry = {
        "timestamp": datetime.now().isoformat(),
        "content": note,
    }
    trip["notes"].append(note_entry)
    _save_trip(trip)
    print(f"✅ 备注已添加！({len(trip['notes'])} 条备注)")


def check_preparation(trip_id: str) -> list:
    """AI 列出出发前需要准备的事项。"""
    trip = _load_trip(trip_id)

    prompt = (
        f"请为以下旅行列出出发前准备事项：\n"
        f"目的地：{trip['destination']}\n"
        f"天数：{trip['days']}天\n"
    )

    print("📋 正在生成出发前准备清单...")
    try:
        result = _call_deepseek(prompt, _SYSTEM_PREPARATION)
        preparation = json.loads(result)
        trip["preparation"] = preparation
        _save_trip(trip)
        print("✅ 准备清单已生成！")
        return preparation
    except json.JSONDecodeError:
        print("⚠️ AI 返回的准备清单格式异常，已保存原始文本。")
        trip["preparation_raw"] = result
        _save_trip(trip)
        return []
    except (ValueError, ConnectionError) as e:
        print(f"❌ 生成准备清单失败：{e}")
        return []


def get_tips(destination: str) -> list:
    """获取目的地的旅行注意事项和避坑建议。"""
    prompt = f"请提供 {destination} 的旅行注意事项和避坑建议。"

    print(f"💡 正在查询 {destination} 的旅行贴士...")
    try:
        result = _call_deepseek(prompt, _SYSTEM_TIPS)
        tips = json.loads(result)
        return tips
    except json.JSONDecodeError:
        print("⚠️ AI 返回的贴士格式异常，以下为原始内容：")
        print(result)
        return []
    except (ValueError, ConnectionError) as e:
        print(f"❌ 获取贴士失败：{e}")
        return []


def list_trips() -> list:
    """列出所有已保存的旅行计划。"""
    _ensure_data_dir()
    trips = []
    for fname in os.listdir(DATA_DIR):
        if fname.endswith(".json") and fname.startswith("trip_"):
            path = os.path.join(DATA_DIR, fname)
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            trips.append({
                "trip_id": data.get("trip_id", fname.replace(".json", "")),
                "destination": data.get("destination", "未知"),
                "days": data.get("days", 0),
                "created_at": data.get("created_at", ""),
            })
    return trips


def show_trip(trip_id: str):
    """展示旅行计划的完整信息。"""
    trip = _load_trip(trip_id)

    print(f"\n{'='*50}")
    print(f"🗺️  旅行计划: {trip_id}")
    print(f"{'='*50}")
    print(f"目的地: {trip['destination']}")
    print(f"天数: {trip['days']} 天")
    print(f"预算: {trip['budget']} 元")
    print(f"偏好: {trip['preferences'] or '无'}")
    print(f"创建时间: {trip.get('created_at', '未知')}")

    if trip.get("itinerary"):
        print(f"\n📅 行程安排:")
        for day in trip["itinerary"]:
            print(f"  --- 第 {day['day']} 天 ---")
            for period in day.get("periods", []):
                print(f"    {period['time']}: {period['place']} - {period['activity']} (约{period['cost']}元)")

    if trip.get("budget_detail"):
        print(f"\n💰 预算明细:")
        for key, val in trip["budget_detail"].items():
            if isinstance(val, dict):
                print(f"  {key}: {val['amount']}元 - {val.get('note', '')}")
            else:
                print(f"  {key}: {val}元")

    if trip.get("preparation"):
        print(f"\n📋 出发前准备:")
        for item in trip["preparation"]:
            if isinstance(item, dict):
                cat = item.get("category", "")
                items = item.get("items", [])
                print(f"  {cat}: {', '.join(items)}")

    if trip.get("notes"):
        print(f"\n📝 个人备注:")
        for note in trip["notes"]:
            ts = note.get("timestamp", "")[:16]
            content = note.get("content", "")
            print(f"  [{ts}] {content}")

    print()


# ============================================================
#  命令行交互模式
# ============================================================


def interactive_mode():
    """进入命令行交互模式，用户通过菜单选择各项功能。"""
    print()
    print("🌟" + "=" * 46 + "🌟")
    print("  欢迎使用 AI 旅行规划师！")
    print("  让我帮你规划完美的旅行 ✈️")
    print("🌟" + "=" * 46 + "🌟")

    current_trip_id: Optional[str] = None

    while True:
        print()
        print("╔══════════════════════════════╗")
        print("║        📋 主菜单             ║")
        print("╠══════════════════════════════╣")
        print("║ 1. 新建旅行计划              ║")
        print("║ 2. 生成行程                  ║")
        print("║ 3. 生成预算明细              ║")
        print("║ 4. 出发前准备清单            ║")
        print("║ 5. 添加个人备注              ║")
        print("║ 6. 查看旅行计划              ║")
        print("║ 7. 目的地贴士                ║")
        print("║ 8. 列出所有计划              ║")
        print("║ 9. 切换计划                  ║")
        print("║ 0. 退出程序                  ║")
        print("╚══════════════════════════════╝")
        print(f"当前计划: {current_trip_id or '（未选择）'}")
        print()

        choice = input("🗺️ > 请选择操作 [0-9]: ").strip()

        if choice == "0":
            print("感谢使用 AI 旅行规划师，旅途愉快！👋")
            break

        elif choice == "1":
            dest = input("目的地: ").strip()
            if not dest:
                print("❌ 目的地不能为空！")
                continue
            try:
                days = int(input("天数: ").strip())
            except ValueError:
                print("❌ 天数请输入数字！")
                continue
            try:
                budget = float(input("总预算(元): ").strip())
            except ValueError:
                print("❌ 预算请输入数字！")
                continue
            pref = input("偏好（可选，如：爱吃/爱逛/带老人等）: ").strip()
            trip = set_trip(dest, days, budget, pref)
            current_trip_id = trip["trip_id"]

        elif choice == "2":
            if not current_trip_id:
                print("❌ 请先新建或切换到一个旅行计划！")
                continue
            generate_itinerary(current_trip_id)

        elif choice == "3":
            if not current_trip_id:
                print("❌ 请先新建或切换到一个旅行计划！")
                continue
            generate_budget(current_trip_id)

        elif choice == "4":
            if not current_trip_id:
                print("❌ 请先新建或切换到一个旅行计划！")
                continue
            prep = check_preparation(current_trip_id)
            if prep:
                print("\n📋 出发前准备清单:")
                for item in prep:
                    if isinstance(item, dict):
                        print(f"\n  【{item.get('category', '')}】")
                        for i in item.get("items", []):
                            print(f"    ☐ {i}")

        elif choice == "5":
            if not current_trip_id:
                print("❌ 请先新建或切换到一个旅行计划！")
                continue
            note = input("请输入备注内容: ").strip()
            if note:
                add_note(current_trip_id, note)
            else:
                print("❌ 备注内容不能为空！")

        elif choice == "6":
            if not current_trip_id:
                print("❌ 请先新建或切换到一个旅行计划！")
                continue
            try:
                show_trip(current_trip_id)
            except FileNotFoundError as e:
                print(f"❌ {e}")

        elif choice == "7":
            dest = input("输入目的地名称: ").strip()
            if not dest:
                print("❌ 目的地不能为空！")
                continue
            tips = get_tips(dest)
            if tips:
                print(f"\n💡 {dest} 旅行贴士:")
                for tip in tips:
                    if isinstance(tip, dict):
                        print(f"\n  【{tip.get('category', '')}】")
                        print(f"    {tip.get('content', '')}")

        elif choice == "8":
            trips = list_trips()
            if not trips:
                print("暂无旅行计划。")
            else:
                print(f"\n📂 共 {len(trips)} 个旅行计划:")
                for t in trips:
                    created = t.get("created_at", "")[:10] if t.get("created_at") else ""
                    print(f"  {t['trip_id']} | {t['destination']} | {t['days']}天 | {created}")

        elif choice == "9":
            trips = list_trips()
            if not trips:
                print("暂无旅行计划。请先创建。")
                continue
            print("可用的旅行计划：")
            for i, t in enumerate(trips, 1):
                print(f"  {i}. {t['trip_id']} - {t['destination']} {t['days']}天")
            try:
                idx = int(input("选择编号: ").strip()) - 1
                if 0 <= idx < len(trips):
                    current_trip_id = trips[idx]["trip_id"]
                    print(f"✅ 已切换到: {current_trip_id}")
                else:
                    print("❌ 编号超出范围！")
            except ValueError:
                print("❌ 请输入数字！")

        else:
            print("❌ 无效选择，请输入 0-9。")


# ============================================================
#  入口
# ============================================================


def run_travel_planner():
    """旅行规划主入口（供 main.py 调用）"""
    parser = argparse.ArgumentParser(
        description="AI 旅行规划师 - 智能旅行计划生成工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python travel_planner.py                      # 交互模式
  python travel_planner.py --set "大理" 4 3000  # 快速创建计划
  python travel_planner.py --tips "成都"        # 查询目的地贴士
        """,
    )
    parser.add_argument("--set", nargs=3, metavar=("DEST", "DAYS", "BUDGET"),
                        help="快速设置旅行: 目的地 天数 预算")
    parser.add_argument("--prefs", metavar="PREFERENCES",
                        help="偏好设置（与 --set 配合使用）")
    parser.add_argument("--tips", metavar="DESTINATION",
                        help="查询目的地贴士")
    parser.add_argument("--list", action="store_true",
                        help="列出所有旅行计划")

    args = parser.parse_args()

    try:
        valid, msg = validate_config()
        if not valid:
            print(f"⚠️  {msg}")
            print("部分功能（AI 生成）将不可用。继续使用基础功能...\n")
    except Exception:
        pass

    if args.set:
        dest, days_str, budget_str = args.set
        try:
            days = int(days_str)
            budget = float(budget_str)
        except ValueError:
            print("❌ 天数和预算必须为数字。")
            sys.exit(1)
        prefs = args.prefs or ""
        trip = set_trip(dest, days, budget, prefs)
        print(f"提示: 使用 python travel_planner.py 进入交互模式查看更多操作。")
    elif args.tips:
        tips = get_tips(args.tips)
        if tips:
            print(f"\n💡 {args.tips} 旅行贴士:")
            for tip in tips:
                if isinstance(tip, dict):
                    print(f"\n  【{tip.get('category', '')}】")
                    print(f"    {tip.get('content', '')}")
    elif args.list:
        trips = list_trips()
        if not trips:
            print("暂无旅行计划。")
        else:
            print(f"📂 共 {len(trips)} 个旅行计划:")
            for t in trips:
                created = t.get("created_at", "")[:10] if t.get("created_at") else ""
                print(f"  {t['trip_id']} | {t['destination']} | {t['days']}天 | {created}")
    else:
        interactive_mode()


if __name__ == "__main__":
    run_travel_planner()
