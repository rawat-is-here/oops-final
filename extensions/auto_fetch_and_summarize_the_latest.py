import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import json
import re
from datetime import datetime, timedelta

def fetch_rss(url):
    """Fetch and parse an RSS feed."""
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = response.read()
        root = ET.fromstring(data)
        items = []
        # Handle RSS 2.0
        for item in root.iter('item'):
            title = item.find('title')
            link = item.find('link')
            description = item.find('description')
            pub_date = item.find('pubDate')
            
            title_text = title.text if title is not None and title.text else "No Title"
            link_text = link.text if link is not None and link.text else ""
            desc_text = description.text if description is not None and description.text else ""
            date_text = pub_date.text if pub_date is not None and pub_date.text else ""
            
            # Clean HTML tags from description
            desc_text = re.sub('<[^<]+?>', '', desc_text).strip()
            
            items.append({
                'title': title_text,
                'link': link_text,
                'description': desc_text[:200], # Truncate for summary
                'date': date_text
            })
        return items
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return []

def get_world_news():
    """Fetch news from multiple global sources."""
    feeds = {
        "BBC World": "http://feeds.bbci.co.uk/news/world/rss.xml",
        "Reuters World": "https://www.reutersagency.com/feed/?best-topics=world", # Note: Reuters RSS might be restricted, using a reliable alternative if needed
        "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
        "NPR World": "https://feeds.npr.org/1004/rss.xml"
    }
    
    all_news = []
    for source, url in feeds.items():
        print(f"Fetching news from {source}...")
        items = fetch_rss(url)
        for item in items:
            item['source'] = source
            all_news.append(item)
            
    return all_news

def summarize_news(news_items, max_items=10):
    """Generate a simple summary of the top news items."""
    if not news_items:
        return "No news items found."
    
    # Sort by date if possible, otherwise just take the first few
    # For simplicity, we'll just take the first N items from the combined list
    # A more robust implementation would parse dates and sort
    
    summary_lines = []
    for i, item in enumerate(news_items[:max_items]):
        summary_lines.append(f"{i+1}. [{item['source']}] {item['title']}")
        if item['description']:
            summary_lines.append(f"   {item['description']}")
        summary_lines.append("")
        
    return "\n".join(summary_lines)

def main():
    print("Fetching latest world news...")
    news_items = get_world_news()
    
    if news_items:
        summary = summarize_news(news_items)
        print("\n--- LATEST WORLD NEWS SUMMARY ---")
        print(summary)
        print(f"Total items fetched: {len(news_items)}")
    else:
        print("Failed to fetch any news. Please check your internet connection.")

if __name__ == "__main__":
    main()