"""Streamlit dashboard for Vietnamese sentiment analysis"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import requests
from datetime import datetime, timedelta
import time

# Page config
st.set_page_config(
    page_title="Vietnamese Sentiment Analysis Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API endpoint (update if running separately)
API_URL = "http://localhost:8000"


# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    </style>
""", unsafe_allow_html=True)


def check_api_health():
    """Check if API is running"""
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        return response.status_code == 200
    except Exception:
        return False


def analyze_text(text):
    """Analyze sentiment for text"""
    try:
        response = requests.post(
            f"{API_URL}/analyze",
            json={"text": text},
            timeout=30
        )
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"API Error: {response.status_code}")
            return None
    except Exception as e:
        st.error(f"Error: {str(e)}")
        return None


def get_statistics(keyword=None):
    """Get sentiment statistics"""
    try:
        params = {}
        if keyword:
            params['keyword'] = keyword

        response = requests.get(
            f"{API_URL}/stats",
            params=params,
            timeout=10
        )
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        st.error(f"Error fetching stats: {str(e)}")
        return None


def get_recent_posts(limit=50, source=None):
    """Get recent posts"""
    try:
        params = {'limit': limit}
        if source:
            params['source'] = source

        response = requests.get(
            f"{API_URL}/posts",
            params=params,
            timeout=10
        )
        if response.status_code == 200:
            return response.json()['posts']
        return []
    except Exception as e:
        st.error(f"Error fetching posts: {str(e)}")
        return []


def crawl_keyword(keyword, sources, max_results):
    """Start crawling for keyword"""
    try:
        response = requests.post(
            f"{API_URL}/crawl",
            json={
                "keyword": keyword,
                "sources": sources,
                "max_results": max_results
            },
            timeout=10
        )
        return response.status_code == 200
    except Exception as e:
        st.error(f"Error starting crawl: {str(e)}")
        return False


def get_sentiment_color(sentiment):
    """Get color for sentiment"""
    colors = {
        'positive': '#28a745',
        'neutral': '#ffc107',
        'negative': '#dc3545'
    }
    return colors.get(sentiment, '#6c757d')


def main():
    """Main dashboard"""

    # Header
    st.markdown('<p class="main-header">📊 Vietnamese Sentiment Analysis Dashboard</p>',
                unsafe_allow_html=True)

    # Check API health
    api_healthy = check_api_health()

    if not api_healthy:
        st.error("⚠️ API is not running. Please start the API server first.")
        st.code("python -m src.api.main", language="bash")
        st.stop()

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")

        page = st.radio(
            "Navigation",
            ["🏠 Home", "🔍 Analyze Text", "📈 Statistics", "🗂️ Data Explorer", "🌐 Crawl Data"]
        )

        st.divider()

        # Auto-refresh toggle
        auto_refresh = st.checkbox("Auto-refresh", value=False)
        if auto_refresh:
            refresh_interval = st.slider("Refresh interval (seconds)", 10, 300, 60)

        st.divider()

        # About
        st.markdown("### About")
        st.markdown("""
        This dashboard analyzes sentiment in Vietnamese social media posts.

        **Features:**
        - Real-time sentiment analysis
        - Multi-source data collection
        - Interactive visualizations
        - Keyword trend tracking
        """)

    # Main content
    if page == "🏠 Home":
        show_home_page()
    elif page == "🔍 Analyze Text":
        show_analyze_page()
    elif page == "📈 Statistics":
        show_statistics_page()
    elif page == "🗂️ Data Explorer":
        show_data_explorer_page()
    elif page == "🌐 Crawl Data":
        show_crawl_page()

    # Auto-refresh
    if auto_refresh:
        time.sleep(refresh_interval)
        st.rerun()


def show_home_page():
    """Home page with overview"""
    st.header("📊 Overview")

    # Get overall statistics
    stats = get_statistics()

    if stats:
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Total Posts",
                stats.get('total', 0),
                delta=None
            )

        with col2:
            st.metric(
                "Positive",
                stats.get('positive', 0),
                delta=None,
                delta_color="normal"
            )

        with col3:
            st.metric(
                "Neutral",
                stats.get('neutral', 0),
                delta=None
            )

        with col4:
            st.metric(
                "Negative",
                stats.get('negative', 0),
                delta=None,
                delta_color="inverse"
            )

        # Sentiment distribution pie chart
        st.subheader("Sentiment Distribution")

        fig = go.Figure(data=[go.Pie(
            labels=['Positive', 'Neutral', 'Negative'],
            values=[
                stats.get('positive', 0),
                stats.get('neutral', 0),
                stats.get('negative', 0)
            ],
            marker_colors=['#28a745', '#ffc107', '#dc3545'],
            hole=0.3
        )])

        fig.update_layout(
            height=400,
            showlegend=True
        )

        st.plotly_chart(fig, use_container_width=True)

    # Recent posts
    st.subheader("Recent Posts")
    posts = get_recent_posts(limit=10)

    if posts:
        for post in posts:
            sentiment = post.get('label', 'unknown')
            color = get_sentiment_color(sentiment)

            with st.container():
                col1, col2 = st.columns([4, 1])

                with col1:
                    st.markdown(f"**{post.get('source', 'unknown').upper()}** - {post.get('author', 'Unknown')}")
                    st.text(post.get('content', '')[:200] + "...")

                with col2:
                    st.markdown(f"<p style='color: {color}; font-weight: bold;'>{sentiment.upper()}</p>",
                              unsafe_allow_html=True)
                    st.caption(f"Confidence: {post.get('confidence', 0):.2%}")

                st.divider()


