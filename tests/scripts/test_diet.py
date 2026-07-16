"""AI饮食管家 - 全功能测试"""
import sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'skill', 'scripts'))
os.chdir(os.path.join(os.path.dirname(__file__), '..', '..', 'skill', 'scripts'))
os.environ['DATA_DIR'] = 'data'

print("=" * 60)
print("  TEST: AI饮食管家")
print("  Model: deepseek-v4-flash | Thinking: high")
print("=" * 60)

from diet_manager import set_profile, recommend_meal, log_meal, evaluate_nutrition, quick_tip

# Test 1
print("\n--- [1/5] set_profile ---")
p = set_profile(height=170, weight=65, goal='fat_loss', budget=25, restrictions='不吃辣')
print(f"Profile: {p['height']}cm {p['weight']}kg BMI={p['bmi']} goal={p['goal']}")

# Test 2
print("\n--- [2/5] recommend lunch ---")
r = recommend_meal('lunch')
if r:
    print(f"Response: {len(r)} chars")
    print(r[:600])
else:
    print("FAILED")

# Test 3
print("\n--- [3/5] log meal ---")
m = log_meal('食堂：番茄炒蛋+炒青菜+杂粮饭小碗')
if m:
    nut = m.get('nutrition', {})
    print(f"Logged: {m['description']} | calories={nut.get('calories','?')} | score={nut.get('score','?')}")

# Test 4
print("\n--- [4/5] evaluate ---")
e = evaluate_nutrition()
if e:
    print(e[:600])

# Test 5
print("\n--- [5/5] tip ---")
t = quick_tip()
if t:
    print(t)

print("\n" + "=" * 60)
print("  DIET TESTS COMPLETE")
print("=" * 60)
print("\nPress Enter to close...")
input()
