import re

def clean_text(content):
    """
    Clean the text content by removing irrelevant patterns and junk text.
    """
    if not content:
        return ""

    cleaned_content = content

    # List of irrelevant patterns to remove
    irrelevant_patterns = [
        '您正在使用IE低版浏览器，为了您的雷峰网账号安全和更好的产品体验，强烈建议使用更快更安全的浏览器',
        '此为临时链接，仅用于文章预览，将在时失效',
        '发私信',
        '发送0',
        '本文作者：',
        '编辑：',
        '导语：',
        '雷峰网(公众号：雷峰网)',
        '雷峰网原创文章，未经授权禁止转载。详情见转载须知。',
        '0人收藏分享：',
        '相关文章',
        '热门搜索',
        '请填写申请人资料',
        '为了您的账户安全，请验证邮箱',
        '完善账号信息',
        '关注公众号',
        '扫码关注',
        '微信公众号',
        '未经授权禁止转载',
        '扫描关注作者微信',
        '当月热门文章',
        '最新文章',
        '热门搜索',
        '发私信给',
        '正文',
        '雷峰网版权文章，未经授权禁止转载。详情见转载须知。',
        '请验证您的邮箱立即验证',
        '完善账号信息您的账号已经绑定',
        '智能硬件',
        '人工智能',
        '业界',
        '芯片',
        ' transport',
        'AI科技评论',
        '雷峰早报',
        'AI+消费机器人',
        'AI+汽车',
        'AI+金融',
        'AI+医疗',
        'AI+教育',
        'AI+制造',
        'AI+零售',
        'AI+政务',
        'AI+娱乐',
        'AI+游戏',
        'AI+电商',
        'AI+物流',
        'AI+旅游',
        'AI+房产',
        'AI+招聘',
        'AI+法律',
        'AI+农业',
        'AI+能源',
        'AI+环保',
        'AI+体育',
        'AI+文化',
        'AI+军事',
        'AI+政务',
        'AI+科研',
        '作者：',
        '作者丨',
        '编辑丨',
        '微信号：',
        '个人简介',
        '作品链接',
        '邮箱',
        '电话',
        '姓名',
        '关注作者微信',
        '扫描关注',
        '分享：',
        '收藏',
        '转载须知',
        '详情见转载须知',
        '未经授权禁止转载',
        '欢迎添加微信',
        '欢迎添加作者微信',
        '添加微信',
        '微信：',
        'YONGGANLL6662',
        'xl120429',
        'ydinitialheart',
        'Yolanda_Zuu',
        'xl120429',
        'Congc_a',
        'Yukuaikuaier',
        'zhaozhiqi0108',
        'maxuyang0308',
        'wuyouqingqing',
        'xuyiting0308',
        'machangyu0308',
        'xuzhi0308',
        'wushengjie0308',
        'liuxin0308',
        'weiyanjiao0308',
        'yuetingting0308',
        'wuxiaqing0308',
        'zhengjiamei0308',
        'qichengyong0308',
        'yiyiting0308',
        'xuzhi0308',
        'wushengjie0308',
        'liuxin0308',
        'weiyanjiao0308',
        'yuetingting0308',
        'wuxiaqing0308',
        'zhengjiamei0308',
        'qichengyong0308',
        'yiyiting0308',
        '版权声明', 
        '转载请注明', 
        '编辑推荐', 
        '相关阅读',
        '浏览器', 
        '临时链接', 
        '文章预览', 
        'AI智能摘要'
    ]

    for pattern in irrelevant_patterns:
        cleaned_content = cleaned_content.replace(pattern, '')

    # Remove lines that are likely navigation or footer junk
    lines = cleaned_content.split('\n')
    filtered_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Skip lines with specific keywords indicating junk
        if any(keyword in line for keyword in ['发私信给', '发送0', '本文作者', '编辑', '导语', '雷峰网', '转载须知', '验证邮箱', '公众号', '扫码', '作者微信', '热门文章', '最新文章', '发私信给', '正文', '智能硬件', '人工智能', '业界', '芯片', 'AI科技评论', '雷峰早报']):
            continue
        
        # Skip lines with contact info
        if any(keyword in line for keyword in ['微信', '邮箱', '电话', '联系', '添加', '关注']):
            continue
            
        # Skip lines with URLs
        if 'http' in line or 'www' in line:
            continue
            
        # Skip very short lines
        if len(line) < 5:
            continue
            
        # Skip lines that look like titles or navigation
        if line.count('|') > 2 or line.count('>') > 2:
            continue
            
        # Remove timestamp-like strings at start of line
        line = re.sub(r'^[^\u4e00-\u9fa5]{0,10}[\u4e00-\u9fa5]{2,4}[0-9]{4}-[0-9]{2}-[0-9]{2}', '', line)
        
        filtered_lines.append(line)

    cleaned_content = ' '.join(filtered_lines)
    return cleaned_content

def generate_summary_from_text(content, max_length=300):
    """
    Generate a summary from the content.
    """
    if not content:
        return "暂无摘要"
        
    cleaned_content = clean_text(content)
    
    # Split into sentences
    sentences = [s.strip() for s in cleaned_content.split('。') if len(s.strip()) > 15]
    
    if not sentences:
        # Fallback if no good sentences found
        return cleaned_content[:max_length] + "..." if len(cleaned_content) > max_length else cleaned_content

    # Filter sentences further
    filtered_sentences = []
    for sentence in sentences:
        if any(keyword in sentence for keyword in ['临时链接', '发私信', '发送0', '本文作者', '编辑', '导语', '雷峰网', '转载须知', '验证邮箱', '公众号', '扫码', '作者微信', '热门文章', '最新文章', '发私信给', '正文', '智能硬件', '人工智能', '业界', '芯片', ' transport', 'AI科技评论', '雷峰早报']):
            continue
        if any(keyword in sentence for keyword in ['微信', '邮箱', '电话', '联系', '添加', '关注']):
            continue
        if 'http' in sentence or 'www' in sentence:
            continue
        if any(keyword in sentence for keyword in ['作者', '编辑', '本文']):
            continue
        if any(keyword in sentence for keyword in ['上一篇', '下一篇', '相关推荐', '热门推荐']):
            continue
            
        filtered_sentences.append(sentence)
        
    if not filtered_sentences:
        filtered_sentences = sentences[:5]
        
    # Construct summary
    summary = ""
    for sentence in filtered_sentences:
        if len(summary) + len(sentence) + 1 <= max_length:
            summary += sentence + "。"
        else:
            break
            
    if not summary:
        # Fallback to first max_length chars
        return cleaned_content[:max_length] + "..." if len(cleaned_content) > max_length else cleaned_content
        
    # Final check to ensure length limit
    if len(summary) > max_length:
        summary = summary[:max_length] + "..."
        
    return summary
