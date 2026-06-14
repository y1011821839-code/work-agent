# 🤖 智能办公助手 Agent

基于 LangChain ReAct 架构和 千问 模型构建的智能办公助手，支持自然语言交互，自动调用工具完成各类办公任务。

## ✨ 功能特性

- **📧 邮件管理** - 查看未读邮件、发送邮件
- **📄 文档处理** - 读取 Word、PDF、PPT、文本文件
- **🌐 网页采集** - 抓取网页内容、搜索信息
- **📊 报告生成** - 自动生成 Word 报告、Excel 表格

## 🛠️ 技术栈

- **框架**: LangChain + LangGraph
- **LLM**: qwen3.7-plus
- **前端**: Streamlit
- **文档处理**: python-docx, PyPDF2, python-pptx
- **网页采集**: requests, BeautifulSoup4
- **报告生成**: python-docx, openpyxl
- **日志**: loguru

## 📋 环境要求

- Python 3.10+
- 千问 API Key
- (可选) 邮箱账号（用于邮件功能）

## 🚀 快速开始

### 1. 安装依赖

```bash
# 推荐使用虚拟环境
conda activate myenv  # 或使用其他虚拟环境

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境

复制并修改配置文件：

```bash
copy .env.example .env
```

编辑 `.env` 文件：

```ini
# LLM 配置（必须）
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen3.7-plus

# 邮箱配置（可选）
EMAIL_ADDRESS=your-email@example.com
EMAIL_PASSWORD=your-email-password
EMAIL_IMAP_SERVER=imap.example.com
EMAIL_SMTP_SERVER=smtp.example.com
```

### 3. 启动应用

**方式一：Web 界面（推荐）**

```bash
python app.py --mode web
```

然后访问 `http://localhost:8501`

**方式二：命令行模式**

```bash
python app.py --mode cli
```

## 📁 项目结构

```
智能办公助手/
├── app.py                    # 主入口
├── .env                      # 环境配置
├── .env.example              # 配置示例
├── requirements.txt          # 依赖列表
├── src/
│   ├── config.py             # 全局配置类
│   ├── agent/
│   │   ├── core.py           # Agent 核心引擎
│   │   └── tools.py          # 工具注册中心
│   ├── modules/
│   │   ├── email_module.py   # 邮件处理模块
│   │   ├── document_module.py # 文档处理模块
│   │   ├── web_module.py     # 网页采集模块
│   │   └── report_module.py  # 报告生成模块
│   └── utils/
│       └── logger.py         # 日志工具
└── frontend/
    └── streamlit_app.py      # Web 界面
```

## 📖 使用示例

### 基本对话

```
👤 你: 现在几点了？
🤖 小智: 当前时间：2024年01月15日 10:30:00

👤 你: 计算 2+3*4
🤖 小智: 2+3*4 = 14
```

### 文档处理

```
👤 你: 读取 D:\文档\报告.docx
🤖 小智: 📄 Word 文档 [报告.docx]：
         这是文档内容...
```

### 网页采集

```
👤 你: 搜索 人工智能发展趋势
🤖 小智: 🔍 搜索 "人工智能发展趋势" 结果：
         1. 人工智能的未来发展方向 - 新浪科技
            https://tech.sina.com.cn/...
```

### 报告生成

```
👤 你: 生成一份工作周报，标题是"2024年第1周周报"，内容包括本周完成的工作和下周计划
🤖 小智: ✅ Word 报告已生成：output/2024年第1周周报.docx
```

### 邮件功能

```
👤 你: 查看未读邮件
🤖 小智: 📬 未读邮件（共 3 封）：
         1. 张三 - 项目进度汇报
         2. 李四 - 会议邀请
```

## ⚙️ 配置说明

### 邮箱配置注意事项

1. **QQ 邮箱**: 需要开启 IMAP/SMTP，使用授权码而非密码
2. **163 邮箱**: 同样需要开启 IMAP/SMTP
3. **企业邮箱**: 请咨询管理员获取 IMAP/SMTP 服务器地址

### 可选配置

```ini
# 输出目录（默认 output/）
OUTPUT_DIR=output

# LLM 参数
LLM_TEMPERATURE=0.3
LLM_MAX_TOKENS=4096
```
