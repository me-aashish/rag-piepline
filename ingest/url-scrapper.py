import feedparser
import requests
from bs4 import BeautifulSoup

# List of RSS feeds
rss_feeds = [
    # --- International (existing) ---
    "http://feeds.bbci.co.uk/news/rss.xml",
    "http://rss.cnn.com/rss/cnn_latest.rss",
    "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml",
    "http://feeds.reuters.com/reuters/topNews",
    "https://www.theguardian.com/world/rss",
    "https://www.ft.com/rss",
    "https://techcrunch.com/feed",
    "https://feeds.benzinga.com/benzinga",
    "https://moneymorning.com/feed",
    "https://seekingalpha.com/feed.xml",

    # --- Indian News ---
    "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
    "https://indianexpress.com/feed/",
    "https://www.hindustantimes.com/feeds/rss/india-news/rssfeed.xml",
    "https://www.thehindu.com/news/national/feeder/default.rss",
    "https://www.livemint.com/rss/news",
    "https://www.business-standard.com/rss/latest.rss",
    "https://www.firstpost.com/feed",
    "https://www.deccanherald.com/rss-feed",  
    "https://www.ndtv.com/rss",

    # --- Other Global Sources ---
    "https://www.aljazeera.com/xml/rss/all.xml",
    "https://feeds.nbcnews.com/nbcnews/public/news",
    "https://www.washingtontimes.com/rss/headlines/news/national/",
    "https://www.washingtonpost.com/rss/world",
    "https://feeds.a.dj.com/rss/RSSWorldNews.xml",  # WSJ World News
    "https://www.scmp.com/rss/91/feed",  # South China Morning Post
    "https://www.france24.com/en/rss",
    "https://english.kyodonews.net/rss/news",  # Japan
    "https://www.smh.com.au/rss/feed.xml",  # Sydney Morning Herald (Australia)

    # --- Tech & Finance (extra) ---
    "https://www.engadget.com/rss.xml",
    "https://www.wired.com/feed/rss",
    "https://www.cnbc.com/id/100003114/device/rss/rss.html",  # CNBC Top News
    "https://www.forbes.com/most-popular/feed/",
    "https://feeds.arstechnica.com/arstechnica/index"
]

def get_rss_articles(feeds, max_articles=500):
    articles = []
    for feed_url in feeds:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries:
                url = entry.get("link", "")
                if url:
                    articles.append(url)
                if len(articles) >= max_articles:
                    break
            if len(articles) >= max_articles:
                break
        except Exception as e:
            print(f"Error parsing {feed_url}: {e}")
    return articles[:max_articles]


def scrape_articles(url, max_articles=500):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        
        articles = []
        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            if "/article/" in href or "/news/" in href or "/story/" in href:
                if href.startswith("/"):
                    href = url.rstrip("/") + href
                articles.append(href)
            if len(articles) >= max_articles:
                break
        return articles[:max_articles]
    except Exception as e:
        print(f"Error scraping {url}: {e}")
        return []

if __name__ == "__main__":
    
    article_urls = get_rss_articles(rss_feeds, max_articles=500)
    
    if len(article_urls) < 500:
        additional_urls = scrape_articles("https://www.bbc.com/news", max_articles=500 - len(article_urls))
        article_urls.extend(additional_urls)
    
    
    with open("url.txt", "w", encoding="utf-8") as f:
        for url in article_urls[:500]:
            f.write(url + "\n")
    
    print(f"Saved {len(article_urls[:500])} URLs to url.txt")