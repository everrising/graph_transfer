# 👗 AI 虚拟试穿系统

一个基于 Python 和国产大模型的智能衣服试穿程序，支持全身照检测、AI 尺码分析和虚拟试穿效果生成。

## ✨ 功能特性

- 📸 **全身照检测**：使用 MediaPipe 自动检测上传的照片是否为全身照
- 📏 **AI 尺码分析**：基于大模型视觉能力分析用户体型，推荐合适的服装尺码
- 👕 **虚拟试穿**：输入衣服描述或电商链接，AI 生成试穿效果描述
- 🔧 **多模型支持**：支持多种国产大模型 API（通义千问、智谱 AI、文心一言、星火大模型）
- 🖥️ **多种界面**：提供 Web 界面和命令行界面两种使用方式

## 📁 项目结构

```
graph_transfer/
├── ai_clients/                 # 大模型 API 客户端
│   ├── __init__.py
│   ├── base_client.py          # 客户端基类
│   ├── client_factory.py       # 客户端工厂
│   ├── qwen_client.py          # 通义千问客户端
│   ├── wenxin_client.py        # 文心一言客户端
│   ├── xinghuo_client.py       # 星火大模型客户端
│   └── zhipu_client.py         # 智谱 AI 客户端
├── app.py                       # Gradio Web 应用主程序
├── cli_demo.py                  # 命令行版本
├── config.py                    # 配置文件
├── full_body_detector.py        # 全身照检测模块
├── size_analyzer.py             # AI 尺码分析模块
├── tryon_generator.py           # 虚拟试穿生成模块
├── requirements.txt             # 依赖包列表
├── .env.example                 # 环境变量模板
└── README.md                    # 本文档
```

## 🚀 快速开始

### 1. 环境准备（推荐使用干净的虚拟环境）

由于某些环境可能存在依赖冲突，**强烈建议**在干净的虚拟环境中运行：

```bash
# 创建新的虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 升级 pip
python -m pip install --upgrade pip

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置 API 密钥

复制 `.env.example` 为 `.env`：

```bash
copy .env.example .env
```

编辑 `.env` 文件，配置您的 API 密钥：

```env
# 选择默认模型提供商 (qwen, zhipu, wenxin, xinghuo)
DEFAULT_MODEL_PROVIDER=qwen

# 通义千问 (阿里云) - 推荐，视觉分析支持最好
QWEN_API_KEY=your_qwen_api_key_here
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
QWEN_VISION_MODEL=qwen-vl-max
QWEN_TEXT_MODEL=qwen-plus

# 智谱 AI
ZHIPU_API_KEY=your_zhipu_api_key_here
ZHIPU_BASE_URL=https://open.bigmodel.cn/api/paas/v4

# 文心一言 (百度)
WENXIN_API_KEY=your_wenxin_api_key_here
WENXIN_SECRET_KEY=your_wenxin_secret_key_here

# 星火大模型 (科大讯飞)
XINGHUO_API_KEY=your_xinghuo_api_key_here
XINGHUO_APP_ID=your_xinghuo_app_id_here
XINGHUO_API_SECRET=your_xinghuo_api_secret_here
```

### 3. 获取 API 密钥

#### 通义千问（推荐，免费额度最多）

1. 访问 [阿里云灵积](https://dashscope.console.aliyun.com/)
2. 开通 DashScope 服务（新用户有免费额度）
3. 在「API-KEY 管理」中生成 API-KEY
4. 将密钥填入 `.env` 的 `QWEN_API_KEY`

#### 智谱 AI

1. 访问 [智谱 AI 开放平台](https://open.bigmodel.cn/)
2. 注册账号并获取 API 密钥
3. 注意：智谱 API 密钥格式为 `{api_key}.{api_secret}`

#### 其他模型

- 文心一言：[百度智能云](https://console.bce.baidu.com/)
- 星火大模型：[讯飞开放平台](https://www.xfyun.cn/)

### 4. 运行程序

提供两种运行方式：

#### 方式一：Web 界面（推荐）

```bash
python app.py
```

程序启动后会显示访问地址（如 `http://127.0.0.1:7860` 或公开链接），在浏览器中打开即可使用。

#### 方式二：命令行界面

如果 Web 界面启动遇到问题（如依赖冲突），可以使用命令行版本：

```bash
python cli_demo.py
```

命令行版本完全独立，不依赖 Gradio，适合各种环境。

## 📖 使用指南

### Web 界面使用流程

#### 第一步：上传并检测照片

1. 在「步骤 1」标签页中点击上传按钮，选择您的全身照片
2. （可选）填写性别、身高、体重、年龄等信息，帮助 AI 更准确分析
3. 点击「🔍 检测全身照」按钮
4. 系统会自动检测照片是否为全身照：
   - ✅ **通过**：照片包含从头到脚的完整身体
   - ❌ **不通过**：请重新上传包含完整身体的照片

#### 第二步：AI 尺码分析

