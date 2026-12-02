from django.contrib import admin
from django.utils.html import format_html
from .models import UserProfile, Category, Article, Comment, ArticleAnalytics

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'email_notifications', 'created_at']
    list_filter = ['email_notifications', 'created_at']
    search_fields = ['user__username', 'user__email', 'bio']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'article_count', 'color_display', 'icon']
    search_fields = ['name', 'description']
    
    def article_count(self, obj):
        return obj.article_set.count()
    article_count.short_description = 'Articles'
    
    def color_display(self, obj):
        return format_html(
            '<span style="background-color: {}; padding: 5px 10px; border-radius: 3px; color: white;">{}</span>',
            obj.color, obj.color
        )
    color_display.short_description = 'Color'

@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ['headline', 'source', 'category', 'sentiment', 'created_by', 'is_featured', 'is_public', 'views', 'like_count', 'bookmark_count', 'publication_date']
    list_filter = ['source', 'category', 'sentiment', 'is_featured', 'is_public', 'publication_date', 'scraped_date']
    search_fields = ['headline', 'content', 'summary', 'created_by__username']
    readonly_fields = ['scraped_date', 'views', 'like_count', 'bookmark_count']
    list_editable = ['is_featured', 'is_public']
    date_hierarchy = 'publication_date'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('source', 'headline', 'url', 'content', 'publication_date')
        }),
        ('AI Analysis', {
            'fields': ('category', 'sentiment', 'sentiment_score', 'summary')
        }),
        ('User Management', {
            'fields': ('created_by', 'is_public', 'is_featured')
        }),
        ('Statistics', {
            'fields': ('views', 'like_count', 'bookmark_count', 'scraped_date'),
            'classes': ('collapse',)
        }),
    )
    
    def like_count(self, obj):
        return obj.likes.count()
    like_count.short_description = 'Likes'
    
    def bookmark_count(self, obj):
        return obj.bookmarks.count()
    bookmark_count.short_description = 'Bookmarks'

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['user', 'article', 'content_preview', 'is_approved', 'created_at']
    list_filter = ['is_approved', 'created_at']
    search_fields = ['user__username', 'article__headline', 'content']
    list_editable = ['is_approved']
    readonly_fields = ['created_at', 'updated_at']
    
    def content_preview(self, obj):
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
    content_preview.short_description = 'Content'

@admin.register(ArticleAnalytics)
class ArticleAnalyticsAdmin(admin.ModelAdmin):
    list_display = ['article', 'total_views', 'unique_views', 'avg_time_spent', 'bounce_rate']
    list_filter = ['created_at']
    search_fields = ['article__headline']
    readonly_fields = ['created_at', 'updated_at']
    
    def has_add_permission(self, request):
        return False  # Analytics should be created automatically 