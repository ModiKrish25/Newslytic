# core/urls.py

from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    # Main pages
    path('', views.home_view, name='home'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    
    # Authentication
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Articles
    path('articles/', views.article_list_view, name='article_list'),
    path('articles/create/', views.article_create_view, name='article_create'),
    path('articles/<int:pk>/', views.article_detail_view, name='article_detail'),
    path('articles/<int:pk>/edit/', views.article_update_view, name='article_update'),
    path('articles/<int:pk>/delete/', views.article_delete_view, name='article_delete'),
    
    # User interactions
    path('articles/<int:pk>/like/', views.like_article_view, name='like_article'),
    path('articles/<int:pk>/bookmark/', views.bookmark_article_view, name='bookmark_article'),
    
    # User profile
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.profile_edit_view, name='profile_edit'),
    path('profile/change-password/', views.change_password_view, name='change_password'),
    
    # Categories
    path('categories/', views.category_list_view, name='category_list'),
    path('categories/create/', views.category_create_view, name='category_create'),
    path('categories/<int:pk>/', views.category_detail_view, name='category_detail'),
]