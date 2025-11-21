from apscheduler.schedulers.blocking import BlockingScheduler
from scraper import NewsScraper
import logging
import os

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scheduler.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

def scheduled_scraping():
    """定时抓取任务"""
    logging.info("开始执行定时新闻抓取任务")
    try:
        scraper = NewsScraper()
        articles = scraper.scrape_all()
        # 确保保存到正确的路径
        data_dir = os.path.join(os.path.dirname(__file__), 'data')
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
        file_path = os.path.join(data_dir, 'news_data.json')
        scraper.save_to_file(articles, file_path)
        logging.info(f"新闻抓取任务完成，共抓取 {len(articles)} 条新闻")
    except Exception as e:
        logging.error(f"新闻抓取任务失败: {e}")

def main():
    """主函数"""
    scheduler = BlockingScheduler()
    
    # 添加定时任务，每天上午9点执行
    scheduler.add_job(
        scheduled_scraping,
        'cron',
        hour=9,
        minute=0,
        id='daily_news_scraping'
    )
    
    # 添加定时任务，每小时执行一次
    scheduler.add_job(
        scheduled_scraping,
        'interval',
        hours=1,
        id='hourly_news_scraping'
    )
    
    logging.info("定时任务调度器已启动")
    logging.info("按 Ctrl+C 停止调度器")
    
    try:
        scheduler.start()
    except KeyboardInterrupt:
        logging.info("调度器已停止")
        scheduler.shutdown()

if __name__ == '__main__':
    main()