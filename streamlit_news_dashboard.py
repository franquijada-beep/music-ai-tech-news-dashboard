
import streamlit as st
import feedparser
from datetime import datetime, timedelta
import pandas as pd
from collections import defaultdict
import time

# Page configuration
st.set_page_config(
    page_title="Music, AI & Tech News Dashboard",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .article-card {
        background-color: white;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 4px solid #667eea;
        margin: 1rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .source-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 1rem;
        background-color: #667eea;
        color: white;
        font-size: 0.8rem;
        margin-right: 0.5rem;
    }
    .category-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 1rem;
        background-color: #48bb78;
        color: white;
        font-size: 0.8rem;
    }
    .time-badge {
        color: #718096;
        font-size: 0.85rem;
    }
</style>
""", unsafe_allow_html=True)

# RSS Feed sources (Free tier)
RSS_FEEDS = {
    "Music Industry": [
        ("Billboard", "https://www.billboard.com/feed/"),
        ("Music Business Worldwide", "https://www.musicbusinessworldwide.com/feed/"),
        ("Hypebot", "https://www.hypebot.com/hypebot/rss.xml"),
        ("Rolling Stone Music", "https://www.rollingstone.com/music/feed/"),
        ("Pitchfork", "https://pitchfork.com/rss/news/"),
        ("Digital Music News", "https://www.digitalmusicnews.com/feed/"),
    ],
    "AI News": [
        ("VentureBeat AI", "https://venturebeat.com/category/ai/feed/"),
        ("The Decoder", "https://the-decoder.com/feed/"),
        ("MarkTechPost", "https://www.marktechpost.com/feed/"),
        ("MIT Tech Review AI", "https://www.technologyreview.com/topic/artificial-intelligence/feed/"),
        ("Analytics Insight", "https://www.analyticsinsight.net/feed/"),
    ],
    "Tech Industry": [
        ("TechCrunch", "https://techcrunch.com/feed/"),
        ("The Verge", "https://www.theverge.com/rss/index.xml"),
        ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index"),
        ("Wired", "https://www.wired.com/feed/rss"),
        ("Engadget", "https://www.engadget.com/rss.xml"),
    ],
}

# Cache feed data for 10 minutes
@st.cache_data(ttl=600)
def fetch_rss_feeds(selected_categories, max_articles_per_feed=10):
    """Fetch articles from RSS feeds"""
    all_articles = []

    for category in selected_categories:
        if category in RSS_FEEDS:
            for source_name, feed_url in RSS_FEEDS[category]:
                try:
                    feed = feedparser.parse(feed_url)

                    for entry in feed.entries[:max_articles_per_feed]:
                        # Parse publication date
                        pub_date = None
                        if hasattr(entry, 'published_parsed') and entry.published_parsed:
                            pub_date = datetime(*entry.published_parsed[:6])
                        elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                            pub_date = datetime(*entry.updated_parsed[:6])
                        else:
                            pub_date = datetime.now()

                        article = {
                            'title': entry.get('title', 'No title'),
                            'url': entry.get('link', ''),
                            'published': pub_date,
                            'summary': entry.get('summary', entry.get('description', ''))[:300],
                            'source': source_name,
                            'category': category,
                            'author': entry.get('author', 'Unknown'),
                        }

                        all_articles.append(article)

                except Exception as e:
                    st.warning(f"Could not fetch {source_name}: {str(e)}")
                    continue

    return all_articles

def calculate_simple_score(article, hours_weight=0.5, category_preference=None):
    """Calculate a simple trending score based on recency and category preference"""
    # Time decay (newer = higher score)
    hours_old = (datetime.now() - article['published']).total_seconds() / 3600
    time_score = max(100 - (hours_old * 2), 0)  # Decays over time

    # Category boost
    category_score = 0
    if category_preference and article['category'] in category_preference:
        category_score = 20

    # Source authority (simple version)
    authority_scores = {
        'Billboard': 10, 'Music Business Worldwide': 9, 'TechCrunch': 10,
        'The Verge': 9, 'MIT Tech Review AI': 10, 'VentureBeat AI': 9
    }
    authority_score = authority_scores.get(article['source'], 5)

    total_score = time_score * hours_weight + category_score + authority_score
    return round(total_score, 1)

def time_ago(pub_date):
    """Convert datetime to human-readable 'time ago' format"""
    now = datetime.now()
    diff = now - pub_date

    if diff.days > 0:
        return f"{diff.days} day{'s' if diff.days > 1 else ''} ago"
    elif diff.seconds >= 3600:
        hours = diff.seconds // 3600
        return f"{hours} hour{'s' if hours > 1 else ''} ago"
    elif diff.seconds >= 60:
        minutes = diff.seconds // 60
        return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
    else:
        return "Just now"

# Main app
def main():
    # Header
    st.markdown('<p class="main-header">🎵 Music, AI & Tech News Dashboard</p>', unsafe_allow_html=True)
    st.markdown("**Real-time news aggregation from 17+ industry sources** • Free Tier • Updates every 10 minutes")

    st.markdown("---")

    # Sidebar
    st.sidebar.header("⚙️ Dashboard Settings")

    # Category selection
    st.sidebar.subheader("📂 Select Categories")
    selected_categories = []

    show_music = st.sidebar.checkbox("Music Industry", value=True)
    if show_music:
        selected_categories.append("Music Industry")

    show_ai = st.sidebar.checkbox("AI News", value=True)
    if show_ai:
        selected_categories.append("AI News")

    show_tech = st.sidebar.checkbox("Tech Industry", value=True)
    if show_tech:
        selected_categories.append("Tech Industry")

    # Time filter
    st.sidebar.subheader("⏰ Time Range")
    time_filter = st.sidebar.selectbox(
        "Show articles from:",
        ["Last 24 hours", "Last 3 days", "Last 7 days", "All time"]
    )

    time_filter_hours = {
        "Last 24 hours": 24,
        "Last 3 days": 72,
        "Last 7 days": 168,
        "All time": 999999
    }[time_filter]

    # Max articles per feed
    max_articles = st.sidebar.slider("Articles per source", 5, 20, 10)

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🔄 Data Refresh")
    st.sidebar.info("Data auto-refreshes every 10 minutes. Click below to force refresh.")

    if st.sidebar.button("🔄 Refresh Now", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📊 About")
    st.sidebar.caption("""
    **Free Tier Dashboard**
    - 17 RSS feed sources
    - Updates every 10 minutes
    - No API costs
    - Built with Streamlit
    """)

    # Main content
    if not selected_categories:
        st.warning("⚠️ Please select at least one category from the sidebar.")
        return

    # Fetch articles
    with st.spinner("📡 Fetching latest news..."):
        articles = fetch_rss_feeds(selected_categories, max_articles)

    if not articles:
        st.error("❌ No articles found. Please check your internet connection or try again later.")
        return

    # Filter by time
    cutoff_time = datetime.now() - timedelta(hours=time_filter_hours)
    filtered_articles = [a for a in articles if a['published'] >= cutoff_time]

    # Calculate scores and sort
    for article in filtered_articles:
        article['score'] = calculate_simple_score(article, category_preference=selected_categories)

    filtered_articles.sort(key=lambda x: x['score'], reverse=True)

    # Metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("📰 Total Articles", len(filtered_articles))

    with col2:
        sources_count = len(set(a['source'] for a in filtered_articles))
        st.metric("📌 Active Sources", sources_count)

    with col3:
        recent_count = len([a for a in filtered_articles if (datetime.now() - a['published']).total_seconds() < 86400])
        st.metric("🔥 Last 24 Hours", recent_count)

    with col4:
        categories_count = len(set(a['category'] for a in filtered_articles))
        st.metric("🏷️ Categories", categories_count)

    st.markdown("---")

    # Tabs for different views
    tab1, tab2, tab3 = st.tabs(["🔥 Trending", "📊 By Category", "📅 Latest"])

    with tab1:
        st.subheader("Top Trending Articles")

        if not filtered_articles:
            st.info("No articles found for selected time range.")
        else:
            for idx, article in enumerate(filtered_articles[:20], 1):
                with st.container():
                    col1, col2 = st.columns([0.05, 0.95])

                    with col1:
                        st.markdown(f"**#{idx}**")

                    with col2:
                        st.markdown(f"### [{article['title']}]({article['url']})")

                        # Badges
                        st.markdown(f"""
                        <span class="source-badge">📰 {article['source']}</span>
                        <span class="category-badge">🏷️ {article['category']}</span>
                        <span class="time-badge">🕒 {time_ago(article['published'])}</span>
                        """, unsafe_allow_html=True)

                        # Summary
                        if article['summary']:
                            st.caption(article['summary'])

                        # Score
                        st.progress(min(article['score'] / 100, 1.0))
                        st.caption(f"Trending Score: {article['score']:.1f}/100")

                    st.markdown("---")

    with tab2:
        st.subheader("Articles by Category")

        # Group by category
        by_category = defaultdict(list)
        for article in filtered_articles:
            by_category[article['category']].append(article)

        for category in selected_categories:
            if category in by_category:
                with st.expander(f"📂 {category} ({len(by_category[category])} articles)", expanded=True):
                    for article in by_category[category][:10]:
                        st.markdown(f"**[{article['title']}]({article['url']})**")
                        st.caption(f"📰 {article['source']} • 🕒 {time_ago(article['published'])}")
                        st.markdown("---")

    with tab3:
        st.subheader("Latest Articles (Chronological)")

        sorted_by_time = sorted(filtered_articles, key=lambda x: x['published'], reverse=True)

        for article in sorted_by_time[:30]:
            col1, col2 = st.columns([0.8, 0.2])

            with col1:
                st.markdown(f"**[{article['title']}]({article['url']})**")
                st.caption(f"📰 {article['source']} • 🏷️ {article['category']}")

            with col2:
                st.caption(f"🕒 {time_ago(article['published'])}")

            st.markdown("---")

    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #718096; font-size: 0.9rem;'>
        <p>🎵 Music, AI & Tech News Dashboard • Free Tier • Built with Streamlit</p>
        <p>Data sourced from 17 RSS feeds • Updates every 10 minutes • No cookies, no tracking</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
