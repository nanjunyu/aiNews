import asyncio
import json
import os
from datetime import datetime
from playwright.async_api import async_playwright
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
try:
    from text_cleaner import clean_text, generate_summary_from_text
except ImportError:
    def clean_text(content): return content
    def generate_summary_from_text(content, max_length=300): return content[:max_length]

def generate_summary(content, max_length=300):
    """生成摘要 - 从文章内容中提取关键信息"""
    return generate_summary_from_text(content, max_length)

# 确保news_data.json文件存在
def ensure_data_directory():
    """确保数据目录存在"""
    data_dir = os.path.join(os.path.dirname(__file__), 'data')
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
    return data_dir

def load_existing_data():
    """加载已有的数据"""
    data_dir = ensure_data_directory()
    file_path = os.path.join(data_dir, 'news_data.json')
    
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('articles', [])
        except Exception as e:
            print(f"加载已有数据时出错: {e}")
            return []
    return []

async def scrape_infoq_hotlist():
    """抓取InfoQ热榜数据 - 基于原始scan.py逻辑"""
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        # 添加一些额外的配置来确保在headless模式下也能正常工作
        await page.set_viewport_size({"width": 1920, "height": 1080})
        
        # 设置用户代理
        await page.set_extra_http_headers({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        })

        # 用字典来存储抓到的数据
        hotlist_container = {"data": None}

        async def capture_response(response):
            if "getHotList" in response.url:
                try:
                    json_data = await response.json()
                    hotlist_container["data"] = json_data
                except:
                    pass

        page.on("response", capture_response)

        await page.goto("https://www.infoq.cn/hotlist?tag=day", wait_until="networkidle")
        await asyncio.sleep(5)  # 等待请求发出

        if hotlist_container["data"] is None:
            print("未捕获到InfoQ热榜数据")
            await browser.close()
            return []

        raw_data = hotlist_container["data"]
        news_list = []

        # 解析成目标 JSON 格式，取前30条
        for idx, item in enumerate(raw_data.get("data", [])[:30]):
            article_url = f"https://www.infoq.cn/article/{item.get('uuid', '')}"  
            
            # 从API返回的article_summary中提取文本内容（已经不包含JSON代码）
            article_summary = item.get("article_summary", "")
            
            # 如果 article_summary 是 JSON格式，解析提取文本
            summary_text = ""
            if article_summary and article_summary.startswith('{'):
                try:
                    summary_data = json.loads(article_summary)
                    if 'content' in summary_data and isinstance(summary_data['content'], list):
                        texts = []
                        for block in summary_data['content']:
                            if isinstance(block, dict) and 'content' in block:
                                for content_item in block['content']:
                                    if isinstance(content_item, dict) and 'text' in content_item:
                                        texts.append(content_item['text'])
                        summary_text = ' '.join(texts)
                except:
                    pass
            else:
                summary_text = article_summary
            
            # 使用summary_text作为正文和摘要
            article_content = summary_text
            summary = summary_text[:300] if len(summary_text) > 300 else summary_text
            
            # 清洗正文内容
            cleaned_article_content = clean_text(article_content) if article_content else ""
            
            news_item = {
                "title": item.get("article_title", ""),
                "summary": summary,  # 使用生成的摘要
                "source": "InfoQ",
                "publish_time": datetime.fromtimestamp(item.get("publish_time", 0)/1000).strftime('%Y-%m-%d %H:%M') if item.get("publish_time") else "",
                "url": article_url,
                "content": cleaned_article_content[:5000] if cleaned_article_content else item.get("article_summary", "")  # 保存清洗后的正文，限制5000字
            }
            # 只添加有标题的文章
            if news_item["title"]:
                news_list.append(news_item)

        await browser.close()
        print(f"从InfoQ获取了 {len(news_list)} 条新闻")
        return news_list

