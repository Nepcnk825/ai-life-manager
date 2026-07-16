"""
AI饮食管家 (diet_manager) - AI生活管家子模块
=============================================
营养评估 + 饮食推荐 + 搭配建议

从原 ai-diet-manager/scripts/main.py 搬运并适配为独立子模块。

使用:
    python diet_manager.py              # 进入交互模式
    python diet_manager.py --recommend lunch  # 直接获取午餐推荐
"""

import json
import os
import sys
import datetime
import re
from typing import Optional, Dict, List

import requests

from config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_BASE_URL,
    DEEPSEEK_MODEL,
    API_TIMEOUT,
    DATA_DIR,
    PROFILE_FILE,
    MEALS_FILE,
    WEEKLY_FILE,
    NUTRITION_GOALS,
    THINKING_INTENSITY,
    THINKING_ENABLED,
    check_config,
    print_config_status,
)


# ============================================================
# 数据层 - 持久化存储
# ============================================================

def _ensure_data_dir():
    """确保数据目录存在"""
    os.makedirs(DATA_DIR, exist_ok=True)


def _load_json(filepath: str, default: any = None) -> any:
    """从 JSON 文件加载数据"""
    if not os.path.exists(filepath):
        return default if default is not None else {}
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return default if default is not None else {}


def _save_json(filepath: str, data: any) -> bool:
    """保存数据到 JSON 文件"""
    _ensure_data_dir()
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except IOError as e:
        print(f"[错误] 保存文件失败: {e}")
        return False


# ============================================================
# DeepSeek AI 调用
# ============================================================

def _ai_chat(messages: List[Dict], system_prompt: str = "", retries: int = 3) -> Optional[str]:
    """调用 DeepSeek API 进行对话（带重试机制）。"""
    if not DEEPSEEK_API_KEY:
        print("[错误] 未配置 DEEPSEEK_API_KEY，请先配置 API 密钥")
        print("[提示] 参考: references/api_setup.md")
        return None

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }

    url = f"{DEEPSEEK_BASE_URL.rstrip('/')}/v1/chat/completions"

    last_error = None
    for attempt in range(retries):
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        payload = {
            "model": DEEPSEEK_MODEL,
            "messages": full_messages,
            "temperature": 0.7,
            "max_tokens": 1024,
            "reasoning_effort": THINKING_INTENSITY,
            "thinking": {"type": "enabled"},
        }

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=API_TIMEOUT)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except requests.exceptions.Timeout:
            last_error = f"API 请求超时 (第 {attempt+1}/{retries} 次)"
        except requests.exceptions.ConnectionError:
            last_error = f"无法连接到 API 服务器 (第 {attempt+1}/{retries} 次)"
        except requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response is not None else "?"
            if status == 429:
                last_error = f"请求频率限制 (第 {attempt+1}/{retries} 次)"
                if attempt < retries - 1:
                    import time
                    time.sleep(2 ** attempt)
                    continue
            else:
                last_error = f"API 返回 HTTP {status}"
        except (KeyError, json.JSONDecodeError) as e:
            last_error = f"API 响应解析失败: {e}"
            break
        except Exception as e:
            last_error = f"未知错误: {e}"

        if attempt < retries - 1:
            import time
            time.sleep(2 ** attempt)

    print(f"[错误] API 调用失败（已重试 {retries} 次）: {last_error}")
    return None


def _call_ai(prompt: str, context: Optional[Dict] = None, temperature: float = 0.7) -> Optional[str]:
    """封装 AI 单轮对话。"""
    system = "你是一个专业的营养健康助手，精通营养学和膳食搭配。请用中文回答，输出简洁、实用、数据准确。"

    if context:
        context_str = json.dumps(context, ensure_ascii=False)
        user_msg = f"[上下文信息]\n{context_str}\n\n[用户问题]\n{prompt}"
    else:
        user_msg = prompt

    return _ai_chat(
        messages=[{"role": "user", "content": user_msg}],
        system_prompt=system,
    )


# ============================================================
# 业务逻辑函数
# ============================================================

