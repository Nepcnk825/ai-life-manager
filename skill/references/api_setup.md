# API 配置说明

AI生活管家 通过 DeepSeek API 提供 AI 智能分析功能。使用前需要配置 API 密钥。

---

## 第一步：获取 DeepSeek API 密钥

1. 访问 [DeepSeek 官网](https://platform.deepseek.com/)
2. 注册账号（支持邮箱或手机号注册）
3. 登录后点击左侧导航栏 **API Keys**
4. 点击 **创建 API Key**
5. 复制生成的密钥（以 `sk-` 开头）

> 新用户注册通常有免费额度，可用于测试。
> 学生建议使用学校邮箱注册，可能有额外优惠。

---

## 第二步：配置密钥

### 方法一：创建 .env 文件（推荐）

在 `scripts/` 目录下创建 `.env` 文件：

```bash
cd D:\doc\skills\ai-life-manager\scripts
touch .env
```

编辑 `.env` 文件，填入以下内容：

```ini
# DeepSeek API 配置
DEEPSEEK_API_KEY=sk-your-api-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
API_TIMEOUT=30
DATA_DIR=data
```

> **务必替换 `sk-your-api-key-here` 为你自己的真实 API 密钥！**

### 方法二：直接设置环境变量

```bash
# Windows (CMD)
set DEEPSEEK_API_KEY=sk-your-api-key-here

# Windows (PowerShell)
$env:DEEPSEEK_API_KEY="sk-your-api-key-here"

# macOS / Linux
export DEEPSEEK_API_KEY=sk-your-api-key-here
```

### 方法三：直接修改 config.py

打开 `scripts/config.py`，找到以下行并填入密钥：

```python
DEEPSEEK_API_KEY = "sk-your-api-key-here"  # 改为你的真实密钥
```

> ⚠️ 方法三会导致密钥泄露风险（如分享代码时），仅推荐用于本地快速测试。

---

## 第三步：验证配置

启动交互模式后，会自动检查配置状态：

```bash
cd scripts
python main.py
```

如果看到以下信息，说明配置成功：

```
[✅] 配置加载完成 | 模型: deepseek-chat | 数据目录: data
```

如果看到：

```
[⚠️] 配置不完整，缺少: DEEPSEEK_API_KEY
```

请检查 `.env` 文件是否正确创建，或环境变量是否正确设置。

---

## API 计费说明

DeepSeek 的 API 按 token 计费：

| 模型 | 输入价格 | 输出价格 |
|------|---------|---------|
| deepseek-chat | ¥0.14 / 1M tokens | ¥0.28 / 1M tokens |

每次请求的 token 消耗约 500-1500 tokens，成本极低。

> 💡 建议设置预算上限：在 DeepSeek 控制台 -> 费用管理 -> 设置月度预算。

---

## API 兼容性

本工具支持兼容 OpenAI API 格式的其他 API 提供商，只需修改 `.env` 中的配置：

```ini
# 使用其他兼容 API
DEEPSEEK_BASE_URL=https://your-api-provider.com
DEEPSEEK_MODEL=your-model-name
```

---

## 常见问题

### Q: API 请求超时怎么办？
- 检查网络连接，校园网可能需要配置代理
- 在 `.env` 中增大 `API_TIMEOUT` 值（默认 30 秒）

### Q: 没有 API 密钥能否使用？
- 大部分功能需要 API 密钥
- 饮食管家的基础营养估算（减少功能）可以离线使用，但精度较低
- 建议申请免费额度

### Q: 如何更换其他 AI 模型？
- 修改 `.env` 中的 `DEEPSEEK_MODEL` 为其他模型名
- 修改 `DEEPSEEK_BASE_URL` 可切换 API 提供商
