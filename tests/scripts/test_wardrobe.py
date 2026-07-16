"""AI穿搭顾问 - 全功能测试"""
import sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'skill', 'scripts'))
os.chdir(os.path.join(os.path.dirname(__file__), '..', '..', 'skill', 'scripts'))
os.environ['WARDROBE_DATA_FILE'] = 'data/test_wardrobe.json'

print("=" * 60)
print("  TEST: AI穿搭顾问")
print("  Model: deepseek-v4-flash | Thinking: high")
print("=" * 60)

from wardrobe_advisor import add_clothing, list_wardrobe, get_outfit, rate_outfit, shopping_advice

# Test 1: Add clothes
print("\n--- [1/5] 录入衣服 ---")
items = list_wardrobe()
if not items:
    add_clothing('白色纯棉T恤', '上衣', '白色', '纯棉', '简约')
    add_clothing('黑色西裤', '下装', '黑色', '涤纶', '正式')
    add_clothing('蓝色牛仔外套', '外套', '蓝色', '牛仔', '休闲')
    add_clothing('白色帆布鞋', '鞋子', '白色', '帆布', '休闲')
    add_clothing('黑色皮鞋', '鞋子', '黑色', '皮革', '正式')
    print("Added 5 items")

# Test 2: List
print("\n--- [2/5] 查看衣橱 ---")
for item in list_wardrobe():
    print(f"  #{item['id']} [{item['category']}] {item['name']} ({item['color']}/{item['style']})")

# Test 3: Outfit
print("\n--- [3/5] 搭配推荐 (面试/晴25C/正式) ---")
try:
    result = get_outfit('面试', '晴 25C', '正式')
    print(f"Response: {len(result)} chars")
    print(result[:700])
except Exception as e:
    print(f"Error: {e}")

# Test 4: Rate
print("\n--- [4/5] 搭配评分 ---")
try:
    result = rate_outfit('白色衬衫+黑色西裤+黑色皮鞋')
    print(f"Response: {len(result)} chars")
    print(result[:500])
except Exception as e:
    print(f"Error: {e}")

# Test 5: Shop
print("\n--- [5/5] 购物建议 ---")
try:
    result = shopping_advice('想买一件秋冬外套')
    print(f"Response: {len(result)} chars")
    print(result[:500])
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 60)
print("  WARDROBE TESTS COMPLETE")
print("=" * 60)
print("\nPress Enter to close...")
input()
