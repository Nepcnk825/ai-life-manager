# AI生活管家 (ai-life-manager)

> **选题**：AI饮食管家+消费记账+穿搭顾问+旅行规划，学生生活全能助手
> **来源**：《AI实践场景清单》中的生活日常类场景（场景12/13/14/17/18）

---

## 一、选题背景

本 Skill 来源于《AI实践场景清单》中的 5 个生活日常场景，合并为一个"生活管家"超级 Skill。覆盖学生/年轻人日常最频繁的 4 个生活场景：吃什么、花多少、穿什么、去哪玩。

### 覆盖的原始场景

| 原场景编号 | 场景名称 | 核心痛点 | AI 核心价值 |
|-----------|---------|---------|------------|
| 12 | AI饮食管家 | 不知吃什么、营养不均衡 | AI 分析营养+个性化推荐，传统记账只有数据没有建议 |
| 13 | AI消费记账师 | 月底不知钱花哪了 | AI 识别消费类型+分析必要/冲动消费+给出省钱建议 |
| 14 | AI穿搭顾问 | 衣橱一堆衣服不知穿什么 | AI 基于衣橱+天气+场合给出搭配，传统衣橱管理只是记录 |
| 17 | AA聚餐收款助手 | 聚餐算账麻烦、不好意思催款 | AI 自动分账+生成得体催款消息 |
| 18 | AI旅行规划师 | 攻略懒得做、预算算不清 | AI 自动生成每日行程+预算明细+准备清单 |

---

## 二、功能简介

AI生活管家将4个生活管理工具整合为统一入口，覆盖学生/年轻人的核心生活场景：

### 🥗 饮食管家
- 录入身体数据（身高/体重/目标/预算）→ AI 推荐三餐方案
- 一句话记录饮食 → AI 分析营养摄入 → 评分 + 改进建议
- 周度营养报告 + 动态调整次日计划

### 💰 消费记账
- 自然语言记账（"午饭花了25"）→ AI 自动分类 + 标记必要/冲动
- 月度诊断报告 → AI 分析消费结构 + 给出省钱建议
- AA 分账 → 自动计算 + AI 生成催款消息（友好/正式/幽默）

### 👔 穿搭顾问
- 衣橱录入（名称/分类/颜色/材质/风格）→ AI 推荐 3 套搭配方案
- 购物建议 → AI 分析是否已有类似单品 + 推荐具体款式
- 换季管理 + 搭配评分

### 🗺️ 旅行规划
- 目的地/天数/预算/偏好 → AI 生成每日行程（上午/下午/晚上）
- 预算明细（交通/住宿/餐饮/门票/购物/备用金）
- 出发前准备清单 + 目的地贴士（风俗/避坑/美食）

---

## 三、AI 核心价值

每个子模块的核心功能都**必须依赖 AI**，而非传统功能的套壳：

| 模块 | 非AI方案 | AI方案 | 价值差异 |
|------|---------|--------|---------|
| 饮食管家 | 手动查食物热量表 | AI分析营养+个性化推荐+动态调整 | AI做到"精准分析+针对性建议" |
| 消费记账 | 手动记账本/Excel | AI识别消费类型+分析消费习惯 | AI能发现用户自己没注意的消费模式 |
| 穿搭顾问 | 自己翻衣橱试穿 | AI基于衣橱+天气+场合给出搭配 | AI能发现用户没想到的搭配组合 |
| 旅行规划 | 看攻略自己拼行程 | AI生成每日行程+预算+清单 | AI能做到"一键生成+个性化适配" |

---

## 四、技术架构

```
用户输入（CLI / 菜单）
        │
        ▼
    main.py（主入口）── 选择子模块
        │
        ▼
    子模块脚本（diet_manager.py / expense_tracker.py 等）
        │
        ├── config.py（共享配置 + API Key 管理）
        │
        ▼
    DeepSeek API ──→ AI 分析 / 生成 ──→ 结果输出
                        │
                        ▼
                 data/（JSON 持久化存储）
```

- **API 层**：兼容 OpenAI 格式，调用 DeepSeek Chat API
- **数据层**：JSON 文件持久化，支持跨会话复用
- **错误处理**：API 超时/限流自动重试（指数退避）
- **模块化**：每个子模块可独立运行，也可通过主菜单统一调度

---

## 五、使用方式

### 环境要求
- Python 3.8+
- `pip install python-dotenv requests`

### 配置 API Key
```bash
cd skill/scripts
echo "DEEPSEEK_API_KEY=sk-your-key-here" > .env
```

### 运行
```bash
# 交互式菜单
cd skill/scripts
python main.py

# 直接指定子模块
python main.py diet      # 饮食管家
python main.py expense   # 消费记账
python main.py wardrobe  # 穿搭顾问
python main.py travel    # 旅行规划
```

---

## 六、项目结构

```
├── skill/                    # Skill 文件
│   ├── SKILL.md              # 技能定义（含触发词和功能说明）
│   ├── scripts/              # 核心代码
│   │   ├── main.py           # 主入口菜单
│   │   ├── config.py         # 共享配置
│   │   ├── diet_manager.py   # 饮食管家
│   │   ├── expense_tracker.py # 消费记账+AA
│   │   ├── wardrobe_advisor.py # 穿搭顾问
│   │   └── travel_planner.py  # 旅行规划
│   └── references/           # 参考文档
│       ├── usage.md           # 使用指南
│       └── api_setup.md       # API 配置说明
├── data/                     # 测试数据
│   ├── diet_test_data.json
│   ├── expense_test_data.json
│   ├── wardrobe_test_data.json
│   └── travel_test_data.json
├── tests/                    # 测试记录
│   ├── test_record.md         # 测试报告（14+用例）
│   ├── screenshots/           # 测试截图（按模块分类）
│   │   ├── main/
│   │   ├── diet/
│   │   ├── expense/
│   │   ├── wardrobe/
│   │   └── travel/
│   └── scripts/               # 测试脚本
│       ├── test_diet.py
│       ├── test_expense.py
│       ├── test_wardrobe.py
│       ├── test_travel.py
│       └── verify_api.py
├── iteration/                # 迭代升级说明
│   └── iteration_log.md
└── README.md                 # 本文件
```

---

## 七、课程要求对照

| 序号 | 要求 | 对应内容 |
|------|------|---------|
| 1 | Skill 文件 | `skill/` 目录（SKILL.md + scripts/ + references/） |
| 2 | 测试数据 | `data/` 目录（4 个 JSON 测试数据文件） |
| 3 | 测试记录 | `tests/test_record.md`（测试步骤+截图/日志） |
| 4 | 迭代升级说明 | `iteration/iteration_log.md`（≥3 个迭代方向） |
| 5 | GitHub 仓库 | 本项目仓库 |

---

## 八、GitHub 仓库

> https://github.com/Stellaris1107/ai-life-manager
