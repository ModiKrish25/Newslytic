from django.test import TestCase

# Create your tests here.
# core/tests.py

from django.test import TestCase
from django.urls import reverse
from .models import Category, Article
from datetime import datetime

class DashboardViewTests(TestCase):

    def test_dashboard_view_with_no_articles(self):
        """
        If no articles exist, the dashboard should still load and show a message.
        """
        response = self.client.get(reverse('core:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No analyzed articles found")

    def test_dashboard_view_with_articles(self):
        """
        If articles exist, the dashboard should render charts.
        """
        # Create some sample data
        cat = Category.objects.create(name="Tech")
        Article.objects.create(
            source="Test News",
            headline="Test Headline",
            url="http://example.com/test",
            content="Test content.",
            publication_date=datetime.now(),
            category=cat,
            sentiment="POSITIVE",
            sentiment_score=0.99
        )
        
        response = self.client.get(reverse('core:dashboard'))
        self.assertEqual(response.status_code, 200)
        # Check if the plotly chart container is in the response
        self.assertContains(response, '<div id="plotly-div">')
        self.assertContains(response, "Article Distribution by Category")