def show_analyze_page():
    """Text analysis page"""
    st.header("🔍 Analyze Text")

    st.markdown("Enter Vietnamese text to analyze sentiment:")

    text_input = st.text_area(
        "Text",
        height=150,
        placeholder="Nhập văn bản tiếng Việt để phân tích cảm xúc..."
    )

    if st.button("Analyze", type="primary"):
        if text_input:
            with st.spinner("Analyzing..."):
                result = analyze_text(text_input)

                if result:
                    sentiment = result['sentiment']
                    confidence = result['confidence']
                    color = get_sentiment_color(sentiment)

                    # Display result
                    st.markdown(f"### Result: <span style='color: {color};'>{sentiment.upper()}</span>",
                              unsafe_allow_html=True)

                    # Confidence meter
                    st.progress(confidence)
                    st.caption(f"Confidence: {confidence:.2%}")

                    # Score breakdown
                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.metric("Positive", f"{result['positive_score']:.2%}")
                    with col2:
                        st.metric("Neutral", f"{result['neutral_score']:.2%}")
                    with col3:
                        st.metric("Negative", f"{result['negative_score']:.2%}")

                    # Score chart
                    fig = go.Figure(data=[
                        go.Bar(
                            x=['Positive', 'Neutral', 'Negative'],
                            y=[
                                result['positive_score'],
                                result['neutral_score'],
                                result['negative_score']
                            ],
                            marker_color=['#28a745', '#ffc107', '#dc3545']
                        )
                    ])

                    fig.update_layout(
                        title="Score Breakdown",
                        yaxis_title="Score",
                        height=300
                    )

                    st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("Please enter some text to analyze")


def show_statistics_page():
    """Statistics page"""
    st.header("📈 Statistics")

    keyword_filter = st.text_input("Filter by keyword (optional)")

    stats = get_statistics(keyword=keyword_filter if keyword_filter else None)

    if stats:
        # Metrics
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Total", stats.get('total', 0))
        with col2:
            st.metric("Positive", stats.get('positive', 0))
        with col3:
            st.metric("Neutral", stats.get('neutral', 0))
        with col4:
            st.metric("Negative", stats.get('negative', 0))

        # Charts
        col1, col2 = st.columns(2)

        with col1:
            # Pie chart
            fig_pie = go.Figure(data=[go.Pie(
                labels=['Positive', 'Neutral', 'Negative'],
                values=[
                    stats.get('positive', 0),
                    stats.get('neutral', 0),
                    stats.get('negative', 0)
                ],
                marker_colors=['#28a745', '#ffc107', '#dc3545']
            )])
            fig_pie.update_layout(title="Sentiment Distribution")
            st.plotly_chart(fig_pie, use_container_width=True)

        with col2:
            # Bar chart
            fig_bar = go.Figure(data=[
                go.Bar(
                    x=['Positive', 'Neutral', 'Negative'],
                    y=[
                        stats.get('positive', 0),
                        stats.get('neutral', 0),
                        stats.get('negative', 0)
                    ],
                    marker_color=['#28a745', '#ffc107', '#dc3545']
                )
            ])
            fig_bar.update_layout(title="Sentiment Counts")
            st.plotly_chart(fig_bar, use_container_width=True)


def show_data_explorer_page():
    """Data explorer page"""
    st.header("🗂️ Data Explorer")

    col1, col2 = st.columns([3, 1])

    with col1:
        limit = st.slider("Number of posts", 10, 500, 100)

    with col2:
        source = st.selectbox("Source", ["All", "youtube", "twitter", "facebook"])

    posts = get_recent_posts(
        limit=limit,
        source=None if source == "All" else source
    )

    if posts:
        df = pd.DataFrame(posts)

        # Display dataframe
        st.dataframe(
            df[['source', 'author', 'content', 'label', 'confidence', 'timestamp']],
            use_container_width=True
        )

        # Download button
        csv = df.to_csv(index=False)
        st.download_button(
            "Download CSV",
            csv,
            "sentiment_data.csv",
            "text/csv",
            key='download-csv'
        )


def show_crawl_page():
    """Crawl data page"""
    st.header("🌐 Crawl Social Media Data")

    st.markdown("Start crawling data from social media platforms:")

    keyword = st.text_input("Keyword", placeholder="e.g., Vietnam, technology, etc.")

    col1, col2 = st.columns(2)

    with col1:
        sources = st.multiselect(
            "Sources",
            ["youtube", "twitter", "facebook"],
            default=["youtube"]
        )

    with col2:
        max_results = st.number_input("Max results per source", 10, 500, 50)

    if st.button("Start Crawling", type="primary"):
        if keyword and sources:
            with st.spinner("Starting crawl task..."):
                success = crawl_keyword(keyword, sources, max_results)

                if success:
                    st.success(f"Crawling task started for keyword: '{keyword}'")
                    st.info("This may take a few minutes. Check the Data Explorer page for results.")
                else:
                    st.error("Failed to start crawling task")
        else:
            st.warning("Please enter a keyword and select at least one source")


if __name__ == "__main__":
    main()