def set_profile(
    height: float = None,
    weight: float = None,
    goal: str = None,
    budget: float = None,
    restrictions: str = None,
) -> Dict:
    """设置用户个人信息。"""
    _ensure_data_dir()

    profile = _load_json(PROFILE_FILE, {})

    if height is None:
        try:
            height = float(input("📏 请输入身高 (cm): ").strip())
        except (ValueError, EOFError):
            print("[错误] 身高输入无效，使用默认值 170cm")
            height = 170.0

    if weight is None:
        try:
            weight = float(input("⚖️  请输入体重 (kg): ").strip())
        except (ValueError, EOFError):
            print("[错误] 体重输入无效，使用默认值 65kg")
            weight = 65.0

    if goal is None:
        goal_map = {"1": "fat_loss", "2": "muscle_gain", "3": "maintain"}
        print("\n🎯 请选择目标:")
        print("  1) 减脂 (fat_loss)")
        print("  2) 增肌 (muscle_gain)")
        print("  3) 维持体重 (maintain)")
        choice = input("请输入编号 (1/2/3): ").strip()
        goal = goal_map.get(choice, "maintain")

    if budget is None:
        try:
            budget = float(input("💰 每日预算 (元): ").strip())
        except (ValueError, EOFError):
            print("[错误] 预算输入无效，使用默认值 30元")
            budget = 30.0

    if restrictions is None:
        restrictions = input("🚫 饮食禁忌（如: 不吃辣, 乳糖不耐, 无，直接回车）: ").strip() or "无"

    bmi = weight / ((height / 100) ** 2)

    profile.update({
        "height": height,
        "weight": weight,
        "goal": goal,
        "budget": budget,
        "restrictions": restrictions,
        "bmi": round(bmi, 1),
        "updated_at": datetime.datetime.now().isoformat(),
    })

    _save_json(PROFILE_FILE, profile)

    print(f"\n✅ 个人信息已保存！")
    print(f"   📏 身高: {height}cm  | ⚖️  体重: {weight}kg")
    print(f"   🎯 目标: {goal}  | BMI: {bmi:.1f}")
    print(f"   💰 预算: {budget}元/天 | 忌口: {restrictions}")

    return profile


def get_profile() -> Optional[Dict]:
    """获取当前用户档案。"""
    profile = _load_json(PROFILE_FILE, {})
    if not profile or "height" not in profile:
        return None
    return profile


def recommend_meal(meal_type: str = "auto") -> Optional[str]:
    """根据当前时间和用户档案推荐饮食方案。"""
    profile = get_profile()
    if profile is None:
        print("[提示] 请先设置个人信息: set_profile")
        return None

    meal_type_lower = meal_type.lower().strip() if meal_type else "auto"
    meal_tags = {"breakfast", "lunch", "dinner", "snack", "早餐", "午餐", "晚餐", "加餐"}
    scene_tags = {"canteen", "takeout", "cook", "食堂", "外卖", "自己做", "宿舍"}

    current_meal = meal_type_lower
    scene = "auto"

    if meal_type_lower in meal_tags or meal_type_lower in ("早餐", "午餐", "晚餐", "加餐"):
        meal_map = {
            "breakfast": "早餐", "午餐": "午餐", "lunch": "午餐",
            "dinner": "晚餐", "晚餐": "晚餐", "snack": "加餐", "加餐": "加餐",
            "早餐": "早餐",
        }
        current_meal = meal_map.get(meal_type_lower, meal_type_lower)
    elif meal_type_lower in scene_tags or meal_type_lower in ("食堂", "外卖", "自己做", "宿舍"):
        scene_map = {
            "canteen": "食堂", "食堂": "食堂", "takeout": "外卖", "外卖": "外卖",
            "cook": "自己做", "自己做": "自己做", "宿舍": "自己做",
        }
        scene = scene_map.get(meal_type_lower, meal_type_lower)
        now = datetime.datetime.now()
        hour = now.hour
        if 5 <= hour < 10:
            current_meal = "早餐"
        elif 10 <= hour < 14:
            current_meal = "午餐"
        elif 14 <= hour < 17:
            current_meal = "加餐"
        else:
            current_meal = "晚餐"
    else:
        now = datetime.datetime.now()
        hour = now.hour
        if 5 <= hour < 10:
            current_meal = "早餐"
        elif 10 <= hour < 14:
            current_meal = "午餐"
        elif 14 <= hour < 17:
            current_meal = "加餐"
        else:
            current_meal = "晚餐"

    current_time = datetime.datetime.now().strftime("%H:%M")

    context = {
        "用户档案": profile,
        "推荐类型": f"{current_meal} ({scene})",
        "当前时间": current_time,
    }

    prompt = (
        f"现在是 {current_time}，用户正在寻求{current_meal}推荐。"
        f"场景是：{scene if scene != 'auto' else '自动判断'}。\n\n"
        f"请根据用户的身体数据和目标，给出具体的{current_meal}建议。\n"
        f"要求：\n"
        f"1. 给出 2-3 种具体可选的搭配方案\n"
        f"2. 每种方案标明预估热量和营养素含量\n"
        f"3. 考虑用户的预算和口味禁忌\n"
        f"4. 给出食材选择的实用建议\n"
        f"5. 用简洁的 Markdown 格式输出"
    )

    print(f"\n🍽️  正在为你推荐{current_meal}方案...")
    result = _call_ai(prompt, context=context)
    return result


