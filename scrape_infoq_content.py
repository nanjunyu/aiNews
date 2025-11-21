import asyncio
import json
import os
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
from text_cleaner import clean_text, generate_summary_from_text

async def scrape_infoq_content():
    # Load existing data
    data_dir = os.path.join(os.path.dirname(__file__), 'data')
    news_data_path = os.path.join(data_dir, 'news_data.json')
    
    if not os.path.exists(news_data_path):
        print(f"Error: {news_data_path} not found.")
        return

    with open(news_data_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        articles = data.get('articles', [])

    infoq_articles = [a for a in articles if a['source'] == 'InfoQ']
    print(f"Found {len(infoq_articles)} InfoQ articles to scrape.")

    results = []
    
    async with async_playwright() as p:
        # Launch browser with stealth arguments
        browser = await p.chromium.launch(
            headless=True,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
                '--disable-setuid-sandbox'
            ]
        )
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080}
        )
        
        # Add init script to hide webdriver property
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        page = await context.new_page()

        for i, article in enumerate(infoq_articles):
            url = article['url']
            print(f"[{i+1}/{len(infoq_articles)}] Scraping: {url}")
            
            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=60000)
                await page.wait_for_timeout(5000) # Wait for JS to render
                
                html = await page.content()
                soup = BeautifulSoup(html, 'html.parser')
                
                content = ""
                
                # Strategy 1: Target ProseMirror (based on user provided HTML)
                prose_mirror = soup.find('div', class_='ProseMirror')
                if prose_mirror:
                    # Extract text from paragraphs to avoid getting junk from other elements
                    paragraphs = prose_mirror.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
                    content = "\n".join([p.get_text().strip() for p in paragraphs if p.get_text().strip()])
                
                # Strategy 2: Fallback to article-preview if ProseMirror not found
                if not content:
                    preview = soup.find('div', class_='article-preview')
                    if preview:
                        content = preview.get_text()

                # Strategy 3: Fallback to general content containers
                if not content:
                    possible_containers = soup.find_all('div', class_=['article-content', 'article-main'])
                    for container in possible_containers:
                        if container and len(container.get_text()) > 200:
                            content = container.get_text()
                            break
                
                if content:
                    # Clean and summarize
                    cleaned_content = clean_text(content)
                    summary = generate_summary_from_text(cleaned_content)
                    
                    # Update article object
                    article_copy = article.copy()
                    article_copy['content'] = cleaned_content
                    article_copy['ai_summary'] = summary
                    
                    results.append(article_copy)
                    print(f"  -> Success. Content length: {len(cleaned_content)}")
                else:
                    print("  -> Failed to extract content.")
                    results.append(article) # Keep original if failed

            except Exception as e:
                print(f"  -> Error: {e}")
                results.append(article)

            # Random delay to be polite
            await asyncio.sleep(2)

        await browser.close()

    # Save to new file
    output_path = os.path.join(data_dir, 'infoq_details.json')
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump({'articles': results}, f, ensure_ascii=False, indent=2)
    
    print(f"Saved {len(results)} articles to {output_path}")

if __name__ == '__main__':
    asyncio.run(scrape_infoq_content())
