# from celery import shared_task
# import requests
# from bs4 import BeautifulSoup
# from .models import Article
# from datetime import datetime
# from dateutil.parser import parse # pip install python-dateutil
# from .models import Article, Category
# from .ml_services import classify_article_text

# @shared_task
# def scrape_source(source_name, source_url, article_selector, headline_selector, link_selector):
#     """Scrapes a news source and saves new articles."""
#     try:
#         response = requests.get(source_url)
#         soup = BeautifulSoup(response.content, 'html.parser')

#         for item in soup.select(article_selector):
#             link = item.select_one(link_selector)
#             if not link or not link.has_attr('href'):
#                 continue

#             article_url = link['href']
#             # Basic check to avoid re-scraping
#             if Article.objects.filter(url=article_url).exists():
#                 continue

#             headline = item.select_one(headline_selector).get_text(strip=True)

#             # In a real-world scenario, you'd navigate to the article_url
#             # to scrape the full content and publication date.
#             # For this example, we'll use placeholder content.
#             article_content = "Full article content would be scraped here."
#             pub_date = datetime.now() # Placeholder

#             Article.objects.create(
#                 source=source_name,
#                 headline=headline,
#                 url=article_url,
#                 content=article_content,
#                 publication_date=pub_date
#             )
#         return f"Successfully scraped {source_name}"
#     except Exception as e:
#         return f"Error scraping {source_name}: {e}"

# @shared_task
# def process_articles_for_classification():
#     """Finds unclassified articles and assigns a category."""
#     # Get all predefined categories from the DB
#     categories = list(Category.objects.values_list('name', flat=True))
#     if not categories:
#         return "No categories defined. Please add categories in the admin panel."

#     unprocessed_articles = Article.objects.filter(category__isnull=True)
#     for article in unprocessed_articles:
#         # Use headline + a snippet of content for better accuracy
#         text_to_classify = f"{article.headline}. {article.content[:500]}"
#         category_name = classify_article_text(text_to_classify, categories)

#         # Get or create the category object and assign it
#         category, _ = Category.objects.get_or_create(name=category_name)
#         article.category = category
#         article.save()
#     return f"Classified {unprocessed_articles.count()} articles."



# core/tasks.py

from celery import shared_task
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from dateutil.parser import parse

from django.core.mail import send_mail
from django.contrib.auth.models import User
from django.conf import settings

from .models import Article, Category
from .ml_services import classify_article_text, analyze_sentiment_of_text, summarize_text

# --- Task 1: Web Scraping ---
@shared_task(rate_limit='1/m') # Limit to 1 execution per minute to be polite
def scrape_bbc_news():
    """A specific scraper task for BBC News Technology section."""
    source_name = "BBC News"
    url = "https://www.bbc.com/news/technology"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # NOTE: Selectors are fragile and need to be updated if the website layout changes.
        links = soup.select('a[href*="/news/technology-"]')
        
        for link in links:
            article_url = link['href']
            if not article_url.startswith('http'):
                article_url = f"https://www.bbc.com{article_url}"

            if Article.objects.filter(url=article_url).exists():
                continue # Skip if article already exists

            headline = link.get_text(strip=True)
            if not headline or len(headline) < 20: # Basic filter for valid headlines
                continue

            # In a real scraper, you'd visit article_url to get full content and pub_date
            Article.objects.create(
                source=source_name,
                headline=headline,
                url=article_url,
                content=f"Placeholder content for {headline}. Full content would be scraped from the article page.",
                publication_date=datetime.now() # Placeholder date
            )
        return f"Scraped {len(links)} links from {source_name}."
    except requests.RequestException as e:
        return f"Error scraping {source_name}: {e}"


# --- Task 2: Article Processing (Batch) ---
@shared_task
def process_new_articles():
    """A single task to run classification, sentiment, and summarization for new articles."""
    unprocessed_articles = Article.objects.filter(category__isnull=True, sentiment__isnull=True)
    
    if not unprocessed_articles.exists():
        return "No new articles to process."

    # Get categories from DB to pass to the classifier
    categories = list(Category.objects.values_list('name', flat=True))
    if not categories:
        return "No categories found in the database. Please add some via the admin panel."

    processed_count = 0
    for article in unprocessed_articles:
        # Combine headline and content for better context
        text_to_analyze = f"{article.headline}. {article.content}"

        # 1. Classify
        category_name = classify_article_text(text_to_analyze, categories)
        if category_name:
            category, _ = Category.objects.get_or_create(name=category_name)
            article.category = category

        # 2. Analyze Sentiment
        sentiment_result = analyze_sentiment_of_text(article.headline) # Headline is often enough
        if sentiment_result:
            article.sentiment = sentiment_result['label']
            article.sentiment_score = sentiment_result['score']
        
        # 3. Summarize
        article.summary = summarize_text(article.content)

        article.save()
        processed_count += 1
        
    return f"Successfully processed {processed_count} new articles."


# --- Task 3: Daily Email Summary ---
@shared_task
def send_daily_summary_email():
    """Generates and emails a summary of top news from the last 24 hours."""
    yesterday = datetime.now() - timedelta(days=1)
    top_articles = Article.objects.filter(publication_date__gte=yesterday, summary__isnull=False).order_by('-publication_date')[:5]

    if not top_articles:
        return "No new articles with summaries to send."

    subject = f"Your AI News Briefing for {datetime.now().strftime('%B %d, %Y')}"
    email_body = "<h1>Your Daily News Summary</h1>"
    
    for article in top_articles:
        email_body += f"<h2>{article.headline} ({article.source})</h2>"
        email_body += f"<p><b>Category:</b> {article.category.name if article.category else 'N/A'}"
        email_body += f" | <b>Sentiment:</b> {article.sentiment} ({article.sentiment_score:.2f})</p>"
        email_body += f"<p><i>{article.summary}</i></p>"
        email_body += f"<a href='{article.url}'>Read Full Article</a><hr>"

    # Send to all active users
    users = User.objects.filter(is_active=True, email__isnull=False)
    recipient_list = [user.email for user in users]

    if recipient_list:
        send_mail(
            subject=subject,
            message='', # Plain text version can be empty if HTML is provided
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipient_list,
            html_message=email_body,
            fail_silently=False,
        )
    return f"Daily summary sent to {len(recipient_list)} users."