def log_meal(description: str = None) -> Optional[Dict]:
    """记录一餐饮食。"""
    if description is None:
        description = input("🍽️  请描述你吃了什么（尽量详细）: ").strip()
        if not description:
            print("[提示] 未输入食物描述，已取消记录")
            return None

    profile = get_profile() or {}

    meal_record = {
        "id": _next_meal_id(),
        "description": description,
        "timestamp": datetime.datetime.now().isoformat(),
        "date": datetime.datetime.now().strftime("%Y-%m-%d"),
    }

    print("\n🔍 AI 正在分析营养数据...")

    context = {
        "用户档案": profile,
        "食物描述": description,
    }

    prompt = (
        f"请分析以下餐食的营养成分：{description}\n\n"
        f"请以 JSON 格式返回以下字段：\n"
        f'{{"calories": 热量值(kcal), "protein": 蛋白质(g), '
        f'"carbs": 碳水化合物(g), "fat": 脂肪(g), '
        f'"score": 营养评分(0-100), '
        f'"analysis": "简短营养分析（1-2句话）", '
        f'"suggestion": "改进建议（1-2句话）"}}\n\n'
        f"注意：只返回 JSON，不要包含其他文字。"
    )

    result_text = _ai_chat(
        messages=[{"role": "user", "content": prompt}],
        system_prompt="你是一个专业的营养分析助手，只返回 JSON 格式数据。",
    )

    nutrition_data = None
    if result_text:
        try:
            json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", result_text, re.DOTALL)
            if json_match:
                nutrition_data = json.loads(json_match.group(1))
            else:
                nutrition_data = json.loads(result_text)
        except (json.JSONDecodeError, ValueError):
            print("[警告] AI 返回格式异常，使用估算值")
            nutrition_data = _estimate_nutrition(description)

    if nutrition_data is None:
        nutrition_data = _estimate_nutrition(description)

    meal_record["nutrition"] = nutrition_data

    meals = _load_json(MEALS_FILE, [])
    meals.append(meal_record)
    _save_json(MEALS_FILE, meals)

    print(f"\n📝 已记录: {description}")
    print(f"\n📊 营养素分析:")
    print(f"  🔥 热量: {nutrition_data.get('calories', '?')} kcal")
    print(f"  🥩 蛋白质: {nutrition_data.get('protein', '?')} g")
    print(f"  🍚 碳水: {nutrition_data.get('carbs', '?')} g")
    print(f"  🧈 脂肪: {nutrition_data.get('fat', '?')} g")
    print(f"\n🎯 营养评分: {nutrition_data.get('score', '?')}/100")

    if nutrition_data.get("analysis"):
        print(f"\n💡 {nutrition_data['analysis']}")
    if nutrition_data.get("suggestion"):
        print(f"📌 建议: {nutrition_data['suggestion']}")

    return meal_record


