# AI新闻聚合网站

一个基于Python Flask的AI新闻聚合网站，支持PC浏览器和手机浏览器访问。

## 方案概览

本项目采用前后端分离架构：
- 后端：Python Flask提供Web服务和API接口
- 前端：HTML5 + CSS3 + JavaScript实现响应式页面
- 数据采集：使用requests和BeautifulSoup实现新闻数据抓取
- 定时任务：使用APScheduler实现自动化采集

## 目录结构

```
aiNews/
├── app.py              # Flask主应用
├── scraper.py          # 新闻爬虫模块
├── scheduler.py        # 定时任务调度器
├── requirements.txt    # 项目依赖
├── README.md           # 项目说明
├── templates/
│   └── index.html      # 主页模板
└── static/
    ├── css/
    │   └── style.css   # 样式文件
    └── js/
        └── script.js   # JavaScript脚本
```

## 核心代码

### 后端Flask应用 (app.py)
```python
from flask import Flask, render_template, jsonify
import os

app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['SECRET_KEY'] = 'your-secret-key-here'

# 模拟新闻数据
SAMPLE_NEWS = [/* ... */]

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/news')
def get_news():
    return jsonify(SAMPLE_NEWS)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
```

### 新闻爬虫模块 (scraper.py)
```python
import requests
from bs4 import BeautifulSoup
import json
import time
from datetime import datetime

class NewsScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
    def scrape_source(self, source):
        # 实现新闻抓取逻辑
        pass
    
    def scrape_all(self):
        # 抓取所有新闻源
        pass
        
    def save_to_file(self, articles, filename='news_data.json'):
        # 保存新闻数据到文件
        pass
```

### 定时任务调度器 (scheduler.py)
```python
from apscheduler.schedulers.blocking import BlockingScheduler
from scraper import NewsScraper
import logging

def scheduled_scraping():
    # 定时抓取任务
    pass

def main():
    scheduler = BlockingScheduler()
    # 添加定时任务
    scheduler.add_job(scheduled_scraping, 'cron', hour=9, minute=0)
    scheduler.add_job(scheduled_scraping, 'interval', hours=1)
    scheduler.start()

if __name__ == '__main__':
    main()
```

### 前端页面 (templates/index.html)
```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI新闻聚合</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='css/style.css') }}">
</head>
<body>
    <header>
        <h1>AI新闻聚合</h1>
        <p>汇集最新AI资讯，掌握前沿动态</p>
    </header>
    <main>
        <div id="news-container"></div>
    </main>
    <script src="{{ url_for('static', filename='js/script.js') }}"></script>
</body>
</html>
```

### 前端样式 (static/css/style.css)
```css
/* 响应式设计，适配PC和手机浏览器 */
body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto;
    background-color: #f5f5f5;
}

.news-card {
    background: white;
    border-radius: 10px;
    box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    margin-bottom: 1.5rem;
}

@media (max-width: 768px) {
    /* 手机端适配 */
}
```

### 前端脚本 (static/js/script.js)
```javascript
document.addEventListener('DOMContentLoaded', function() {
    const newsContainer = document.getElementById('news-container');
    newsContainer.innerHTML = '<div class="loading">正在加载新闻...</div>';
    
    fetch('/api/news')
        .then(response => response.json())
        .then(newsData => {
            // 渲染新闻列表
        })
        .catch(error => {
            console.error('获取新闻数据失败:', error);
        });
});
```

## 部署步骤

1. **安装依赖**：
   ```bash
   pip install -r requirements.txt
   ```

2. **运行Web服务**：
   ```bash
   python app.py
   ```
   访问 http://localhost:5000 查看网站

3. **运行定时爬虫**：
   ```bash
   python scheduler.py
   ```
   启动定时任务，每小时自动抓取新闻

4. **配置新闻源**：
   编辑 scraper.py 中的 NEWS_SOURCES 配置实际的新闻源URL和选择器

## 技术栈

- 后端：Python 3.8+, Flask 3.0
- 前端：HTML5, CSS3, JavaScript (ES6)
- 爬虫：requests, BeautifulSoup
- 定时任务：APScheduler
- 部署：支持Linux/Windows/macOS

## 功能特点

- 响应式设计，完美适配PC和手机浏览器
- 自动化新闻采集，支持定时任务
- 简洁美观的UI界面
- 易于扩展的模块化设计