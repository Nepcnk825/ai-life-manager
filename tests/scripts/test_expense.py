"""AI消费记账 - 全功能测试"""
import sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'skill', 'scripts'))
os.chdir(os.path.join(os.path.dirname(__file__), '..', '..', 'skill', 'scripts'))
os.environ['DATA_DIR'] = 'data'

print("=" * 60)
print("  TEST: AI消费记账")
print("  Model: deepseek-v4-flash | Thinking: high")
print("=" * 60)

from expense_tracker import log_expense, classify_expense, get_daily_summary
from expense_tracker import create_bill, add_participant, calculate_split, generate_message

# Test 1
print("\n--- [1/5] 一句话记账 ---")
try:
    e = log_expense("今天午饭花了25")
    print(f"Logged: {e['category']}-{e['item']} Y{e['amount']} ({e['necessity']})")
except Exception as ex:
    print(f"Error: {ex}")

# Test 2
print("\n--- [2/5] 手动记账 ---")
e2 = classify_expense(99.0, '购物', '想要')
print(f"Manual: {e2['category']} Y{e2['amount']} ({e2['necessity']})")

# Test 3
print("\n--- [3/5] 今日汇总 ---")
s = get_daily_summary()
print(s)

# Test 4
print("\n--- [4/5] AA分账 ---")
b = create_bill('火锅', 380, '我')
add_participant(b['bill_id'], '小明')
add_participant(b['bill_id'], '小红')
add_participant(b['bill_id'], '大壮')
r = calculate_split(b['bill_id'])
print(r)

# Test 5
print("\n--- [5/5] 催款消息 ---")
msg = generate_message(b['bill_id'], '幽默')
print(f"催款消息: {msg}")

print("\n" + "=" * 60)
print("  EXPENSE TESTS COMPLETE")
print("=" * 60)
print("\nPress Enter to close...")
input()