def _next_meal_id() -> str:
    """生成下一个餐食 ID"""
    meals = _load_json(MEALS_FILE, [])
    if not meals:
        return "M001"
    last_id = meals[-1].get("id", "M000")
    num = int(last_id[1:]) + 1
    return f"M{num:03d}"


def _estimate_nutrition(description: str) -> Dict:
    """当 AI 调用失败时，使用规则估算营养数据。"""
    food_calories = {
        "米饭": 200, "面条": 250, "馒头": 220, "面包": 150,
        "鸡蛋": 70, "鸡肉": 150, "猪肉": 200, "牛肉": 180,
        "鱼": 120, "虾": 80, "豆腐": 100, "牛奶": 120,
        "蔬菜": 50, "水果": 80, "沙拉": 100, "汤": 60,
        "油": 90,
    }

    estimated_total = 500
    for food, cal in food_calories.items():
        if food in description:
            estimated_total += cal
    estimated_total = min(estimated_total, 1500)

    return {
        "calories": estimated_total,
        "protein": round(estimated_total * 0.15 / 4),
        "carbs": round(estimated_total * 0.50 / 4),
        "fat": round(estimated_total * 0.35 / 9),
        "score": 70,
        "analysis": "基于经验估算，数据仅供参考。",
        "suggestion": "建议详细描述食物分量以获得更准确的营养分析。",
    }


def evaluate_nutrition(meal_id: str = None) -> Optional[str]:
    """评估指定餐食或今日所有餐食的营养摄入。"""
    meals = _load_json(MEALS_FILE, [])
    if not meals:
        print("[提示] 还没有饮食记录。请先记录饮食: log <描述>")
        return None

    profile = get_profile()
    today = datetime.datetime.now().strftime("%Y-%m-%d")

    if meal_id:
        target_meals = [m for m in meals if m.get("id") == meal_id]
        if not target_meals:
            print(f"[提示] 未找到餐食 ID: {meal_id}")
            return None
    else:
        target_meals = [m for m in meals if m.get("date") == today]
        if not target_meals:
            print(f"[提示] 今天还没有饮食记录。")
            return None

    total_calories = sum(m.get("nutrition", {}).get("calories", 0) for m in target_meals)
    total_protein = sum(m.get("nutrition", {}).get("protein", 0) for m in target_meals)
    total_carbs = sum(m.get("nutrition", {}).get("carbs", 0) for m in target_meals)
    total_fat = sum(m.get("nutrition", {}).get("fat", 0) for m in target_meals)

    goal_key = profile.get("goal", "maintain") if profile else "maintain"
    goals = NUTRITION_GOALS.get(goal_key, NUTRITION_GOALS["maintain"])

    def _status(value, target_range):
        low, high = target_range
        if value < low * 0.8:
            return "⬆️ 不足"
        elif value > high * 1.2:
            return "⚠️ 超标"
        elif low <= value <= high:
            return "✅ 达标"
        elif value < low:
            return "⬆️ 偏低"
        else:
            return "⚠️ 偏高"

    context = {
        "用户档案": profile,
        "餐食记录": target_meals,
        "累计摄入": {
            "热量": f"{total_calories}kcal ({_status(total_calories, goals['calories'])})",
            "蛋白质": f"{total_protein}g ({_status(total_protein, goals['protein'])})",
            "碳水": f"{total_carbs}g ({_status(total_carbs, goals['carbs'])})",
            "脂肪": f"{total_fat}g ({_status(total_fat, goals['fat'])})",
        },
        "每日目标": {
            "热量范围": f"{goals['calories'][0]}-{goals['calories'][1]} kcal",
            "蛋白质": f"{goals['protein'][0]}-{goals['protein'][1]} g",
            "碳水": f"{goals['carbs'][0]}-{goals['carbs'][1]} g",
            "脂肪": f"{goals['fat'][0]}-{goals['fat'][1]} g",
        },
    }

    print("\n📊 AI 正在生成营养评估...")

    prompt = (
        f"请根据以下用户的今日饮食记录，生成一份专业的营养评估报告。\n\n"
        f"要求：\n"
        f"1. 评估每个营养素的达标情况\n"
        f"2. 给出整体营养评分（0-100）\n"
        f"3. 针对不足或过量给出具体改进建议\n"
        f"4. 如果有多个餐次，分析分布是否合理\n"
        f"5. 用 Markdown 格式输出，简洁清晰"
    )

    context["餐食记录"] = [
        {
            "id": m.get("id"),
            "描述": m.get("description"),
            "时间": m.get("timestamp", ""),
            "营养": m.get("nutrition", {}),
        }
        for m in target_meals
    ]

    result = _call_ai(prompt, context=context)
    return result


