# core/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.http import JsonResponse, HttpResponseRedirect
from django.urls import reverse
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.utils import timezone
from django.views.decorators.http import require_POST
import pandas as pd
import plotly.express as px
from .models import Article, Category, UserProfile, Comment, ArticleAnalytics
from .forms import (
    CustomUserCreationForm, CustomAuthenticationForm, UserProfileForm, 
    UserUpdateForm, ArticleForm, CategoryForm, CommentForm, 
    ArticleSearchForm, PasswordChangeForm
)

# Authentication Views
def register_view(request):
    """User registration view."""
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully! Welcome to Newslytic.')
            return redirect('core:dashboard')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'core/auth/register.html', {'form': form})

def login_view(request):
    """User login view."""
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    
    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {user.username}!')
                return redirect('core:dashboard')
    else:
        form = CustomAuthenticationForm()
    
    return render(request, 'core/auth/login.html', {'form': form})

@login_required
def logout_view(request):
    """User logout view."""
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('core:home')

# Main Views
def home_view(request):
    """Home page with featured articles and latest news."""
    featured_articles = Article.objects.filter(is_featured=True, is_public=True)[:6]
    latest_articles = Article.objects.filter(is_public=True)[:12]
    categories = Category.objects.all()
    
    context = {
        'featured_articles': featured_articles,
        'latest_articles': latest_articles,
        'categories': categories,
    }
    return render(request, 'core/home.html', context)

def dashboard_view(request):
    """Enhanced dashboard with analytics and user-specific data."""
    if not request.user.is_authenticated:
        return redirect('core:login')
    
    # Get user-specific data
    user_articles = Article.objects.filter(created_by=request.user)
    user_bookmarks = request.user.bookmarked_articles.all()
    user_likes = request.user.liked_articles.all()
    
    # Analytics data
    total_articles = Article.objects.filter(is_public=True).count()
    total_categories = Category.objects.count()
    
    # Get articles for analytics (only public ones with sentiment data)
    articles = Article.objects.filter(is_public=True, sentiment__isnull=False)
    
    if articles.exists():
        # Convert to DataFrame for plotting
        df = pd.DataFrame(list(articles.values(
            'publication_date', 'category__name', 'sentiment', 'source'
        )))
        
        # Chart 1: Category Distribution
        category_counts = df['category__name'].value_counts().reset_index()
        fig_cat = px.pie(category_counts, names='category__name', values='count', 
                         title='Article Distribution by Category',
                         color_discrete_sequence=px.colors.sequential.RdBu)
        chart_cat_div = fig_cat.to_html(full_html=False)

        # Chart 2: Sentiment Distribution
        sentiment_counts = df['sentiment'].value_counts().reset_index()
        fig_sentiment = px.bar(sentiment_counts, x='sentiment', y='count',
                               title='Sentiment Distribution',
                               color='sentiment',
                               color_discrete_map={'POSITIVE': 'green', 'NEGATIVE': 'red', 'NEUTRAL': 'blue'})
        chart_sentiment_div = fig_sentiment.to_html(full_html=False)

        # Chart 3: Articles by Source
        source_counts = df['source'].value_counts().reset_index()
        fig_source = px.bar(source_counts, x='source', y='count',
                            title='Articles by Source')
        chart_source_div = fig_source.to_html(full_html=False)
    else:
        chart_cat_div = None
        chart_sentiment_div = None
        chart_source_div = None

    context = {
        'total_articles': total_articles,
        'total_categories': total_categories,
        'user_articles_count': user_articles.count(),
        'user_bookmarks_count': user_bookmarks.count(),
        'chart_category_distribution': chart_cat_div,
        'chart_sentiment_distribution': chart_sentiment_div,
        'chart_source_distribution': chart_source_div,
        'recent_user_articles': user_articles[:5],
        'recent_bookmarks': user_bookmarks[:5],
    }
    return render(request, 'core/dashboard.html', context)

# Article Views
def article_list_view(request):
    """Display all articles with search and filtering."""
    search_form = ArticleSearchForm(request.GET)
    articles = Article.objects.filter(is_public=True)
    
    if search_form.is_valid():
        query = search_form.cleaned_data.get('query')
        category = search_form.cleaned_data.get('category')
        source = search_form.cleaned_data.get('source')
        sentiment = search_form.cleaned_data.get('sentiment')
        date_from = search_form.cleaned_data.get('date_from')
        date_to = search_form.cleaned_data.get('date_to')
        
        if query:
            articles = articles.filter(
                Q(headline__icontains=query) | 
                Q(content__icontains=query) |
                Q(summary__icontains=query)
            )
        
        if category:
            articles = articles.filter(category=category)
        
        if source:
            articles = articles.filter(source=source)
        
        if sentiment:
            articles = articles.filter(sentiment=sentiment)
        
        if date_from:
            articles = articles.filter(publication_date__date__gte=date_from)
        
        if date_to:
            articles = articles.filter(publication_date__date__lte=date_to)
    
    # Pagination
    paginator = Paginator(articles, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'articles': page_obj,
        'search_form': search_form,
        'categories': Category.objects.all(),
    }
    return render(request, 'core/articles/article_list.html', context)

