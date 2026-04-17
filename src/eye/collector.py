# src/eye/collector.py
import feedparser
import requests
from typing import List, Dict

class TechEye:
    def __init__(self):
        self.rss_feeds = {
            "techcrunch": "https://techcrunch.com/feed/",
            "theverge": "https://www.theverge.com/rss/index.xml"
        }

    def fetch_rss_news(self) -> List[Dict]:
        """RSS 피드에서 최신 뉴스 헤드라인과 링크를 가져옵니다."""
        all_news = []
        for source, url in self.rss_feeds.items():
            feed = feedparser.parse(url)
            for entry in feed.entries[:5]: # 소스당 최신 5개만
                all_news.append({
                    "source": source,
                    "title": entry.title,
                    "link": entry.link,
                    "summary": entry.summary if 'summary' in entry else ""
                })
        return all_news

    def search_trending_tech(self, query: str, api_key: str) -> List[Dict]:
        """NewsAPI를 사용하여 특정 키워드의 최신 뉴스를 검색합니다."""
        url = f"https://newsapi.org/v2/everything?q={query}&sortBy=publishedAt&apiKey={api_key}"
        response = requests.get(url)
        if response.status_code == 200:
            articles = response.json().get('articles', [])
            return [{"title": a['title'], "url": a['url'], "desc": a['description']} for a in articles[:5]]
        return []

# 실행 예시
if __name__ == "__main__":
    eye = TechEye()
    news = eye.fetch_rss_news()
    for item in news:
        print(f"[{item['source'].upper()}] {item['title']}")