def adjust_plan() -> Optional[str]:
    """根据今天已记录的饮食，调整明天的推荐方案。"""
    meals = _load_json(MEALS_FILE, [])
    profile = get_profile()

    if not profile:
        print("[提示] 请先设置个人信息: set_profile")
        return None

    today = datetime.datetime.now().strftime("%Y-%m-%d")
    today_meals = [m for m in meals if m.get("date") == today]

    if not today_meals:
        print("[提示] 今天还没有饮食记录。记录饮食后再调整更准确。")
        today_meals = []

    total_calories = sum(m.get("nutrition", {}).get("calories", 0) for m in today_meals)
    total_protein = sum(m.get("nutrition", {}).get("protein", 0) for m in today_meals)
    total_carbs = sum(m.get("nutrition", {}).get("carbs", 0) for m in today_meals)
    total_fat = sum(m.get("nutrition", {}).get("fat", 0) for m in today_meals)

    goal_key = profile.get("goal", "maintain")
    goals = NUTRITION_GOALS.get(goal_key, NUTRITION_GOALS["maintain"])

    context = {
        "用户档案": profile,
        "今日摄入": {
            "热量": f"{total_calories} kcal",
            "蛋白质": f"{total_protein} g",
            "碳水": f"{total_carbs} g",
            "脂肪": f"{total_fat} g",
        },
        "每日目标": {
            "热量": f"{goals['calories'][0]}-{goals['calories'][1]} kcal",
            "蛋白质": f"{goals['protein'][0]}-{goals['protein'][1]} g",
            "碳水": f"{goals['carbs'][0]}-{goals['carbs'][1]} g",
            "脂肪": f"{goals['fat'][0]}-{goals['fat'][1]} g",
        },
        "已记录餐次": len(today_meals),
    }

    print("\n🔄 AI 正在根据今日饮食调整明日计划...")

    prompt = (
        f"根据用户今天的饮食摄入和目标对比，请给出明天的饮食调整方案。\n\n"
        f"要求：\n"
        f"1. 如果今天某种营养素不足，明天如何补充\n"
        f"2. 如果今天某种营养素过量，明天如何控制\n"
        f"3. 给出明日的三餐搭配建议\n"
        f"4. 考虑用户的预算和口味\n"
        f"5. 用简洁的 Markdown 格式输出"
    )

    result = _call_ai(prompt, context=context)
    return result


