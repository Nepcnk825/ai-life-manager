#! /usr/bin/env python3
"""
AI生活管家 (ai-life-manager) - 主入口
======================================
统一入口菜单，整合4个生活管理模块。

使用方式:
    python main.py                  # 交互菜单
    python main.py diet             # 直接进入饮食管家
    python main.py expense          # 直接进入消费记账
    python main.py wardrobe         # 直接进入穿搭顾问
    python main.py travel           # 直接进入旅行规划
    python main.py diet --recommend lunch   # 传递子命令参数
"""

import sys
import os
import subprocess

# 强制 UTF-8 输出，避免 Windows GBK 编码下 emoji 报错
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from config import APP_NAME, print_config_status


def clear_screen():
    """清屏"""
    os.system("cls" if os.name == "nt" else "clear")


def print_banner():
    """打印欢迎横幅"""
    banner = f"""
╔══════════════════════════════════════════════════╗
║           🌟  {APP_NAME} v1.0 🌟                ║
║    饮食管理 · 消费记账 · 穿搭顾问 · 旅行规划        ║
╚══════════════════════════════════════════════════╝
"""
    print(banner)


def print_menu():
    """打印主菜单"""
    menu = """
📋 请选择要使用的功能模块:

  ┌─────────────────────────────────────────────┐
  │                                             │
  │   🥗  1. 饮食管家 (Diet Manager)              │
  │       - 营养评估、三餐推荐、饮食记录、周报     │
  │                                             │
  │   💰  2. 消费记账 (Expense Tracker)           │
  │       - 一句话记账、AA分账、预算管理、催款     │
  │                                             │
  │   👔  3. 穿搭顾问 (Wardrobe Advisor)          │
  │       - 衣橱管理、每日搭配、购物建议、换季     │
  │                                             │
  │   🗺️  4. 旅行规划 (Travel Planner)            │
  │       - 行程生成、预算明细、准备清单、贴士     │
  │                                             │
  │   ❓  h. 帮助 / 关于                          │
  │   🚪  0. 退出                                │
  │                                             │
  └─────────────────────────────────────────────┘

💡 提示: 也可直接运行 python main.py <模块名>
    例如: python main.py diet --recommend lunch
"""
    print(menu)


def print_help():
    """打印帮助信息"""
    help_text = f"""
{APP_NAME} - 帮助
═══════════════════════════════════════════

📖 使用说明：
  这是一个集成4个生活管理工具的超级 Skill。

🏃 快速开始：
  1. 确保已创建 .env 文件并配置 API Key
  2. 运行: python main.py
  3. 选择菜单项进入对应功能

⌨️  命令行参数：
  python main.py                     → 交互菜单
  python main.py diet                → 直接进入饮食管家
  python main.py expense             → 直接进入消费记账
  python main.py wardrobe            → 直接进入穿搭顾问
  python main.py travel              → 直接进入旅行规划

  子模块支持额外参数：
  python main.py diet --recommend lunch
  python main.py travel --tips "成都"

🔧 配置说明：
  参考 references/api_setup.md 配置 API 密钥

📂 数据存储：
  所有数据存储在 data/ 目录下
"""
    print(help_text)


def run_submodule(module_name: str, args: list = None):
    """运行子模块

    Args:
        module_name: 子模块名称（diet/expense/wardrobe/travel）
        args: 额外命令行参数列表
    """
    module_map = {
        "diet": "diet_manager.py",
        "expense": "expense_tracker.py",
        "wardrobe": "wardrobe_advisor.py",
        "travel": "travel_planner.py",
    }

    script = module_map.get(module_name)
    if not script:
        print(f"❌ 未知模块: {module_name}")
        print(f"   可用模块: {', '.join(module_map.keys())}")
        return

    script_path = os.path.join(os.path.dirname(__file__), script)

    # 构建命令
    cmd = [sys.executable, script_path]
    if args:
        cmd.extend(args)

    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\n👋 返回主菜单...")
    except Exception as e:
        print(f"❌ 运行模块失败: {e}")

    # 模块退出后暂停，让用户看到输出
    print()
    input("按回车键返回主菜单...")


def main():
    """主入口函数"""
    # 检查是否有子命令参数
    if len(sys.argv) > 1:
        subcmd = sys.argv[1].lower()
        if subcmd in ("diet", "expense", "wardrobe", "travel"):
            extra_args = sys.argv[2:] if len(sys.argv) > 2 else None
            run_submodule(subcmd, extra_args)
            return
        elif subcmd in ("help", "-h", "--help", "h"):
            print_help()
            return
        else:
            print(f"❌ 未知命令: {subcmd}")
            print("   用法: python main.py [diet|expense|wardrobe|travel|help]")
            return

    # 交互菜单模式
    try:
        while True:
            clear_screen()
            print_banner()
            print_config_status()
            print_menu()

            choice = input("请选择 [0-4/h]: ").strip().lower()

            if choice == "0":
                print("\n👋 感谢使用 AI生活管家，再见！")
                break
            elif choice == "h" or choice == "?" or choice == "帮助":
                clear_screen()
                print_help()
                input("\n按回车键返回菜单...")
            elif choice == "1" or choice == "diet":
                run_submodule("diet")
            elif choice == "2" or choice == "expense":
                run_submodule("expense")
            elif choice == "3" or choice == "wardrobe":
                run_submodule("wardrobe")
            elif choice == "4" or choice == "travel":
                run_submodule("travel")
            else:
                print("❌ 无效选择，请输入 0-4 或 h")
                input("按回车键继续...")

    except KeyboardInterrupt:
        print("\n\n👋 感谢使用 AI生活管家，再见！")


if __name__ == "__main__":
    main()
