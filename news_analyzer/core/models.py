from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.urls import reverse

class UserProfile(models.Model):
    """Extended user profile with additional information."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(max_length=500, blank=True)
    avatar = models.CharField(max_length=255, blank=True, null=True, help_text="Avatar URL or path")
    favorite_categories = models.ManyToManyField('Category', blank=True)
    email_notifications = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"

class Category(models.Model):
    """Represents the category of a news article (e.g., Business, Sports)."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=7, default='#007bff', help_text="Hex color code")
    icon = models.CharField(max_length=50, blank=True, help_text="FontAwesome icon class")

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('core:category_detail', kwargs={'pk': self.pk})

class Article(models.Model):
    """Represents a single scraped news article and its AI-analyzed properties."""
    SOURCE_CHOICES = [
        ('bbc', 'BBC News'),
        ('cnn', 'CNN'),
        ('reuters', 'Reuters'),
        ('guardian', 'The Guardian'),
        ('nytimes', 'The New York Times'),
        ('custom', 'Custom/Manual'),
    ]

    SENTIMENT_CHOICES = [
        ('POSITIVE', 'Positive'),
        ('NEGATIVE', 'Negative'),
        ('NEUTRAL', 'Neutral'),
    ]

    # Basic Article Information
    source = models.CharField(max_length=100, choices=SOURCE_CHOICES)
    headline = models.CharField(max_length=255)
    url = models.URLField(unique=True, max_length=500, db_index=True)
    content = models.TextField(help_text="The full content of the article.")
    publication_date = models.DateTimeField(null=True, blank=True, help_text="Original publication date.")
    scraped_date = models.DateTimeField(auto_now_add=True)

    # User Management
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_articles')
    is_public = models.BooleanField(default=True, help_text="Whether this article is visible to all users")
    is_featured = models.BooleanField(default=False, help_text="Featured articles appear prominently")

    # AI-Generated Fields
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    sentiment = models.CharField(max_length=20, choices=SENTIMENT_CHOICES, null=True, blank=True, help_text="e.g., POSITIVE, NEGATIVE, NEUTRAL")
    sentiment_score = models.FloatField(null=True, blank=True, help_text="Confidence score of the sentiment analysis (0 to 1).")
    summary = models.TextField(null=True, blank=True, help_text="AI-generated summary of the article.")

    # User Interactions
    likes = models.ManyToManyField(User, related_name='liked_articles', blank=True)
    bookmarks = models.ManyToManyField(User, related_name='bookmarked_articles', blank=True)
    views = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-publication_date'] # Show newest articles first

    def __str__(self):
        return f"{self.headline} ({self.source})"

    def get_absolute_url(self):
        return reverse('core:article_detail', kwargs={'pk': self.pk})

    def increment_views(self):
        self.views += 1
        self.save(update_fields=['views'])

    @property
    def like_count(self):
        return self.likes.count()

    @property
    def bookmark_count(self):
        return self.bookmarks.count()

class Comment(models.Model):
    """User comments on articles."""
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_approved = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Comment by {self.user.username} on {self.article.headline}"

class ArticleAnalytics(models.Model):
    """Track analytics for articles."""
    article = models.OneToOneField(Article, on_delete=models.CASCADE, related_name='analytics')
    total_views = models.PositiveIntegerField(default=0)
    unique_views = models.PositiveIntegerField(default=0)
    avg_time_spent = models.FloatField(default=0.0, help_text="Average time spent reading in seconds")
    bounce_rate = models.FloatField(default=0.0, help_text="Percentage of users who left without interaction")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Analytics for {self.article.headline}"