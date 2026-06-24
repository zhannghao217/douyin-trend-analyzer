# 📊 抖音 & 小红书关键词热度分析工具

> 输入任意关键词，自动分析抖音 + 小红书的讨论热度、互动数据、关联热词，生成可视化报告。

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. Web 看板（推荐）
python main.py web
# 浏览器打开 http://localhost:5000

# 3. 命令行分析
python main.py "AI绘画"              # 双平台分析
python main.py "减肥方法" --demo     # 演示模式（无需网络）
python main.py "Python" --export     # 导出 JSON 报告
```

## 功能

| 功能 | 说明 |
|------|------|
| 🔍 双平台搜索 | 抖音 + 小红书关键词帖子抓取 |
| 📈 热度评分 | 综合点赞/评论/分享/数量计算 0-100 热度分 |
| 🏷️ 关联热词 | 平台搜索建议 & 关联关键词挖掘 |
| 📊 Web 看板 | Flask 可视化仪表盘，支持关键词对比 |
| 📁 数据导出 | JSON 格式报告，可二次分析 |
| 🎭 演示模式 | 无网络时展示完整 Demo 数据 |

## 项目结构

```
trend-analyzer/
├── main.py          # CLI 入口 & 命令行分析
├── scraper.py       # 爬虫核心（数据模型 + 搜索 + 评分引擎）
├── dashboard.py     # Flask Web 看板 API
├── templates/
│   └── index.html   # Web 前端界面
├── requirements.txt
└── README.md
```

## 技术栈

- **Python 3.9+**
- **Flask** — Web 框架
- **BeautifulSoup4** — HTML 解析
- **Requests** — HTTP 请求
- **Pandas + Matplotlib** — 数据处理 & 图表

## Upwork Profile 描述

> Built a keyword trend analyzer for Douyin (TikTok China) & Xiaohongshu. Scrapes real-time post data, computes composite trend scores (0-100), suggests related keywords, and visualizes results in a Flask dashboard. Stack: Python, Flask, BeautifulSoup, Pandas.

---

*Made for portfolio showcase*
