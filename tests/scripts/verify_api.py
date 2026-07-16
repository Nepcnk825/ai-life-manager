"""Quick API verification - tests all 4 modules"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'skill', 'scripts'))
os.chdir(os.path.join(os.path.dirname(__file__), '..', 'skill', 'scripts'))
os.environ['DATA_DIR'] = 'data'

print('='*60)
print('  API VERIFICATION - deepseek-v4-flash + thinking:high')
print('='*60)

# Test 1: diet
print('\n--- [1] diet: recommend_meal ---')
from diet_manager import set_profile, recommend_meal
set_profile(height=170, weight=65, goal='fat_loss', budget=25, restrictions='')
result = recommend_meal('lunch')
if result:
    print(f'OK: {len(result)} chars response')
    print(result[:400])
else:
    print('FAILED: No response')

# Test 2: expense  
print('\n--- [2] expense: log_expense ---')
from expense_tracker import log_expense, get_daily_summary
try:
    e = log_expense('今天午饭花了25元')
    print(f'OK: {e["category"]} {e["item"]} Y{e["amount"]}')
except Exception as ex:
    print(f'ERROR: {ex}')

# Test 3: wardrobe
print('\n--- [3] wardrobe: get_outfit ---')
os.environ['WARDROBE_DATA_FILE'] = 'data/test_wardrobe.json'
from wardrobe_advisor import add_clothing, list_wardrobe, get_outfit
items = list_wardrobe()
if not items:
    add_clothing('白T恤', '上衣', '白色', '棉', '休闲')
    add_clothing('黑西裤', '下装', '黑色', '涤纶', '正式')
    add_clothing('蓝牛仔外套', '外套', '蓝色', '牛仔', '休闲')
    add_clothing('白帆布鞋', '鞋子', '白色', '帆布', '休闲')
    add_clothing('黑皮鞋', '鞋子', '黑色', '皮革', '正式')
try:
    result = get_outfit('面试', '晴 25C', '正式')
    print(f'OK: {len(result)} chars response')
    print(result[:400])
except Exception as ex:
    print(f'ERROR: {ex}')

# Test 4: travel
print('\n--- [4] travel: generate_itinerary ---')
from travel_planner import set_trip, generate_itinerary, get_tips
trip = set_trip('大理', 2, 1500, '爱吃爱逛')
try:
    it = generate_itinerary(trip['trip_id'])
    if isinstance(it, list) and len(it) > 0:
        print(f'OK: {len(it)} days generated')
        for d in it:
            print(f'  Day {d["day"]}: {len(d.get("periods",[]))} periods')
    else:
        print(f'OK: raw response ({len(str(it))} chars)')
except Exception as ex:
    print(f'ERROR: {ex}')

# Test 5: tips
print('\n--- [5] travel: get_tips ---')
try:
    tips = get_tips('成都')
    print(f'OK: {len(tips)} tip categories')
    for t in tips[:3]:
        print(f'  [{t.get("category","")}] {t.get("content","")[:60]}...')
except Exception as ex:
    print(f'ERROR: {ex}')

# Summary
print('\n' + '='*60)
# Check data files
print('Data files:')
for f in ['profile.json','meals.json','expenses.json','bills.json','budget.json']:
    path = os.path.join('data', f)
    if os.path.exists(path):
        print(f'  OK: {f} ({os.path.getsize(path)} bytes)')
    else:
        print(f'  --: {f} (not created)')

print('\nVERIFICATION COMPLETE')