def article_detail_view(request, pk):
    """Display detailed view of an article."""
    article = get_object_or_404(Article, pk=pk, is_public=True)
    
    # Increment view count
    article.increment_views()
    
    # Handle comment submission
    if request.method == 'POST' and request.user.is_authenticated:
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.article = article
            comment.user = request.user
            comment.save()
            messages.success(request, 'Comment added successfully!')
            return redirect('core:article_detail', pk=pk)
    else:
        comment_form = CommentForm()
    
    # Check if user has liked/bookmarked this article
    user_liked = False
    user_bookmarked = False
    if request.user.is_authenticated:
        user_liked = article.likes.filter(id=request.user.id).exists()
        user_bookmarked = article.bookmarks.filter(id=request.user.id).exists()
    
    context = {
        'article': article,
        'comment_form': comment_form,
        'comments': article.comments.filter(is_approved=True),
        'user_liked': user_liked,
        'user_bookmarked': user_bookmarked,
        'related_articles': Article.objects.filter(
            category=article.category, is_public=True
        ).exclude(pk=article.pk)[:3],
    }
    return render(request, 'core/articles/article_detail.html', context)

@login_required
def article_create_view(request):
    """Create a new article."""
    if request.method == 'POST':
        form = ArticleForm(request.POST)
        if form.is_valid():
            article = form.save(commit=False)
            article.created_by = request.user
            article.save()
            messages.success(request, 'Article created successfully!')
            return redirect('core:article_detail', pk=article.pk)
    else:
        form = ArticleForm()
    
    context = {
        'form': form,
        'title': 'Create New Article',
    }
    return render(request, 'core/articles/article_form.html', context)

@login_required
def article_update_view(request, pk):
    """Update an existing article."""
    article = get_object_or_404(Article, pk=pk, created_by=request.user)
    
    if request.method == 'POST':
        form = ArticleForm(request.POST, instance=article)
        if form.is_valid():
            form.save()
            messages.success(request, 'Article updated successfully!')
            return redirect('core:article_detail', pk=article.pk)
    else:
        form = ArticleForm(instance=article)
    
    context = {
        'form': form,
        'article': article,
        'title': 'Edit Article',
    }
    return render(request, 'core/articles/article_form.html', context)

@login_required
def article_delete_view(request, pk):
    """Delete an article."""
    article = get_object_or_404(Article, pk=pk, created_by=request.user)
    
    if request.method == 'POST':
        article.delete()
        messages.success(request, 'Article deleted successfully!')
        return redirect('core:article_list')
    
    return render(request, 'core/articles/article_confirm_delete.html', {'article': article})

# User Interaction Views
@login_required
@require_POST
def like_article_view(request, pk):
    """Like/unlike an article."""
    article = get_object_or_404(Article, pk=pk, is_public=True)
    
    if article.likes.filter(id=request.user.id).exists():
        article.likes.remove(request.user)
        liked = False
    else:
        article.likes.add(request.user)
        liked = True
    
    return JsonResponse({
        'liked': liked,
        'like_count': article.like_count,
    })

@login_required
@require_POST
def bookmark_article_view(request, pk):
    """Bookmark/unbookmark an article."""
    article = get_object_or_404(Article, pk=pk, is_public=True)
    
    if article.bookmarks.filter(id=request.user.id).exists():
        article.bookmarks.remove(request.user)
        bookmarked = False
    else:
        article.bookmarks.add(request.user)
        bookmarked = True
    
    return JsonResponse({
        'bookmarked': bookmarked,
        'bookmark_count': article.bookmark_count,
    })

# User Profile Views
@login_required
def profile_view(request):
    """User profile view."""
    user_articles = Article.objects.filter(created_by=request.user)
    bookmarked_articles = request.user.bookmarked_articles.all()
    liked_articles = request.user.liked_articles.all()
    
    context = {
        'user_articles': user_articles,
        'bookmarked_articles': bookmarked_articles,
        'liked_articles': liked_articles,
    }
    return render(request, 'core/profile/profile.html', context)

@login_required
def profile_edit_view(request):
    """Edit user profile."""
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=request.user.profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('core:profile')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = UserProfileForm(instance=request.user.profile)
    
    context = {
        'user_form': user_form,
        'profile_form': profile_form,
    }
    return render(request, 'core/profile/profile_edit.html', context)

@login_required
def change_password_view(request):
    """Change user password."""
    if request.method == 'POST':
        form = PasswordChangeForm(request.POST)
        if form.is_valid():
            old_password = form.cleaned_data['old_password']
            new_password = form.cleaned_data['new_password1']
            
            if request.user.check_password(old_password):
                request.user.set_password(new_password)
                request.user.save()
                messages.success(request, 'Password changed successfully!')
                return redirect('core:profile')
            else:
                messages.error(request, 'Current password is incorrect.')
    else:
        form = PasswordChangeForm()
    
    return render(request, 'core/profile/change_password.html', {'form': form})

# Category Views
def category_list_view(request):
    """Display all categories."""
    categories = Category.objects.annotate(article_count=Count('article'))
    return render(request, 'core/categories/category_list.html', {'categories': categories})

def category_detail_view(request, pk):
    """Display articles in a specific category."""
    category = get_object_or_404(Category, pk=pk)
    articles = Article.objects.filter(category=category, is_public=True)
    
    # Pagination
    paginator = Paginator(articles, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'category': category,
        'articles': page_obj,
    }
    return render(request, 'core/categories/category_detail.html', context)

@login_required
def category_create_view(request):
    """Create a new category (admin only)."""
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to create categories.')
        return redirect('core:category_list')
    
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category created successfully!')
            return redirect('core:category_list')
    else:
        form = CategoryForm()
    
    return render(request, 'core/categories/category_form.html', {'form': form})