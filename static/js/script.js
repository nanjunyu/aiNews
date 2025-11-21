// 页面加载完成后执行
document.addEventListener('DOMContentLoaded', function () {
    // 检查当前页面是否为详情页
    if (window.location.pathname.startsWith('/news/')) {
        loadNewsDetail();
    } else {
        loadNewsList();
    }
});

function loadNewsList() {
    // 获取新闻容器
    const newsContainer = document.getElementById('news-container');

    // 显示加载状态
    newsContainer.innerHTML = '<div class="loading">正在加载新闻...</div>';

    // 从API获取新闻数据
    fetch('/api/news', { headers: { 'Accept': 'application/json; charset=utf-8' } })
        .then(response => response.json())
        .then(newsData => {
            // 清空容器
            newsContainer.innerHTML = '';

            // 如果没有新闻数据
            if (newsData.length === 0) {
                newsContainer.innerHTML = '<div class="loading">暂无新闻数据</div>';
                return;
            }

            // 渲染新闻列表
            newsData.forEach((news, index) => {
                const newsCard = document.createElement('div');
                newsCard.className = 'news-card';
                // 转换换行符为<br>标签
                const formattedSummary = news.summary.replace(/\n/g, '<br>');
                newsCard.innerHTML = `
                    <div class="news-card-header">
                        <h2><a href="/news/${index}" class="news-link">${news.title}</a></h2>
                        <div class="meta">
                            <span class="source">${news.source}</span>
                            <span class="time">${news.publish_time}</span>
                        </div>
                    </div>
                    <div class="summary">
                        ${formattedSummary}
                    </div>
                `;
                newsContainer.appendChild(newsCard);
            });

            // 为所有新闻链接添加点击事件
            document.querySelectorAll('.news-link').forEach(link => {
                link.addEventListener('click', function (e) {
                    e.preventDefault();
                    const newsId = this.getAttribute('href').split('/').pop();
                    showNewsDetail(newsId);
                });
            });
        })
        .catch(error => {
            console.error('获取新闻数据失败:', error);
            newsContainer.innerHTML = '<div class="loading">加载新闻失败，请稍后重试</div>';
        });
}

function showNewsDetail(newsId) {
    // 保存当前滚动位置
    const scrollPosition = window.scrollY;
    localStorage.setItem('scrollPosition', scrollPosition);

    // 跳转到详情页
    window.location.href = `/news/${newsId}`;
}

function loadNewsDetail() {
    // 从URL中获取新闻ID
    const pathParts = window.location.pathname.split('/');
    const newsId = pathParts[pathParts.length - 1];

    // 从API获取新闻数据
    fetch('/api/news', { headers: { 'Accept': 'application/json; charset=utf-8' } })
        .then(response => response.json())
        .then(newsData => {
            const news = newsData[newsId];
            if (!news) {
                document.getElementById('news-container').innerHTML = '<div class="loading">新闻不存在</div>';
                return;
            }

            // 构建新闻详情内容
            const aiSummary = news.ai_summary || news.summary || '暂无摘要';
            const content = news.content || news.summary || '暂无详细内容';

            // 转换换行符为<br>标签
            const formattedSummary = aiSummary.replace(/\n/g, '<br>');
            const formattedContent = content.replace(/\n/g, '<br>');

            // 渲染新闻详情
            document.getElementById('news-container').innerHTML = `
                <div class="news-detail">
                    <a href="/" class="back-button">← 返回首页</a>
                    <div class="news-detail-card">
                        <div class="news-detail-header">
                            <h1>${news.title}</h1>
                            <div class="news-detail-meta">
                                <span class="source">${news.source}</span>
                                <span class="time">${news.publish_time}</span>
                            </div>
                        </div>
                        <div class="news-detail-content">
                            <div class="section-summary">
                                <h3>AI 智能摘要</h3>
                                <p>${formattedSummary}</p>
                            </div>
                            
                            <div class="section-content">
                                <h3>新闻正文</h3>
                                <p>${formattedContent}</p>
                            </div>
                            
                            <div class="section-link">
                                <h3>原始链接</h3>
                                <p>更多内容请访问：<a href="${news.url}" target="_blank" style="color: #667eea;">${news.url || '暂无链接'}</a></p>
                            </div>
                        </div>
                    </div>
                </div>
            `;

            // 为返回按钮添加点击事件
            document.querySelector('.back-button').addEventListener('click', function (e) {
                e.preventDefault();
                window.location.href = '/';
            });
        })
        .catch(error => {
            console.error('获取新闻详情失败:', error);
            document.getElementById('news-container').innerHTML = '<div class="loading">加载新闻详情失败，请稍后重试</div>';
        });
}