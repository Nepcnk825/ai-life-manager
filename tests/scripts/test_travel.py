"""AI旅行规划 - 全功能测试"""
import sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'skill', 'scripts'))
os.chdir(os.path.join(os.path.dirname(__file__), '..', '..', 'skill', 'scripts'))
os.environ['DATA_DIR'] = 'data'

print("=" * 60)
print("  TEST: AI旅行规划")
print("  Model: deepseek-v4-flash | Thinking: high")
print("=" * 60)

from travel_planner import set_trip, generate_itinerary, generate_budget, check_preparation, get_tips

# Test 1
print("\n--- [1/5] 新建旅行计划 ---")
trip = set_trip('大理', 2, 1500, '爱吃爱逛不赶行程')
print(f"Plan: {trip['trip_id']} | {trip['destination']} | {trip['days']}天 | Y{trip['budget']}")

# Test 2
print("\n--- [2/5] 生成行程 ---")
it = generate_itinerary(trip['trip_id'])
if isinstance(it, list) and len(it) > 0:
    print(f"Generated {len(it)} days:")
    for day in it:
        print(f"  Day {day['day']}:")
        for p in day.get('periods', []):
            print(f"    {p['time']}: {p['place']} - {p['activity']} (Y{p['cost']})")
else:
    print(f"Raw response: {str(it)[:400]}")

# Test 3
print("\n--- [3/5] 生成预算 ---")
b = generate_budget(trip['trip_id'])
if b:
    for k, v in b.items():
        if isinstance(v, dict):
            print(f"  {k}: Y{v.get('amount','?')} - {v.get('note','')}")
        else:
            print(f"  {k}: Y{v}")

# Test 4
print("\n--- [4/5] 出发前准备清单 ---")
prep = check_preparation(trip['trip_id'])
if prep:
    for item in prep[:5]:
        if isinstance(item, dict):
            cat = item.get('category', '')
            its = item.get('items', [])
            print(f"  [{cat}] {', '.join(its[:5])}")

# Test 5
print("\n--- [5/5] 目的地贴士 (成都) ---")
tips = get_tips('成都')
if tips:
    for tip in tips[:5]:
        if isinstance(tip, dict):
            print(f"  [{tip.get('category','')}] {tip.get('content','')[:100]}...")

print("\n" + "=" * 60)
print("  TRAVEL TESTS COMPLETE")
print("=" * 60)
print("\nPress Enter to close...")
input()
