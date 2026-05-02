# 👗 AI 虚拟试穿系统

一个基于 Python 和国产大模型的智能衣服试穿程序，支持全身照检测、AI 尺码分析和虚拟试穿效果生成。

## ✨ 功能特性

- 📸 **全身照检测**：使用 MediaPipe 自动检测上传的照片是否为全身照
- 📏 **AI 尺码分析**：基于大模型视觉能力分析用户体型，推荐合适的服装尺码
- 👕 **虚拟试穿**：输入衣服描述或电商链接，AI 生成试穿效果描述
- 🔧 **多模型支持**：支持多种国产大模型 API（通义千问、智谱 AI、文心一言、星火大模型）
- 🖥️ **友好界面**：基于 Gradio 的现代化 Web 界面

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
├── config.py                    # 配置文件
├── full_body_detector.py        # 全身照检测模块
├── size_analyzer.py             # AI 尺码分析模块
├── tryon_generator.py           # 虚拟试穿生成模块
├── requirements.txt             # 依赖包列表
├── .env.example                 # 环境变量模板
└── README.md                    # 本文档
```

## 🚀 快速开始

### 1. 环境准备

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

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

# 通义千问 (阿里云) - 推荐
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

#### 通义千问（推荐）

1. 访问 [阿里云灵积](https://dashscope.console.aliyun.com/)
2. 开通 DashScope 服务
3. 生成 API-KEY
4. 在 `QWEN_VISION_MODEL` 中选择视觉模型（如 `qwen-vl-max`）

#### 智谱 AI

1. 访问 [智谱 AI 开放平台](https://open.bigmodel.cn/)
2. 注册账号并获取 API 密钥
3. 注意：智谱 API 密钥格式为 `{api_key}.{api_secret}`

#### 其他模型

- 文心一言：[百度智能云](https://console.bce.baidu.com/)
- 星火大模型：[讯飞开放平台](https://www.xfyun.cn/)

### 4. 运行程序

```bash
python app.py
```

程序启动后，访问浏览器显示的地址（通常是 `http://localhost:7860`）

## 📖 使用指南

### 第一步：上传并检测照片

1. 点击上传按钮，选择您的全身照片
2. （可选）填写性别、身高、体重、年龄等信息，帮助 AI 更准确分析
3. 点击「🔍 检测全身照」按钮
4. 系统会自动检测照片是否为全身照：
   - ✅ **通过**：照片包含从头到脚的完整身体
   - ❌ **不通过**：请重新上传包含完整身体的照片

### 第二步：AI 尺码分析

1. 通过全身照检测后，「🧠 开始分析尺码」按钮会显示
2. 点击按钮，AI 将分析您的照片并推荐合适的尺码
3. 分析结果包括：
   - 推荐尺码（如 M、L、XL）
   - 估计的身高体重范围
   - 体型分析
   - 多国尺码对照表
   - 穿衣搭配建议

### 第三步：虚拟试穿

1. 在「衣服描述或链接」输入框中输入：
   - **文字描述**：如「一件蓝色休闲衬衫」、「黑色修身西装」
   - **电商链接**：粘贴淘宝、京东等商品链接
2. 点击「✨ 生成虚拟试穿效果」按钮
3. AI 将生成试穿效果描述，包括：
   - 整体评分（1-10 分）
   - 尺码合身度判断
   - 风格匹配度
   - 详细的视觉效果描述
   - 搭配建议

## 🛠️ 技术栈

- **界面框架**：Gradio
- **姿态检测**：MediaPipe Pose
- **图像处理**：OpenCV、Pillow
- **HTTP 请求**：Requests
- **大模型 API**：
  - 通义千问（阿里云）
  - 智谱 AI
  - 文心一言（百度）
  - 星火大模型（科大讯飞）

## ⚠️ 注意事项

1. **照片质量**：请上传清晰的全身照，确保从头到脚都在照片中
2. **API 费用**：使用大模型 API 可能会产生费用，请参考各平台定价
3. **结果仅供参考**：
   - 尺码分析基于 AI 视觉推断，实际请以商品尺码表为准
   - 虚拟试穿效果为文字描述，非真实图像生成
4. **隐私保护**：本程序不会存储您的照片，所有处理均在本地或通过加密的 API 调用进行

## 🔧 高级配置

### 修改全身照检测阈值

编辑 `config.py` 中的 `FULL_BODY_THRESHOLD`：

```python
FULL_BODY_THRESHOLD = 0.7  # 身体高度占比阈值
```

### 切换默认模型

修改 `.env` 中的 `DEFAULT_MODEL_PROVIDER`：

```env
DEFAULT_MODEL_PROVIDER=qwen    # 通义千问
# 或
DEFAULT_MODEL_PROVIDER=zhipu   # 智谱 AI
```

## 📝 开发计划

- [ ] 支持真实图像生成（如 Stable Diffusion）
- [ ] 添加更多体型检测指标
- [ ] 支持历史记录保存
- [ ] 添加批量处理功能
- [ ] 支持更多电商平台链接解析

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

## 📞 联系方式

如有问题或建议，欢迎通过 Issues 联系。

---

⭐ 如果这个项目对你有帮助，请给个 Star 支持一下！