def get_weekly_report() -> Optional[str]:
    """生成过去 7 天的营养摄入报告。"""
    meals = _load_json(MEALS_FILE, [])
    profile = get_profile()

    if not meals:
        print("[提示] 还没有饮食记录。记录几天饮食后再查看周报。")
        return None

    week_ago = (datetime.datetime.now() - datetime.timedelta(days=7)).strftime("%Y-%m-%d")
    week_meals = [m for m in meals if m.get("date", "") >= week_ago]

    if not week_meals:
        print("[提示] 过去 7 天没有饮食记录。")
        return None

    daily_data = {}
    for meal in week_meals:
        date = meal.get("date", "")
        if date not in daily_data:
            daily_data[date] = {"meals": [], "total_calories": 0, "total_protein": 0,
                                "total_carbs": 0, "total_fat": 0}
        nutrition = meal.get("nutrition", {})
        daily_data[date]["meals"].append(meal.get("description", ""))
        daily_data[date]["total_calories"] += nutrition.get("calories", 0)
        daily_data[date]["total_protein"] += nutrition.get("protein", 0)
        daily_data[date]["total_carbs"] += nutrition.get("carbs", 0)
        daily_data[date]["total_fat"] += nutrition.get("fat", 0)

    goal_key = profile.get("goal", "maintain") if profile else "maintain"
    goals = NUTRITION_GOALS.get(goal_key, NUTRITION_GOALS["maintain"])

    context = {
        "用户档案": profile,
        "每日目标": {
            "热量": f"{goals['calories'][0]}-{goals['calories'][1]} kcal",
            "蛋白质": f"{goals['protein'][0]}-{goals['protein'][1]} g",
        },
        "每日数据": daily_data,
        "记录天数": f"{len(daily_data)}天",
    }

    print("\n📊 AI 正在生成周度营养报告...")

    prompt = (
        f"请根据用户过去一周的饮食数据，生成周度营养报告。\n\n"
        f"要求：\n"
        f"1. 按日期列出每日饮食概要\n"
        f"2. 统计一周平均每日热量/蛋白质/碳水/脂肪\n"
        f"3. 给出趋势分析（哪些天控制得好，哪些天需要改进）\n"
        f"4. 给出综合评分（0-100）\n"
        f"5. 给出一周改进建议\n"
        f"6. 用 Markdown 格式输出"
    )

    result = _call_ai(prompt, context=context)
    return result


def quick_tip() -> Optional[str]:
    """获取一个今天的健康饮食小建议。"""
    profile = get_profile()
    now = datetime.datetime.now()
    hour = now.hour

    time_advice = ""
    if 5 <= hour < 10:
        time_advice = "早上好！"
    elif 10 <= hour < 14:
        time_advice = "中午好！"
    elif 14 <= hour < 18:
        time_advice = "下午好！别忘了补充水分。"
    else:
        time_advice = "晚上好！建议晚餐清淡一些。"

    context = {"用户档案": profile, "当前时间": now.strftime("%H:%M")} if profile else {}

    print("\n💡 获取今日小贴士...")

    prompt = (
        f"{time_advice}\n"
        f"请给出一条针对 {'减脂/健康饮食' if profile and profile.get('goal') == 'fat_loss' else '健康饮食'}"
        f"的今日实用小贴士。\n"
        f"要求：\n"
        f"1. 简洁实用（1-2句话）\n"
        f"2. 有具体可操作的建议\n"
        f"3. 适合学生/年轻人在学校环境中实施"
    )

    result = _call_ai(prompt, context=context)
    if not result:
        tips = [
            "餐前喝一杯水，能有效减少进食量。",
            "吃饭顺序：先喝汤 → 吃蔬菜 → 吃蛋白质 → 最后吃主食。",
            "把餐具换成小一号的，能不知不觉减少20%的进食量。",
            "每天保证7-8小时睡眠，睡眠不足会影响代谢。",
            "吃水果代替甜点，既满足甜食欲望又补充维生素。",
            "走路去食堂，饭后散步10分钟，有助于消化。",
            "选择杂粮饭代替白米饭，饱腹感更强。",
            "每周安排2次30分钟的运动，效果更佳。",
            "早餐一定要吃好，蛋白质和碳水都要有。",
            "少喝含糖饮料，一杯奶茶≈300-400kcal。",
        ]
        import random
        result = f"💡 {random.choice(tips)}"

    return result


def show_help():
    """显示帮助信息"""
    help_text = """
╔══════════════════════════════════════════════════╗
║            🥗  AI 饮食管家 - 使用帮助            ║
╚══════════════════════════════════════════════════╝

📋 可用命令:

  [个人信息]
    set_profile      设置/修改个人信息 (身高/体重/目标/预算/忌口)
    profile          查看当前个人信息

  [饮食推荐]
    recommend        自动推荐当前餐次
    recommend lunch  推荐午餐 (可选: breakfast/lunch/dinner/snack)
    recommend canteen 推荐食堂方案 (可选: takeout/cook)

  [饮食记录与评估]
    log <描述>       记录一餐饮食 (如: log 一碗牛肉面)
    evaluate         评估今日营养摄入
    evaluate M001    评估指定餐次 (使用餐食ID)

  [调整与报告]
    adjust           根据今天饮食调整明日计划
    report           查看周度营养报告

  [实用工具]
    tip              获取今日健康小贴士
    help             显示此帮助信息
    exit / quit      退出程序

💡 提示:
  1. 先使用 set_profile 设置个人信息，以获得个性化建议
  2. 每次用餐后使用 log 记录，积累数据后评估更准确
  3. 用 recommend 获取食堂搭配方案，省钱又健康
"""
    print(help_text)