def scrape_leiphone_news():
    """抓取雷锋网新闻数据"""
    try:
        url = "https://www.leiphone.com/"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        response.encoding = 'utf-8'
        
        soup = BeautifulSoup(response.text, 'html.parser')
        # 选择新闻项 - 使用多种选择器确保获取足够数据
        news_items = soup.select('div.word')
        
        articles = []
        # 取前50条（确保获取足够的数据）
        for item in news_items[:50]:
            try:
                # 提取标题
                title_elem = item.select_one('h3 a.headTit')
                title = title_elem.get_text(strip=True) if title_elem else ''
                
                # 提取摘要
                summary_elem = item.select_one('.des')
                summary = summary_elem.get_text(strip=True) if summary_elem else ''
                
                # 提取发布时间
                time_elem = item.select_one('.time')
                publish_time = time_elem.get_text(strip=True) if time_elem else datetime.now().strftime('%Y-%m-%d %H:%M')
                
                # 提取链接
                news_url = url
                if title_elem and title_elem.get('href'):
                    href = title_elem.get('href')
                    news_url = urljoin(url, href)
                
                # 只有标题不为空且有一定长度才添加
                if title and len(title) > 5:
                    article = {
                        'title': title,
                        'summary': summary[:200] + '...' if len(summary) > 200 else summary,
                        'source': '雷锋网',
                        'publish_time': publish_time,
                        'url': news_url
                    }
                    
                    # 尝试获取新闻详情内容
                    if news_url != url:
                        try:
                            detail_content = scrape_leiphone_detail(news_url)
                            if detail_content:
                                # 清洗内容
                                article['content'] = clean_text(detail_content)
                        except Exception as e:
                            print(f"获取雷锋网新闻详情时出错: {e}")
                    
                    articles.append(article)
            except Exception as e:
                print(f"解析雷锋网单条新闻时出错: {e}")
                continue
                
        print(f"从雷锋网获取了 {len(articles)} 条新闻")
        return articles
    except Exception as e:
        print(f"抓取雷锋网时出错: {e}")
        return []

def scrape_leiphone_detail(news_url):
    """抓取雷锋网新闻详情内容"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(news_url, headers=headers, timeout=10)
        response.raise_for_status()
        response.encoding = 'utf-8'
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 尝试多种可能的内容选择器
        content_selectors = [
            '.content',
            '.article-content',
            '.article-body',
            '.post-content',
            '.news-content',
            '.article-txt',
            '.content-main'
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
        
        return content[:3000] if content else ""  # 限制内容长度
    except Exception as e:
        print(f"抓取雷锋网详情内容时出错: {e}")
        return ""

def save_news_data(infoq_articles, leiphone_articles, append_mode=False):
    """保存新闻数据到JSON文件"""
    # 确保每个源都有足够的数据
    if len(infoq_articles) < 50:
        print(f"InfoQ数据不足50条，当前有 {len(infoq_articles)} 条")
    if len(leiphone_articles) < 50:
        print(f"雷锋网数据不足50条，当前有 {len(leiphone_articles)} 条")
    
    # 合并新数据
    new_articles = infoq_articles + leiphone_articles
    
    # 如果是追加模式，加载已有数据
    if append_mode:
        existing_articles = load_existing_data()
        print(f"已存在 {len(existing_articles)} 条数据")
        # 合并新旧数据，去重
        all_articles = merge_and_deduplicate(existing_articles, new_articles)
    else:
        all_articles = new_articles
    
    # 如果总数据超过100条，截取前100条
    if len(all_articles) > 100:
        all_articles = all_articles[:100]
    
    # 创建数据目录
    data_dir = ensure_data_directory()
    
    # 准备保存的数据
    data = {
        'updated_at': datetime.now().isoformat(),
        'total_count': len(all_articles),
        'infoq_count': len([a for a in all_articles if a['source'] == 'InfoQ']),
        'leiphone_count': len([a for a in all_articles if a['source'] == '雷锋网']),
        'articles': all_articles
    }
    
    # 保存到文件
    file_path = os.path.join(data_dir, 'news_data.json')
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"已保存 {len(all_articles)} 条新闻到 {file_path}")
    return file_path

def merge_and_deduplicate(existing_articles, new_articles):
    """合并并去重文章"""
    # 创建一个集合来存储已存在的文章标题
    existing_titles = set()
    for article in existing_articles:
        if 'title' in article:
            existing_titles.add(article['title'])
    
    # 合并数据
    merged_articles = existing_articles[:]
    
    # 添加新文章，但要避免重复
    for article in new_articles:
        if 'title' in article and article['title'] not in existing_titles:
            merged_articles.append(article)
            existing_titles.add(article['title'])
    
    return merged_articles

async def main(append_mode=False):
    """主函数"""
    print("开始抓取新闻数据...")
    
    # 抓取InfoQ数据
    print("正在抓取InfoQ数据...")
    infoq_articles = await scrape_infoq_hotlist()
    
    # 抓取雷锋网数据
    print("正在抓取雷锋网数据...")
    leiphone_articles = scrape_leiphone_news()
    
    # 保存数据
    file_path = save_news_data(infoq_articles, leiphone_articles, append_mode)
    
    print(f"新闻数据抓取完成!")
    print(f"- InfoQ: {len(infoq_articles)} 条")
    print(f"- 雷锋网: {len(leiphone_articles)} 条")
    print(f"- 总计: {len(infoq_articles) + len(leiphone_articles)} 条")
    print(f"数据已保存到: {file_path}")

if __name__ == "__main__":
    import sys
    # 检查是否需要追加模式
    append_mode = "--append" in sys.argv
    asyncio.run(main(append_mode))