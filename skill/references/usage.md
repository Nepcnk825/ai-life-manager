# AI生活管家 - 使用指南

## 快速开始

### 1. 配置 API 密钥

参考 [API 配置说明](api_setup.md) 完成 DeepSeek API 密钥配置。

### 2. 安装依赖

```bash
cd scripts/
pip install python-dotenv requests
```

### 3. 启动

```bash
# 方式一：交互菜单
python main.py

# 方式二：直接进入子模块
python main.py diet
python main.py expense
python main.py wardrobe
python main.py travel
```

---

## 模块使用指南

### 饮食管家 (diet)

```
python main.py diet
```

推荐使用顺序：

```
Step 1: set_profile   → 设置个人信息（身高/体重/目标/预算/忌口）
Step 2: recommend     → 获取当前餐次推荐
Step 3: log <描述>    → 记录饮食（如：log 食堂：番茄炒蛋+杂粮饭）
Step 4: evaluate      → 评估今日营养摄入
Step 5: adjust        → 调整次日计划
Step 6: report        → 查看周报（积累几天数据后）
```

**快捷命令行：**
```bash
python main.py diet --recommend lunch
python main.py diet --log "一碗牛肉面加蛋"
python main.py diet --evaluate
python main.py diet --report
python main.py diet --tip
```

### 消费记账 (expense)

```
python main.py expense
```

**一句话记账：**
```
午饭花了25             → 自动识别：餐饮-午饭 ¥25
打车去火车站28块        → 自动识别：交通-打车 ¥28
买了一件T恤99           → 自动识别：购物-T恤 ¥99
```

**查看与预算：**
```
看报告                 → 今日消费汇总
月报 2026-07           → 月度诊断报告
设置餐饮预算1500        → 设置预算
检查预算               → 检查预算执行
```

**AA 分账：**
```
创建账单 火锅 380 我    → 创建账单
加 张三、李四、王五     → 添加参与者
算账                   → 计算每人应付
催款 友好               → 生成催款消息
结清 BILL-XXXX 张三 95  → 记录已付
```

### 穿搭顾问 (wardrobe)

```
python main.py wardrobe
```

**录入衣服：**
```
add → 输入衣服名称/分类/颜色/材质/风格
```

**查看衣橱：**
```
list → 查看衣橱全部单品
list → 输入分类筛选（如：外套）
```

**搭配推荐：**
```
outfit → 输入场合/天气/偏好 → 获取3套搭配方案
```

**其他功能：**
```
rate <搭配描述>          → 搭配评分
shop <购物需求>          → 购物建议
season <季节>            → 换季管理（春/夏/秋/冬）
```

### 旅行规划 (travel)

```
python main.py travel
```

**新建计划：**
```
选择 1 → 输入目的地/天数/预算/偏好
```

**生成内容：**
```
选择 2 → AI 生成每日行程
选择 3 → 生成预算明细
选择 4 → 出发前准备清单
选择 7 → 目的地贴士（可查询任意目的地）
```

**快捷命令行：**
```bash
python main.py travel --set "大理" 4 3000
python main.py travel --tips "成都"
python main.py travel --list
```

---

## 综合使用场景

### 场景 A：减脂学生的一天

```bash
python main.py diet
🥗 > set_profile
   📏 165cm / 70kg / 减脂 / 日预算25元 / 不吃辣
🥗 > recommend canteen
   → 食堂午餐推荐方案
🥗 > log 番茄炒蛋+炒青菜+杂粮饭（小碗）
   → AI 分析营养数据
🥗 > evaluate
   → 今日营养评估报告
🥗 > tip
   → 今日健康小贴士
```

### 场景 B：聚餐AA + 穿搭

```bash
python main.py expense
💰 > 创建账单 火锅 380 我
💰 > 加 小明、小红、大壮
💰 > 算账
   → 每人应付：95.00元
💰 > 催款 幽默
   → 火锅局AA啦～每人95元～
💰 > exit

python main.py wardrobe
👔 > outfit
   场合：约会 / 天气：晴22°C
   → 3套约会穿搭方案
```

### 场景 C：毕业旅行规划

```bash
python main.py travel
🗺️ > 1
   目的地：大理 / 4天 / 3000元 / 爱吃爱逛
🗺️ > 2 → 生成行程
🗺️ > 3 → 生成预算
🗺️ > 4 → 准备清单
🗺️ > 7 → 输入"大理" → 目的地贴士
```

---

## 数据文件

所有数据存储在 `data/` 目录下：

| 文件 | 说明 | 所属模块 |
|------|------|----------|
| `data/profile.json` | 用户个人档案 | 饮食管家 |
| `data/meals.json` | 饮食记录 | 饮食管家 |
| `data/expenses.json` | 消费记录 | 消费记账 |
| `data/bills.json` | AA 账单 | 消费记账 |
| `data/budget.json` | 预算设置 | 消费记账 |
| `data/wardrobe.json` | 衣橱单品 | 穿搭顾问 |
| `data/trip_*.json` | 旅行计划 | 旅行规划 |
| `data/reports/` | 月度报告 | 消费记账 |

---

## 注意事项

1. **AI 数据仅供参考**：营养数据和旅行建议均为 AI 生成，请结合实际情况判断。
2. **API 调用计费**：每次 AI 调用消耗少量 tokens，建议在网络良好环境下使用。
3. **隐私保护**：所有数据存储在本地，API 调用内容会发送到 DeepSeek。
4. **API 不可用**：即使 API 不可用，饮食管家的基础营养估算和消费记账的基础功能仍可用。
