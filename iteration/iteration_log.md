# AI生活管家 — Skill 迭代升级说明

> 遵循课程「5步迭代法」：**Step1 描述痛点 → Step2 量化影响 → Step3 假设原因 → Step4 改代码 → Step5 评估效果**

---

## 已执行迭代（v1.0 → v2.0）

### 迭代 1：diet_manager.py API 端点 URL 错误

**涉及文件：** `scripts/diet_manager.py`

**Step 1 — 描述痛点：**
饮食管家模块的 AI 推荐功能始终失败，报错"API 请求失败 (HTTP 404)"。用户无法获取饮食推荐、无法进行营养分析。

**Step 2 — 量化影响：**
- diet 模块 6 个 AI 功能（recommend/log/evaluate/adjust/report/tip）全部不可用
- 影响率：100%（该模块所有 AI 功能）
- 用户只能使用基础营养估算，精度从 AI 分析降级为关键词匹配

**Step 3 — 假设原因：**
对比 4 个子模块的 API URL 拼接代码：
- `diet_manager.py`：`{BASE_URL}/chat/completions` ❌ 缺少 `/v1`
- `expense_tracker.py`：`{BASE_URL}/v1/chat/completions` ✅
- `wardrobe_advisor.py`：`{BASE_URL}/v1/chat/completions` ✅
- `travel_planner.py`：`{BASE_URL}/v1/chat/completions` ✅

diet 模块在从独立仓库合并到 ai-life-manager 时遗漏了 `/v1` 路径段。DeepSeek API 要求完整路径 `/v1/chat/completions`。

**Step 4 — 指挥 AI 改代码实现：**
```python
# 修复前（diet_manager.py）
url = f"{DEEPSEEK_BASE_URL.rstrip('/')}/chat/completions"

# 修复后
url = f"{DEEPSEEK_BASE_URL.rstrip('/')}/v1/chat/completions"
```

**Step 5 — 评估效果：**
- ✅ diet_manager 全部 AI 功能恢复正常
- ✅ 与其他 3 个子模块 URL 格式统一
- ✅ 回归验证：config 加载、数据持久化不受影响
- ⚠️ 建议：后续应统一所有模块的 API 调用层到 `config.py`，避免类似不一致

---

### 迭代 2：expense_tracker.py classify_expense 数据覆盖 bug

**涉及文件：** `scripts/expense_tracker.py`

**Step 1 — 描述痛点：**
手动录入消费分类时（如"午餐 25 必要"），数据能打印出来，但重新运行后记录全部消失。

**Step 2 — 量化影响：**
- 每次手动分类后的数据丢失率：100%
- 用户必须重新录入，功能不可用
- 影响频率：每次使用 `classify_expense()` 都会触发

**Step 3 — 假设原因：**
`classify_expense()` 函数中 `_save_json(EXPENSES_FILE, entry)` 只保存了单个 entry 对象，覆盖了之前的完整数据。应该保存完整的 `expenses` 列表。

**Step 4 — 指挥 AI 改代码实现：**
```python
# 修复前
_save_json(EXPENSES_FILE, entry)   # 单条覆盖

# 修复后
expenses.append(entry)              # 追加到列表
_save_json(EXPENSES_FILE, expenses) # 保存完整列表
```

**Step 5 — 评估效果：**
- ✅ 录入多条记录后重启，数据完整保留
- ✅ 回归测试：`log_expense()` 和 `calculate_split()` 数据不受影响
- ✅ 代码注释中已标注修复记录，便于后续维护

---

## 后续迭代方向（≥3 条）

### 方向 1：添加离线模式 — AI 不可用时的降级策略

**当前问题：** 所有 AI 功能强依赖 DeepSeek API。在没有网络或 API 不可用时，饮食推荐、搭配方案、旅行行程等功能完全无法使用。

**迭代方案：**
1. 为 `diet_manager.py` 的 `_estimate_nutrition()` 增强本地规则库：扩充 `food_calories` 词典至 200+ 常见食物，覆盖更多菜名和组合
2. 为 `wardrobe_advisor.py` 添加基于规则的随机搭配算法：按颜色协调性、风格匹配度、场景适宜度打分，选最优搭配
3. 为 `travel_planner.py` 添加本地模板库：缓存热门城市的经典行程模板
4. 在 `config.py` 添加 `OFFLINE_MODE` 开关，AI 调用失败时自动降级到本地规则
5. 预期效果：API 不可用时，用户仍可获得基础推荐（准确度从 AI 的 95% 降至 70%，但可用性从 0% 升至 100%）

