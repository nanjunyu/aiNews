import requests
from bs4 import BeautifulSoup
import json
import time
from datetime import datetime
import os
from urllib.parse import urljoin, urlparse
import asyncio
from playwright.async_api import async_playwright
import subprocess
import sys
import traceback

# 新增导入
try:
    from sumy.parsers.plaintext import PlaintextParser
    from sumy.nlp.tokenizers import Tokenizer
    from sumy.summarizers.text_rank import TextRankSummarizer
    from sumy.nlp.stemmers import Stemmer
    import jieba
    AI_SUMMARY_AVAILABLE = True
except ImportError:
    AI_SUMMARY_AVAILABLE = False
    print("警告：未安装sumy或jieba，将使用基础摘要功能")

# 新闻源配置
NEWS_SOURCES = [
    {
        'name': '雷锋网',
        'url': 'https://www.leiphone.com/',
        'selector': 'div.word',
        'title_selector': 'h3 a',
        'summary_selector': '.des',
        'time_selector': '.time'
    }
]

class NewsScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
    
    def scrape_leiphone_source(self, source):
        """专门处理雷锋网新闻源"""
        try:
            print(f"正在抓取 {source['name']}...")
            response = self.session.get(source['url'], timeout=10)
            response.raise_for_status()
            response.encoding = 'utf-8'
            
            soup = BeautifulSoup(response.text, 'html.parser')
            news_items = soup.select(source['selector'])
            
            print(f"从 {source['name']} 找到 {len(news_items)} 条新闻项")
            
            articles = []
            # 取前50条
            for item in news_items[:50]:
                try:
                    title_elem = item.select_one(source['title_selector'])
                    summary_elem = item.select_one(source['summary_selector'])
                    time_elem = item.select_one(source['time_selector'])
                    
                    # 获取标题和链接
                    title = ''
                    news_url = source['url']
                    if title_elem:
                        title = title_elem.get_text(strip=True)
                        # 尝试获取新闻的具体链接
                        href = title_elem.get('href')
                        if href:
                            news_url = urljoin(source['url'], href)
                    
                    summary = summary_elem.get_text(strip=True) if summary_elem else ''
                    publish_time = time_elem.get_text(strip=True) if time_elem else datetime.now().strftime('%Y-%m-%d %H:%M')
                    
                    if title:  # 只有标题不为空才添加
                        article = {
                            'title': title,
                            'summary': summary[:200] + '...' if len(summary) > 200 else summary,
                            'source': source['name'],
                            'publish_time': publish_time,
                            'url': news_url
                        }
                        
                        # 如果有具体的新闻链接，尝试获取详情内容
                        if news_url != source['url']:
                            try:
                                detail_content = self.scrape_news_detail(news_url)
                                if detail_content:
                                    article['content'] = detail_content
                            except Exception as e:
                                print(f"获取新闻详情时出错: {e}")
                        
                        articles.append(article)
                except Exception as e:
                    print(f"解析单条新闻时出错: {e}")
                    continue
                    
            print(f"从 {source['name']} 成功抓取 {len(articles)} 条新闻")
            return articles
        except Exception as e:
            print(f"抓取 {source['name']} 时出错: {e}")
            return []
    
    async def scrape_infoq_with_playwright(self):
        """使用Playwright抓取InfoQ热榜数据"""
        try:
            async with async_playwright() as pw:
                # 使用无头模式
                browser = await pw.chromium.launch(headless=True)
                context = await browser.new_context()
                page = await context.new_page()

                # 用字典来存储抓到的数据
                hotlist_container = {"data": None}

                async def capture_response(response):
                    if "/public/v1/article/hot-list" in response.url or "getHotList" in response.url:
                        try:
                            json_data = await response.json()
                            hotlist_container["data"] = json_data
                            print(f"捕获到热榜数据，URL: {response.url}")
                        except Exception as e:
                            print(f"解析响应数据时出错: {e}")

                page.on("response", capture_response)

                await page.goto("https://www.infoq.cn/hotlist?tag=day", wait_until="networkidle")
                # 增加等待时间
                await asyncio.sleep(10)

                if hotlist_container["data"] is None:
                    print("未捕获到热榜数据，尝试其他方法...")
                    # 尝试直接访问API接口
                    try:
                        api_url = "https://www.infoq.cn/public/v1/article/hot-list"
                        api_response = await page.request.get(api_url)
                        if api_response.status == 200:
                            json_data = await api_response.json()
                            hotlist_container["data"] = json_data
                            print("通过API接口获取到热榜数据")
                    except Exception as e:
                        print(f"通过API接口获取数据时出错: {e}")
                
                if hotlist_container["data"] is None:
                    await browser.close()
                    return []

                raw_data = hotlist_container["data"]
                news_list = []

                # 解析成目标 JSON 格式
                data_items = raw_data.get("data", [])
                print(f"获取到 {len(data_items)} 条数据")
                
                for item in data_items[:50]:  # 取前50条
                    news_item = {
                        "title": item.get("article_title", ""),
                        "summary": item.get("article_summary", ""),
                        "source": "InfoQ",
                        "publish_time": item.get("publish_time", ""),
                        "url": f"https://www.infoq.cn/article/{item.get('aid', '')}",
                        "content": item.get("content_short", "")
                    }
                    # 确保标题不为空
                    if news_item["title"]:
                        news_list.append(news_item)

                await browser.close()
                return news_list
        except Exception as e:
            print(f"使用Playwright抓取InfoQ数据时出错: {e}")
            traceback.print_exc()
            return []

    def scrape_infoq_source(self, source):
        """专门处理InfoQ新闻源"""
        try:
            print(f"正在抓取 {source['name']}...")
            # 使用Playwright抓取InfoQ数据
            articles = asyncio.run(self.scrape_infoq_with_playwright())
            print(f"从 {source['name']} 成功抓取 {len(articles)} 条新闻")
            return articles
        except Exception as e:
            print(f"抓取 {source['name']} 时出错: {e}")
            traceback.print_exc()
            return []

    def scrape_news_detail(self, news_url):
        """抓取新闻详情内容并提取关键信息"""
        try:
            response = self.session.get(news_url, timeout=10)
            response.raise_for_status()
            response.encoding = 'utf-8'
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 尝试多种可能的内容选择器
            content_selectors = [
                '.article-content',
                '.content',
                '.article-body',
                '.post-content',
                'article',
                '.main-content',
                '.news-content',
                '.article-txt',
                '.content-main',
                '.article-main'
            ]
            
            content = ""
            for selector in content_selectors:
                content_elem = soup.select_one(selector)
                if content_elem:
                    # 移除脚本和样式标签
                    for script in content_elem(["script", "style", "nav", "header", "footer"]):
                        script.decompose()
                    content = content_elem.get_text(strip=True)
                    if content:
                        break
            
            # 如果没找到内容，尝试获取页面主体文本
            if not content:
                body = soup.find('body')
                if body:
                    # 移除脚本和样式标签
                    for script in body(["script", "style", "nav", "header", "footer", "aside"]):
                        script.decompose()
                    content = body.get_text(strip=True)
            
            # 提取关键信息
            if content:
                key_info = self.extract_key_info(content)
                return key_info
            
            return ""
        except Exception as e:
            print(f"抓取新闻详情 {news_url} 时出错: {e}")
            return ""
    
    def extract_key_info(self, content):
        """从新闻内容中提取关键信息"""
        if not content:
            return ""
        
        # 使用AI摘要算法（如果可用）
        if AI_SUMMARY_AVAILABLE:
            try:
                return self._ai_summarize(content)
            except Exception as e:
                print(f"AI摘要失败，使用基础摘要: {e}")
        
        # 基础摘要算法（原有的实现）
        # 截取前2000个字符进行分析
        text = content[:2000] if len(content) > 2000 else content
        
        # 简单的关键信息提取逻辑
        lines = text.split('\n')
        key_points = []
        
        # 提取可能的要点
        for line in lines:
            line = line.strip()
            # 跳过太短的行
            if len(line) < 10:
                continue
            # 跳过可能的无关内容
            if any(keyword in line for keyword in ['版权声明', '转载请注明', '编辑推荐', '相关阅读', '浏览器', '临时链接', '文章预览', '发私信', '发送0', '本文作者', '导语', '正文', '人工智能开发者', '人工智能正文', '雷峰早报正文', '作者｜', '编辑｜', '公众号', '联系咨询', '雷峰网', 'AI智能摘要']):
                continue
            # 添加更严格的过滤规则
            if '您正在使用IE低版浏览器' in line or '为了您的雷峰网账号安全' in line:
                continue
            # 添加可能的重要句子
            if len(line) > 20 and len(line) < 300:
                # 清理一些无关的文本
                cleaned_line = line.replace('您正在使用IE低版浏览器，为了您的雷峰网账号安全和更好的产品体验，强烈建议使用更快更安全的浏览器此为临时链接，仅用于文章预览，将在时失效', '')
                cleaned_line = cleaned_line.replace('人工智能', '').replace('正文', '').replace('发送0', '').replace('(公众号：雷峰网)', '')
                cleaned_line = cleaned_line.replace('AI智能摘要', '').replace('1.', '').replace('2.', '').replace('3.', '').replace('4.', '').replace('5.', '').replace('6.', '').replace('7.', '').replace('8.', '')
                cleaned_line = cleaned_line.replace('发私信给', '').replace('本文作者：', '').replace('导语：', '')
                cleaned_line = cleaned_line.replace('场景驱动，协同创新 2025人工智能+大会共绘AI下一个十年', '')
                cleaned_line = cleaned_line.replace('刘欣编辑发私信', '').replace('当月热门文章', '').replace('最新文章', '')
                # 移除时间戳格式的文本
                import re
                cleaned_line = re.sub(r'^[^\u4e00-\u9fa5]{0,10}[\u4e00-\u9fa5]{2,4}[0-9]{4}-[0-9]{2}-[0-9]{2}', '', cleaned_line)
                if not any(char.isdigit() for char in cleaned_line[:10]):
                    if cleaned_line and len(cleaned_line) > 15:  # 增加最小长度要求
                        key_points.append(cleaned_line)
            # 如果已经收集了足够的要点，就停止
            if len(key_points) >= 6:  # 减少要点数量
                break
        
        # 如果没有提取到要点，返回原文的前几句话
        if not key_points:
            sentences = [s.strip() for s in text.split('。') if len(s.strip()) > 15]  # 增加最小长度要求
            key_points = sentences[:4]  # 减少要点数量
        
        # 格式化输出 - 按照项目规范使用更清晰的格式
        if key_points:
            formatted_info = "【AI智能摘要】\n"
            formatted_info += "=" * 50 + "\n"
            
            for i, point in enumerate(key_points, 1):
                # 过滤掉仍然包含无关内容的要点
                if '您正在使用IE低版浏览器' not in point and '临时链接' not in point and '发私信' not in point and '...全球顶尖创业团队' not in point:
                    # 在每个要点前添加换行，但减少换行数量
                    formatted_info += f"\n▶ 第{i}要点\n"
                    formatted_info += "-" * 30 + "\n"
                    # 限制每行长度，增加可读性
                    wrapped_text = self._wrap_text(point, 60)
                    formatted_info += f"{wrapped_text}\n"
            
            return formatted_info.strip()
        
        return "暂无详细内容摘要"
    
    def _wrap_text(self, text, width=60):
        """文本换行处理"""
        import textwrap
        # 使用textwrap进行换行处理
        wrapped_lines = textwrap.wrap(text, width=width)
        return '\n'.join(wrapped_lines)

    def _ai_summarize(self, text):
        """使用AI算法生成摘要"""
        if not AI_SUMMARY_AVAILABLE:
            return self.extract_key_info(text)
        
        try:
            # 使用jieba进行中文分词
            sentences = [s.strip() for s in text.split('。') if len(s.strip()) > 10]
            if not sentences:
                return "暂无摘要内容"
            
            # 限制处理的句子数量，避免处理过大的文本
            sentences = sentences[:50]  # 只处理前50个句子
            processed_text = '。'.join(sentences)
            
            # 使用TextRank算法生成摘要
            parser = PlaintextParser.from_string(processed_text, Tokenizer("chinese"))
            stemmer = Stemmer("chinese")
            summarizer = TextRankSummarizer(stemmer)
            
            # 生成摘要，获取5个最重要的句子
            summary_sentences = summarizer(parser.document, 5)
            
            if not summary_sentences:
                return self.extract_key_info(text)
            
            # 格式化输出
            formatted_info = "【AI智能摘要】\n"
            formatted_info += "=" * 50 + "\n"
            
            for i, sentence in enumerate(summary_sentences, 1):
                sentence_text = str(sentence)
                # 过滤掉太短的句子
                if len(sentence_text) > 10:
                    formatted_info += f"\n▶ 第{i}要点\n"
                    formatted_info += "-" * 30 + "\n"
                    # 限制每行长度，增加可读性
                    wrapped_text = self._wrap_text(sentence_text, 60)
                    formatted_info += f"{wrapped_text}\n"
            
            return formatted_info.strip()
        except RecursionError:
            print("AI摘要出现递归深度超限错误，使用基础摘要")
            return self.extract_key_info(text)
        except Exception as e:
            print(f"AI摘要处理出错: {e}")
            # 出错时回退到基础摘要算法
            return self.extract_key_info(text)
    
    def scrape_source(self, source):
        """抓取单个新闻源"""
        try:
            print(f"正在抓取 {source['name']}...")
            
            # 特殊处理InfoQ
            if source['name'] == 'InfoQ':
                return self.scrape_infoq_source(source)
            
            # 特殊处理雷锋网
            if source['name'] == '雷锋网':
                return self.scrape_leiphone_source(source)
            
            response = self.session.get(source['url'], timeout=10)
            response.raise_for_status()
            response.encoding = 'utf-8'
            
            soup = BeautifulSoup(response.text, 'html.parser')
            news_items = soup.select(source['selector'])
            
            print(f"从 {source['name']} 找到 {len(news_items)} 条新闻项")
            
            articles = []
            for item in news_items[:50]:  # 取前50条
                try:
                    title_elem = item.select_one(source['title_selector'])
                    summary_elem = item.select_one(source['summary_selector'])
                    time_elem = item.select_one(source['time_selector'])
                    
                    title = title_elem.get_text(strip=True) if title_elem else ''
                    summary = summary_elem.get_text(strip=True) if summary_elem else ''
                    publish_time = time_elem.get_text(strip=True) if time_elem else datetime.now().strftime('%Y-%m-%d %H:%M')
                    
                    # 获取新闻链接
                    news_url = source['url']
                    if title_elem and title_elem.get('href'):
                        news_url = urljoin(source['url'], title_elem.get('href'))
                    
                    if title:
                        article = {
                            'title': title,
                            'summary': summary[:200] + '...' if len(summary) > 200 else summary,
                            'source': source['name'],
                            'publish_time': publish_time,
                            'url': news_url
                        }
                        
                        # 获取详情内容
                        if news_url != source['url']:
                            try:
                                detail_content = self.scrape_news_detail(news_url)
                                if detail_content:
                                    article['content'] = detail_content
                            except Exception as e:
                                print(f"获取新闻详情时出错: {e}")
                        
                        articles.append(article)
                except Exception as e:
                    print(f"解析单条新闻时出错: {e}")
                    continue
            
            print(f"从 {source['name']} 成功抓取 {len(articles)} 条新闻")
            return articles
        except Exception as e:
            print(f"抓取 {source['name']} 时出错: {e}")
            return []
    
    def scrape_all(self):
        """抓取所有新闻源"""
        # 抓取InfoQ数据
        print("正在抓取InfoQ...")
        try:
            infoq_articles = self.scrape_infoq_source({'name': 'InfoQ'})
            infoq_articles = infoq_articles[:50]  # 取前50条
            print(f"InfoQ获取了 {len(infoq_articles)} 条新闻")
        except Exception as e:
            print(f"InfoQ数据抓取出错: {e}")
            infoq_articles = []
        
        # 抓取雷锋网数据
        print("正在抓取雷锋网...")
        leiphone_articles = []
        for source in NEWS_SOURCES:
            if source['name'] == '雷锋网':
                articles = self.scrape_leiphone_source(source)
                leiphone_articles = articles[:50]  # 取前50条
                print(f"雷锋网获取了 {len(leiphone_articles)} 条新闻")
                break
        
        # 合并数据
        all_articles = infoq_articles + leiphone_articles
        
        # 确保总数据量达到100条
        if len(all_articles) < 100:
            print(f"当前总数据量为 {len(all_articles)} 条，少于100条")
            # 如果InfoQ数据不足50条，从其他来源补充
            if len(infoq_articles) < 50:
                print("InfoQ数据不足50条，需要补充")
            # 如果雷锋网数据不足50条，从其他来源补充
            if len(leiphone_articles) < 50:
                print("雷锋网数据不足50条，需要补充")
        else:
            # 如果总数据超过100条，截取前100条
            all_articles = all_articles[:100]
            print(f"截取前100条新闻数据")
        
        print(f"InfoQ: {len(infoq_articles)}条, 雷锋网: {len(leiphone_articles)}条, 总计: {len(all_articles)}条")
        return all_articles
    
    def save_to_file(self, articles, filename='news_data.json'):
        """保存新闻数据到文件"""
        data = {
            'updated_at': datetime.now().isoformat(),
            'articles': articles
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
        print(f"已保存 {len(articles)} 条新闻到 {filename}")

def main():
    """主函数"""
    scraper = NewsScraper()
    articles = scraper.scrape_all()
    scraper.save_to_file(articles)

if __name__ == '__main__':
    main()