#!/usr/bin/env python3
import sys
import os

# 添加项目目录到Python路径
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, render_template, jsonify
import os
import json

# 创建Flask应用实例
app = Flask(__name__, 
            template_folder='templates',
            static_folder='static')

# 配置
app.config['SECRET_KEY'] = 'your-secret-key-here'

# 导入文本清洗工具
try:
    from text_cleaner import clean_text, generate_summary_from_text
    TEXT_CLEANER_AVAILABLE = True
except ImportError:
    TEXT_CLEANER_AVAILABLE = False
    print("警告：无法导入文本清洗工具，将使用基础清洗功能")

def generate_ai_summary(content):
    """生成AI摘要"""
    if not content:
        return "暂无详细内容摘要"
    
    try:
        # 使用统一的文本清洗工具
        if TEXT_CLEANER_AVAILABLE:
            return generate_summary_from_text(content)
            
        # 如果工具不可用，使用简单的回退逻辑
        return content[:300] + "..."
    except Exception as e:
        print(f"AI摘要处理出错: {e}")
        return content[:300] + "..."

# 模拟新闻数据
SAMPLE_NEWS = [
    {
        'id': 1,
        'title': 'AI在医疗领域的突破性进展',
        'summary': '最新研究表明，人工智能在疾病诊断方面取得了重大进展，准确率超过95%。这项技术有望在未来几年内广泛应用于临床诊断，大大提高医疗效率和准确性。通过深度学习算法，AI系统能够识别医学影像中的细微病变，甚至在某些领域超越了人类专家的水平。',
        'source': 'AI科技前沿',
        'publish_time': '2025-11-18 10:30',
        'url': '#'
    },
    {
        'id': 2,
        'title': '大语言模型推理速度提升300%',
        'summary': '新型优化算法使得大语言模型在保持准确性的同时，推理速度大幅提升。研究人员通过模型压缩、量化和并行计算等技术手段，成功将大型语言模型的响应时间从几秒缩短到毫秒级别，为实时应用提供了可能。这一突破将极大推动AI在客服、翻译、内容创作等领域的应用。',
        'source': '深度学习周刊',
        'publish_time': '2025-11-18 09:15',
        'url': '#'
    },
    {
        'id': 3,
        'title': 'AI芯片能效比创新高',
        'summary': '新一代AI专用芯片在性能和能耗方面达到新的平衡点。采用先进的3nm工艺和创新的架构设计，这些芯片在执行AI计算任务时比传统CPU效率高出数十倍，同时功耗降低了一半。这对于数据中心、自动驾驶汽车和移动设备等对能效要求极高的应用场景具有重要意义。',
        'source': '硬件观察',
        'publish_time': '2025-11-18 08:45',
        'url': '#'
    }
]

def load_news_data():
    """从文件加载新闻数据"""
    try:
        # 检查data目录下的文件
        data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
        file_path = os.path.join(data_dir, 'news_data.json')
        
        print(f'尝试加载文件: {file_path}')
        print(f'文件是否存在: {os.path.exists(file_path)}')
        
        # 如果data目录下没有文件，检查旧位置
        if not os.path.exists(file_path):
            file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'news_data.json')
            print(f'使用旧路径: {file_path}')
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            articles = data['articles'] if 'articles' in data else SAMPLE_NEWS
            # 尝试加载InfoQ详情数据
            infoq_details_path = os.path.join(data_dir, 'infoq_details.json')
            infoq_map = {}
            if os.path.exists(infoq_details_path):
                try:
                    with open(infoq_details_path, 'r', encoding='utf-8') as f:
                        infoq_data = json.load(f)
                        if 'articles' in infoq_data:
                            for item in infoq_data['articles']:
                                if 'url' in item:
                                    infoq_map[item['url']] = item
                    print(f"已加载 {len(infoq_map)} 条InfoQ详情数据")
                except Exception as e:
                    print(f"加载InfoQ详情数据失败: {e}")

            # 尝试加载Leiphone详情数据
            leiphone_details_path = os.path.join(data_dir, 'leiphone_details.json')
            leiphone_map = {}
            if os.path.exists(leiphone_details_path):
                try:
                    with open(leiphone_details_path, 'r', encoding='utf-8') as f:
                        leiphone_data = json.load(f)
                        if 'articles' in leiphone_data:
                            for item in leiphone_data['articles']:
                                if 'url' in item:
                                    leiphone_map[item['url']] = item
                    print(f"已加载 {len(leiphone_map)} 条雷锋网详情数据")
                except Exception as e:
                    print(f"加载雷锋网详情数据失败: {e}")

            # 为每篇文章添加ID并合并详情
            for i, article in enumerate(articles):
                article['id'] = i
                
                # 如果是InfoQ文章且有详情数据，进行合并
                if article.get('url') in infoq_map:
                    detail = infoq_map[article['url']]
                    if detail.get('content'):
                        article['content'] = detail['content']
                    if detail.get('ai_summary'):
                        article['ai_summary'] = detail['ai_summary']
                
                # 如果是雷锋网文章且有详情数据，进行合并
                if article.get('url') in leiphone_map:
                    detail = leiphone_map[article['url']]
                    if detail.get('content'):
                        article['content'] = detail['content']
                    if detail.get('ai_summary'):
                        article['ai_summary'] = detail['ai_summary']
                
                # 如果文章有content字段，生成AI摘要
                if 'content' in article and article['content'] and len(article['content']) > 50:
                    try:
                        # 如果content是JSON字符串，先解析它
                        if isinstance(article['content'], str) and article['content'].startswith('{'):
                            content_data = json.loads(article['content'])
                            if 'content' in content_data:
                                article['content'] = content_data['content']
                            else:
                                article['content'] = str(content_data)
                    except Exception as e:
                        print(f'解析content失败: {e}')
                        pass  # 如果解析失败，使用原始内容
                    
                    # 如果还没有AI摘要（即不是来自InfoQ详情），则生成
                    if 'ai_summary' not in article:
                        article['ai_summary'] = generate_ai_summary(article['content'])
                elif 'summary' in article:
                    if 'ai_summary' not in article:
                        article['ai_summary'] = article['summary']
                else:
                    if 'ai_summary' not in article:
                        article['ai_summary'] = "暂无摘要"
            return articles
    except FileNotFoundError:
        return SAMPLE_NEWS
    except Exception as e:
        print(f"加载新闻数据时出错: {e}")
        return SAMPLE_NEWS

@app.route('/')
def index():
    """主页路由，返回H5页面"""
    return render_template('index.html')

@app.route('/news/<int:news_id>')
def news_detail(news_id):
    """新闻详情页路由"""
    news_data = load_news_data()
    if 0 <= news_id < len(news_data):
        news = news_data[news_id]
        # 如果新闻没有详情内容，尝试获取
        if 'content' not in news or not news['content']:
            # 这里可以添加获取详情内容的逻辑
            pass
    return render_template('index.html')

@app.route('/api/news')
def get_news():
    """API路由，返回JSON格式的新闻数据"""
    response = jsonify(load_news_data())
    response.headers['Content-Type'] = 'application/json; charset=utf-8'
    return response

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5006)