**优先级：** 🟢 中（提升鲁棒性）

---

### 方向 2：Web 可视化仪表盘

**当前问题：** 所有模块目前仅支持命令行交互。消费统计、营养趋势、旅行行程等数据只能以纯文本查看，缺乏直观可视化。

**迭代方案：**
1. 使用 Gradio 构建简易 Web 界面，包含：
   - 饮食仪表盘：7 天热量趋势折线图、营养占比饼图、每日达标率
   - 消费仪表盘：月度分类柱状图、必要/想要/冲动消费占比、预算进度环
   - 穿搭界面：衣橱网格展示 + 场景筛选搭配
   - 旅行看板：日程时间轴 + 预算进度条 + 出发前清单
2. 保留 CLI 作为高级模式，Web 作为默认入口
3. 预期效果：用户无需打开终端，在浏览器中即可直观管理生活

**优先级：** 🟢 中（大幅提升用户体验）

---

### 方向 3：数据同步与多端支持

**当前问题：** 所有数据以 JSON 文件存储在本地 `data/` 目录下，无法在手机和电脑之间同步。用户在手机上记了一笔消费，到电脑上看不到。

**迭代方案：**
1. 添加 SQLite 数据库替代 JSON 文件存储（支持复杂查询和关联）
2. 实现 WebDAV / 坚果云同步接口，自动备份数据到云端
3. 数据冲突处理：基于时间戳的 Last-Write-Wins 策略
4. 保留 JSON 导出功能作为迁移和备份
5. 预期效果：用户在任何设备上记录的数据都能自动同步，查询效率从 O(n) 提升到 O(log n)

**优先级：** 🔵 低（需要云存储服务支持）

---

### 方向 4：智能提醒与主动建议

**当前问题：** Skill 是被动响应的 — 用户必须先打开终端、输入命令才能使用。缺少主动提醒功能（如"今天还没记账"、"预算快超了"、"该换季整理了"）。

**迭代方案：**
1. 添加定时任务调度器（Windows Task Scheduler / macOS launchd）
2. 实现以下主动提醒：
   - 每晚 9 点提醒记账：汇总今日消费，提示未记录的项目
   - 月度预算达到 80% 时弹窗警告：按类别细分超支风险
   - 每天早上根据天气推送穿搭建议：结合衣橱现有衣物
   - 旅行前 3 天提醒准备清单：证件、穿搭、药品
3. 使用系统原生通知（Windows toast / macOS notification center）
4. 预期效果：用户无需主动打开，Skill 主动推送关键信息

**优先级：** 🔴 高（解决"忘记使用"的核心痛点）

---

### 方向 5：多模型支持与成本优化

**当前问题：** 所有脚本硬编码调用 DeepSeek API。用户可能已有 OpenAI / 通义千问 API Key，或希望使用本地 Ollama 模型节省成本和保护隐私。

**迭代方案：**
1. 在 `config.py` 中抽象 LLM 调用层，支持 `model_provider` 配置项
2. 支持的 provider：`deepseek` / `openai` / `qwen`（通义千问）/ `ollama`（本地）
3. 各模块的 AI 调用函数统一替换为 `_call_llm()`，根据配置自动切换 API 路径和参数
4. 在 `references/api_setup.md` 中补充多模型配置指南
5. 预期效果：网络不好时可用本地模型，已有其他 API Key 的用户不需要额外注册 DeepSeek

**优先级：** 🟢 中（提升灵活性和可及性）

---

## 迭代总结

| 迭代 | 类型 | 严重程度 | 状态 |
|------|------|---------|------|
| #1 diet_manager API URL 错误 | bug修复 | 🔴 P0 | ✅ 已修复 |
| #2 expense_tracker 数据覆盖 | bug修复 | 🔴 P0 | ✅ 已修复 |
| 方向1 离线模式 | 功能增强 | 🟢 P2 | 📋 待实现 |
| 方向2 Web 仪表盘 | 功能增强 | 🟢 P2 | 📋 待实现 |
| 方向3 数据同步 | 架构升级 | 🔵 P3 | 📋 待实现 |
| 方向4 智能提醒 | 功能增强 | 🔴 P1 | 📋 待实现 |
| 方向5 多模型支持 | 架构升级 | 🟢 P2 | 📋 待实现 |
