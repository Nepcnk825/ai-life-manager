"""
AI穿搭顾问 (wardrobe_advisor) - AI生活管家子模块
=================================================
衣橱管理 + 每日搭配 + 购物建议 + 场景穿搭方案

从原 ai-wardrobe-advisor/scripts/main.py 搬运并适配为独立子模块。

使用:
    python wardrobe_advisor.py          # 启动交互式CLI
    python wardrobe_advisor.py -i       # 启动交互式CLI
"""

import json
import os
import sys
import argparse
from typing import Optional

import requests

from config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_BASE_URL,
    DEEPSEEK_MODEL,
    WARDROBE_DATA_FILE,
    APP_NAME,
    THINKING_INTENSITY,
    THINKING_ENABLED,
)


# =============================================================================
# 数据层：衣橱 JSON 读写
# =============================================================================

def _ensure_data_dir() -> None:
    """确保数据目录存在。"""
    data_dir = os.path.dirname(WARDROBE_DATA_FILE)
    if data_dir and not os.path.exists(data_dir):
        os.makedirs(data_dir, exist_ok=True)


def _load_wardrobe() -> list[dict]:
    """从 JSON 文件加载衣橱数据。"""
    _ensure_data_dir()
    if not os.path.exists(WARDROBE_DATA_FILE):
        return []
    with open(WARDROBE_DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_wardrobe(items: list[dict]) -> None:
    """将衣橱数据保存到 JSON 文件。"""
    _ensure_data_dir()
    with open(WARDROBE_DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


# =============================================================================
# AI 调用层：DeepSeek API
# =============================================================================

def _call_deepseek(system_prompt: str, user_message: str) -> str:
    """调用 DeepSeek Chat API。"""
    if not DEEPSEEK_API_KEY:
        raise ValueError(
            "未配置 DEEPSEEK_API_KEY。请创建 .env 文件或在环境变量中设置。\n"
            "参考 scripts/.env.example 或 references/api_setup.md"
        )

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "temperature": 0.7,
        "max_tokens": 2048,
        "reasoning_effort": THINKING_INTENSITY,
        "thinking": {"type": "enabled"},
    }

    try:
        resp = requests.post(
            f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        raise ConnectionError(f"API 调用失败: {e}")


# =============================================================================
# 核心功能
# =============================================================================

def add_clothing(
    name: str,
    category: str,
    color: str = "",
    material: str = "",
    style: str = "",
    photos_desc: str = "",
) -> dict:
    """录入一件衣服到衣橱。"""
    items = _load_wardrobe()
    item = {
        "id": len(items) + 1,
        "name": name,
        "category": category,
        "color": color,
        "material": material,
        "style": style,
        "photos_desc": photos_desc,
    }
    items.append(item)
    _save_wardrobe(items)
    return item


def list_wardrobe(category: Optional[str] = None) -> list[dict]:
    """查看衣橱中的所有单品，可按分类筛选。"""
    items = _load_wardrobe()
    if category:
        items = [item for item in items if item["category"] == category]
    return items


def get_outfit(
    occasion: str,
    weather: str = "",
    preference: str = "",
) -> str:
    """AI 根据场合、天气和个人偏好，从已有衣橱推荐 3 套搭配方案。"""
    wardrobe = _load_wardrobe()
    if not wardrobe:
        return (
            "你的衣橱还是空的！先录入一些衣服吧。\n"
            "可以这样告诉我：「我有一件白色T恤，纯棉的，简约风格」"
        )

    wardrobe_summary = json.dumps(wardrobe, ensure_ascii=False, indent=2)
    system_prompt = (
        "你是一个专业的 AI 穿搭顾问。你的任务是基于用户已有的衣橱单品，"
        "根据场合、天气和个人偏好推荐 3 套搭配方案。\n"
        "要求：\n"
        "1. 只使用用户衣橱中已存在的单品进行搭配。\n"
        "2. 每套方案给出搭配理由，说明为什么适合该场合和天气。\n"
        "3. 如果某个单品数量不够（如缺少合适的鞋子），可指出建议补充。\n"
        "4. 使用简洁清晰的格式，方案用序号列出。"
    )
    user_message = (
        f"我的衣橱单品如下：\n{wardrobe_summary}\n\n"
        f"场合：{occasion}\n"
        f"天气：{weather}\n"
        f"偏好：{preference}\n\n"
        f"请根据以上信息推荐 3 套搭配方案。"
    )
    return _call_deepseek(system_prompt, user_message)


def rate_outfit(outfit: str) -> str:
    """AI 对一套搭配方案进行评分（百分制），并给出优化建议。"""
    system_prompt = (
        "你是一个专业的服装搭配评分师。请从以下维度对一套搭配进行评分（每项满分20分，总分100分）：\n"
        "1. 配色协调性：颜色搭配是否和谐\n"
        "2. 风格一致性：单品风格是否统一\n"
        "3. 材质搭配：材质组合是否合理\n"
        "4. 适配性：是否适合日常穿着和搭配场景\n"
        "5. 细节亮点：是否有配饰或层次感加分项\n\n"
        "对于扣分项，给出具体的优化建议。回答使用中文。"
    )
    return _call_deepseek(system_prompt, f"请评价这套搭配：{outfit}")


def shopping_advice(need_description: str) -> str:
    """AI 根据用户想买的东西，分析衣橱给出购买建议。"""
    wardrobe = _load_wardrobe()
    wardrobe_summary = json.dumps(wardrobe, ensure_ascii=False, indent=2) if wardrobe else "空"

    system_prompt = (
        "你是一个理性的购物顾问。用户想买新衣服，你需要基于他们已有的衣橱进行分析：\n"
        "1. 检查是否已有类似单品（避免重复购买）\n"
        "2. 推荐具体买什么（类型、颜色、材质、风格）\n"
        "3. 新衣服买回来后如何与现有衣橱搭配（给出搭配方案）\n"
        "4. 指出哪些情况不建议买\n"
        "回答要具体实用，避免笼统建议。使用中文。"
    )
    user_message = (
        f"用户现有衣橱：\n{wardrobe_summary}\n\n"
        f"用户想买：{need_description}\n\n"
        f"请给出购物分析建议。"
    )
    return _call_deepseek(system_prompt, user_message)


def get_seasonal_report(season: str) -> str:
    """AI 根据季节给出换季衣橱整理方案。"""
    wardrobe = _load_wardrobe()
    wardrobe_summary = json.dumps(wardrobe, ensure_ascii=False, indent=2) if wardrobe else "空"

    system_prompt = (
        "你是一个衣橱整理专家。请根据用户的现有衣橱和指定季节，给出换季方案：\n"
        "1. 该季节的必备单品检查清单（看看用户是否缺少什么）\n"
        "2. 收纳建议：该季不需要的衣服如何收纳\n"
        "3. 添置建议：建议补充哪些单品\n"
        "4. 搭配参考：给出该季节的 3 套通用搭配方案\n"
        "回答具体实用。使用中文。"
    )
    user_message = (
        f"用户现有衣橱：\n{wardrobe_summary}\n\n"
        f"季节：{season}\n\n"
        f"请给出换季衣橱整理方案。"
    )
    return _call_deepseek(system_prompt, user_message)


# =============================================================================
# 交互式 CLI
# =============================================================================

def _print_header() -> None:
    """打印欢迎标题。"""
    print("=" * 60)
    print(f"  {APP_NAME} - 穿搭顾问 v1.0.0")
    print("  衣橱管理 · 每日搭配 · 购物建议 · 换季管理")
    print("=" * 60)
    print()


def _print_help() -> None:
    """打印帮助信息。"""
    print("可用命令：")
    print("  add    - 录入衣服")
    print("  list   - 查看衣橱")
    print("  outfit - 获取搭配方案")
    print("  rate   - 搭配评分")
    print("  shop   - 购物建议")
    print("  season - 换季管理")
    print("  help   - 显示此帮助")
    print("  exit   - 退出")
    print()


def _interactive_mode() -> None:
    """进入交互式 CLI 模式。"""
    _print_header()
    _print_help()

    while True:
        try:
            cmd = input("👔 > ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if not cmd:
            continue

        if cmd in ("exit", "quit", "q", "bye"):
            print("再见！祝你每天穿搭都好看 😊")
            break

        if cmd in ("help", "h", "?"):
            _print_help()
            continue

        if cmd in ("add", "录入"):
            print("--- 录入衣服 ---")
            name = input("衣服名称: ").strip()
            category = input("分类 (上衣/下装/外套/鞋子/配饰/连衣裙/其他): ").strip()
            color = input("颜色: ").strip()
            material = input("材质: ").strip()
            style = input("风格 (简约/休闲/正式/运动/酷帅/甜美等): ").strip()
            photos_desc = input("照片/外观描述 (可选): ").strip()

            item = add_clothing(name, category, color, material, style, photos_desc)
            print(f"\n✅ 已录入衣橱！")
            print(f"   名称：{item['name']}")
            print(f"   分类：{item['category']}")
            print(f"   颜色：{item['color']}")
            print(f"   材质：{item['material']}")
            print(f"   风格：{item['style']}")
            print()

        elif cmd in ("list", "查看", "衣橱"):
            category_filter = input("分类筛选（直接回车查看全部）: ").strip()
            items = list_wardrobe(category_filter if category_filter else None)

            if not items:
                print("衣橱里还没有衣服哦，先录入一些吧！")
            else:
                print(f"\n你的衣橱 ({len(items)} 件单品)")
                print("-" * 40)
                for item in items:
                    tags = []
                    if item.get("color"):
                        tags.append(item["color"])
                    if item.get("material"):
                        tags.append(item["material"])
                    if item.get("style"):
                        tags.append(item["style"])
                    tag_str = " / ".join(tags) if tags else ""
                    print(f"  #{item['id']} [{item['category']}] {item['name']}  {tag_str}")
                print()
                print(f"共有 {len(items)} 件单品")
            print()

        elif cmd in ("outfit", "搭配", "穿什么"):
            print("--- 获取搭配方案 ---")
            occasion = input("场合 (如: 面试/约会/逛街/上学/运动/上班): ").strip()
            weather = input("天气 (如: 晴 25°C / 阴 20°C / 雨 15°C): ").strip()
            preference = input("风格偏好 (可选): ").strip()

            print("\n🤔 AI 正在为你搭配...\n")
            try:
                result = get_outfit(occasion, weather, preference)
                print(result)
            except (ValueError, ConnectionError) as e:
                print(f"❌ {e}")
            print()

        elif cmd in ("rate", "评分", "评价"):
            print("--- 搭配评分 ---")
            outfit = input("请输入搭配描述（如：黑色皮衣+白色T恤+蓝色牛仔裤+小白鞋）: ").strip()
            if not outfit:
                print("搭配描述不能为空！")
                continue
            print("\n🤔 AI 正在评分...\n")
            try:
                result = rate_outfit(outfit)
                print(result)
            except (ValueError, ConnectionError) as e:
                print(f"❌ {e}")
            print()

        elif cmd in ("shop", "购物", "买"):
            print("--- 购物建议 ---")
            need = input("描述你想买什么（如：想买一件秋冬外套）: ").strip()
            if not need:
                print("请描述你想买什么！")
                continue
            print("\n🤔 AI 正在分析...\n")
            try:
                result = shopping_advice(need)
                print(result)
            except (ValueError, ConnectionError) as e:
                print(f"❌ {e}")
            print()

        elif cmd in ("season", "换季"):
            print("--- 换季管理 ---")
            season = input("季节 (春/夏/秋/冬): ").strip()
            if season not in ("春", "夏", "秋", "冬"):
                print("请输入正确的季节：春、夏、秋、冬")
                continue
            print("\n🤔 AI 正在生成换季方案...\n")
            try:
                result = get_seasonal_report(season)
                print(result)
            except (ValueError, ConnectionError) as e:
                print(f"❌ {e}")
            print()

        else:
            print(f"未知命令: {cmd}。输入 help 查看可用命令。\n")


# =============================================================================
# 入口
# =============================================================================

def run_wardrobe_advisor() -> None:
    """穿搭顾问主入口（供 main.py 调用）"""
    parser = argparse.ArgumentParser(
        description=f"{APP_NAME} - 穿搭顾问",
    )
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="启动交互式 CLI 模式",
    )
    args = parser.parse_args()

    if args.interactive or len(sys.argv) == 1:
        _interactive_mode()
    else:
        parser.print_help()


if __name__ == "__main__":
    run_wardrobe_advisor()