# ============================================================
# 交互模式主循环
# ============================================================

def interactive_mode():
    """启动命令行交互模式"""
    print("\n" + "=" * 54)
    print("   🥗  AI 饮食管家 — 你的智能营养助手")
    print("=" * 54)

    config_ok = print_config_status()
    if not config_ok:
        print("[提示] 部分功能需要 API 密钥才能正常工作。")
        print("[提示] 输入 help 查看可用命令")

    profile = get_profile()
    if profile:
        name_note = f"欢迎回来！当前目标: {profile.get('goal', '未设置')} | BMI: {profile.get('bmi', '?')}"
        print(f"   👋 {name_note}")
    else:
        print("   👋 欢迎首次使用！建议先输入 set_profile 设置个人信息")

    print("-" * 54)

    while True:
        try:
            cmd_line = input("\n🥗 > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 再见！记得健康饮食哦~")
            break

        if not cmd_line:
            continue

        parts = cmd_line.split(maxsplit=1)
        command = parts[0].lower()
        argument = parts[1].strip() if len(parts) > 1 else ""

        if command in ("exit", "quit", "q"):
            print("👋 再见！记得健康饮食哦~")
            break

        elif command == "help" or command == "h":
            show_help()

        elif command == "set_profile" or command == "set":
            set_profile()

        elif command == "profile":
            p = get_profile()
            if p:
                print("\n📋 当前个人信息:")
                for k, v in p.items():
                    print(f"  {k}: {v}")
            else:
                print("[提示] 个人信息未设置，请使用 set_profile 设置")

        elif command == "recommend" or command == "rec":
            result = recommend_meal(argument)
            if result:
                print(f"\n{result}")

        elif command == "log":
            if argument:
                log_meal(argument)
            else:
                log_meal()

        elif command == "evaluate" or command == "eval":
            result = evaluate_nutrition(argument if argument else None)
            if result:
                print(f"\n{result}")

        elif command == "adjust":
            result = adjust_plan()
            if result:
                print(f"\n{result}")

        elif command == "report":
            result = get_weekly_report()
            if result:
                print(f"\n{result}")

        elif command == "tip":
            result = quick_tip()
            if result:
                print(f"\n{result}")

        else:
            print(f"[提示] 未知命令: {command}")
            print("[提示] 输入 help 查看可用命令")


# ============================================================
# 主入口
# ============================================================

def run_diet_manager():
    """饮食管家主入口（供 main.py 调用）"""
    if len(sys.argv) > 1:
        args = sys.argv[1:]

        if args[0] == "--recommend" or args[0] == "-r":
            meal_type = args[1] if len(args) > 1 else "auto"
            result = recommend_meal(meal_type)
            if result:
                print(result)
        elif args[0] == "--log" or args[0] == "-l":
            description = " ".join(args[1:]) if len(args) > 1 else None
            log_meal(description)
        elif args[0] == "--evaluate" or args[0] == "-e":
            meal_id = args[1] if len(args) > 1 else None
            result = evaluate_nutrition(meal_id)
            if result:
                print(result)
        elif args[0] == "--report":
            result = get_weekly_report()
            if result:
                print(result)
        elif args[0] == "--tip":
            result = quick_tip()
            if result:
                print(result)
        elif args[0] == "--set-profile":
            set_profile()
        elif args[0] == "--help" or args[0] == "-h":
            show_help()
        else:
            print(f"[错误] 未知参数: {args[0]}")
            print("用法: python diet_manager.py [--recommend <餐次>] [--log <描述>] [--evaluate] [--report] [--tip] [--set-profile] [--help]")
    else:
        interactive_mode()


if __name__ == "__main__":
    run_diet_manager()