1. 通过全身照检测后，切换到「步骤 2」标签页
2. 点击「🧠 开始分析尺码」按钮
3. AI 将分析您的照片并推荐合适的尺码
4. 分析结果包括：
   - 推荐尺码（如 M、L、XL）
   - 估计的身高体重范围
   - 体型分析
   - 多国尺码对照表
   - 穿衣搭配建议

#### 第三步：虚拟试穿

1. 切换到「步骤 3」标签页
2. 在「衣服描述或链接」输入框中输入：
   - **文字描述**：如「一件蓝色休闲衬衫」、「黑色修身西装」
   - **电商链接**：粘贴淘宝、京东等商品链接
3. 点击「✨ 生成虚拟试穿效果」按钮
4. AI 将生成试穿效果描述，包括：
   - 整体评分（1-10 分）
   - 尺码合身度判断
   - 风格匹配度
   - 详细的视觉效果描述
   - 搭配建议

### 命令行界面使用流程

运行 `python cli_demo.py` 后，按照菜单提示操作：

```
===============================================================
📍 主菜单
===============================================================
  1. 全身照检测
  2. AI 尺码分析
  3. 虚拟试穿
  4. 完整流程（检测 → 分析 → 试穿）
  5. 查看配置信息
  0. 退出程序
===============================================================

🎯 请选择操作 (0-5): 
```

- **选择 4**：可以一键完成完整流程
- **选择 5**：查看 API 密钥配置状态

## 🛠️ 技术栈

- **界面框架**：Gradio（Web 界面）
- **姿态检测**：MediaPipe Pose
- **图像处理**：OpenCV、Pillow
- **HTTP 请求**：Requests
- **环境变量**：python-dotenv
- **JWT 认证**：pyjwt（智谱 AI）
- **大模型 API**：
  - 通义千问（阿里云）- OpenAI 兼容 API
  - 智谱 AI - JWT 认证
  - 文心一言（百度）- OAuth 认证
  - 星火大模型（科大讯飞）- 签名认证

## ⚠️ 常见问题

### 问题 1：Gradio 启动失败

**错误信息**：
- `TypeError: unhashable type: 'dict'`
- `ValueError: When localhost is not accessible`

**原因**：当前环境存在依赖冲突（如 Anaconda 预装库与项目依赖冲突）

**解决方案**：

1. **使用命令行版本**（最简单）：
   ```bash
   python cli_demo.py
   ```

2. **创建干净的虚拟环境**：
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   ```

3. **检查代理设置**：
   如果使用代理，请确保 `localhost` 或 `127.0.0.1` 在代理例外列表中。

### 问题 2：API 调用失败

**错误信息**：API 密钥无效、模型不支持等

**解决方案**：

1. 检查 `.env` 中的 API 密钥是否正确
2. 确认选择的模型提供商是否支持视觉分析：
   - ✅ 通义千问：支持 `qwen-vl-max` 视觉模型
   - ✅ 智谱 AI：支持 `glm-4v` 视觉模型
   - ⚠️ 文心一言/星火：当前版本主要支持文本
3. 检查账户余额或免费额度是否已用完

### 问题 3：照片检测失败

**错误信息**：检测不到全身

**解决方案**：

1. 确保照片清晰，光线充足
2. 确保照片包含**从头到脚**的完整身体
3. 照片中人物应该是站立姿势
4. 尽量避免遮挡（如帽子、口罩遮挡面部，或裤子遮挡脚踝）

### 问题 4：依赖安装失败

**解决方案**：

1. 升级 pip：
   ```bash
   python -m pip install --upgrade pip
   ```

2. 使用国内镜像源：
   ```bash
   pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
   ```

## 🔧 高级配置

### 修改全身照检测阈值

编辑 `config.py` 中的 `FULL_BODY_THRESHOLD`：

```python
FULL_BODY_THRESHOLD = 0.7  # 身体高度占比阈值，0.0-1.0
```

- 提高阈值：更严格，要求身体占比更大
- 降低阈值：更宽松，更容易通过检测

### 切换默认模型

修改 `.env` 中的 `DEFAULT_MODEL_PROVIDER`：

```env
DEFAULT_MODEL_PROVIDER=qwen    # 通义千问（推荐）
# 或
DEFAULT_MODEL_PROVIDER=zhipu   # 智谱 AI
```

### 自定义模型参数

编辑 `.env` 可以修改模型参数：

```env
# 通义千问视觉模型
QWEN_VISION_MODEL=qwen-vl-max  # 或 qwen-vl-plus

# 文本模型
QWEN_TEXT_MODEL=qwen-plus       # 或 qwen-max, qwen-turbo
```

## 📝 开发计划

- [ ] 支持真实图像生成（如 Stable Diffusion）
- [ ] 添加更多体型检测指标
- [ ] 支持历史记录保存
- [ ] 添加批量处理功能
- [ ] 支持更多电商平台链接解析
- [ ] 添加视频演示和示例
- [ ] 制作 Docker 镜像方便部署

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

## 📞 联系方式

如有问题或建议，欢迎通过 Issues 联系。

---

⭐ 如果这个项目对你有帮助，请给个 Star 支持一下！
