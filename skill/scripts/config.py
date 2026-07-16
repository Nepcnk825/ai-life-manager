"""
AI生活管家 - 共享配置文件

合并自：
  - ai-diet-manager (饮食管家)
  - ai-expense-tracker (消费记账+AA)
  - ai-wardrobe-advisor (穿搭顾问)
  - ai-travel-planner (旅行规划)

使用前请创建 .env 文件并填写 DeepSeek API Key。

快速开始:
    1. cd scripts/
    2. pip install python-dotenv requests
    3. 创建 .env 文件并加入: DEEPSEEK_API_KEY=sk-your-key
    4. python main.py
"""

import os
import sys
from dotenv import load_dotenv

# 强制 UTF-8 输出，避免 Windows GBK 下 emoji 报错
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# 加载 .env 文件
load_dotenv()

# ============================================================
# DeepSeek API 配置（所有模块共用）
# ============================================================

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")
API_TIMEOUT = int(os.getenv("API_TIMEOUT", "30"))
THINKING_INTENSITY = os.getenv("THINKING_INTENSITY", "high")
THINKING_ENABLED = os.getenv("THINKING_ENABLED", "true").lower() == "true"

# ============================================================
# 数据存储目录（所有模块共享 data/ 目录）
# ============================================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(BASE_DIR, "data"))

# ============================================================
# 饮食管家 - 文件路径
# ============================================================

PROFILE_FILE = os.path.join(DATA_DIR, "profile.json")
MEALS_FILE = os.path.join(DATA_DIR, "meals.json")
WEEKLY_FILE = os.path.join(DATA_DIR, "weekly.json")

# 营养目标参考值
NUTRITION_GOALS = {
    "fat_loss": {
        "calories": (1500, 1800),
        "protein": (60, 80),
        "carbs": (150, 200),
        "fat": (40, 55),
    },
    "muscle_gain": {
        "calories": (2200, 2800),
        "protein": (100, 140),
        "carbs": (250, 350),
        "fat": (50, 70),
    },
    "maintain": {
        "calories": (1800, 2200),
        "protein": (55, 75),
        "carbs": (200, 280),
        "fat": (45, 65),
    },
}

# ============================================================
# 消费记账 - 文件路径 & 配置
# ============================================================

EXPENSES_FILE = os.path.join(DATA_DIR, "expenses.json")
BILLS_FILE = os.path.join(DATA_DIR, "bills.json")
BUDGET_FILE = os.path.join(DATA_DIR, "budget.json")

DEFAULT_CATEGORIES = [
    "餐饮", "交通", "购物", "娱乐", "学习",
    "住房", "通讯", "医疗", "社交", "其他",
]

CURRENCY_SYMBOL = os.getenv("CURRENCY_SYMBOL", "¥")

# ============================================================
# 穿搭顾问 - 文件路径 & 配置
# ============================================================

WARDROBE_DATA_FILE = os.getenv(
    "WARDROBE_DATA_FILE",
    os.path.join(DATA_DIR, "wardrobe.json"),
)

WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")

APP_NAME = "AI生活管家"

# ============================================================
# 配置校验
# ============================================================


def check_config() -> list:
    """检查配置是否完整，返回缺失项列表"""
    missing = []
    if not DEEPSEEK_API_KEY:
        missing.append("DEEPSEEK_API_KEY")
    return missing


def print_config_status() -> bool:
    """打印配置状态，返回是否配置完整"""
    missing = check_config()
    if missing:
        print(f"[⚠️] 配置不完整，缺少: {', '.join(missing)}")
        print("[💡] 请创建 .env 文件并填写 API 密钥")
        print("[📄] 参考: references/api_setup.md")
        return False
    else:
        print(f"[✅] 配置加载完成 | 模型: {DEEPSEEK_MODEL} | 数据目录: {DATA_DIR}")
        return True


def validate_config():
    """旅行规划模块兼容的配置验证函数

    Returns:
        tuple: (is_valid: bool, message: str)
    """
    if not DEEPSEEK_API_KEY:
        return False, (
            "未配置 DeepSeek API Key。\n"
            "请创建 .env 文件并添加：\n"
            "DEEPSEEK_API_KEY=your_api_key_here"
        )
    if not DEEPSEEK_API_KEY.startswith("sk-"):
        return False, "API Key 格式异常，应以 'sk-' 开头，请检查。"
    return True, "配置验证通过。"
