from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from core.models import Category, Article, UserProfile
from datetime import timedelta
import random

class Command(BaseCommand):
    help = 'Create sample data for the Newslytic application'

    def handle(self, *args, **options):
        self.stdout.write('Creating sample data...')
        
        # Create categories
        categories_data = [
            {'name': 'Technology', 'description': 'Latest tech news and innovations', 'color': '#007bff', 'icon': 'fas fa-microchip'},
            {'name': 'Business', 'description': 'Business and financial news', 'color': '#28a745', 'icon': 'fas fa-chart-line'},
            {'name': 'Politics', 'description': 'Political news and analysis', 'color': '#dc3545', 'icon': 'fas fa-landmark'},
            {'name': 'Sports', 'description': 'Sports news and updates', 'color': '#ffc107', 'icon': 'fas fa-futbol'},
            {'name': 'Entertainment', 'description': 'Entertainment and celebrity news', 'color': '#e83e8c', 'icon': 'fas fa-film'},
            {'name': 'Health', 'description': 'Health and medical news', 'color': '#20c997', 'icon': 'fas fa-heartbeat'},
        ]
        
        categories = []
        for cat_data in categories_data:
            category, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults=cat_data
            )
            categories.append(category)
            if created:
                self.stdout.write(f'Created category: {category.name}')
        
        # Create sample articles
        articles_data = [
            {
                'headline': 'AI Breakthrough in Natural Language Processing',
                'content': 'Researchers have made significant progress in natural language processing, achieving new benchmarks in understanding and generating human-like text. This breakthrough could revolutionize how we interact with technology.',
                'source': 'bbc',
                'sentiment': 'POSITIVE',
                'sentiment_score': 0.85,
                'summary': 'Major advancement in AI language processing technology.',
                'is_featured': True,
                'is_public': True,
            },
            {
                'headline': 'Global Markets React to Economic Policy Changes',
                'content': 'Financial markets worldwide showed mixed reactions to recent economic policy announcements. Analysts predict continued volatility as investors adjust to new regulations.',
                'source': 'reuters',
                'sentiment': 'NEUTRAL',
                'sentiment_score': 0.12,
                'summary': 'Mixed market reactions to new economic policies.',
                'is_featured': True,
                'is_public': True,
            },
            {
                'headline': 'Climate Change Summit Addresses Global Concerns',
                'content': 'World leaders gathered at the climate summit to discuss urgent environmental challenges. New commitments were made to reduce carbon emissions and promote renewable energy.',
                'source': 'guardian',
                'sentiment': 'POSITIVE',
                'sentiment_score': 0.78,
                'summary': 'International climate summit yields new environmental commitments.',
                'is_featured': False,
                'is_public': True,
            },
            {
                'headline': 'Tech Company Faces Privacy Controversy',
                'content': 'A major technology company is under scrutiny for alleged privacy violations. Users and regulators are calling for increased transparency and better data protection measures.',
                'source': 'cnn',
                'sentiment': 'NEGATIVE',
                'sentiment_score': -0.65,
                'summary': 'Technology company faces privacy violation allegations.',
                'is_featured': False,
                'is_public': True,
            },
            {
                'headline': 'Olympic Games Set New Records',
                'content': 'The latest Olympic Games have broken multiple world records, showcasing exceptional athletic performance and determination. Athletes from around the world demonstrated incredible skill and sportsmanship.',
                'source': 'nytimes',
                'sentiment': 'POSITIVE',
                'sentiment_score': 0.92,
                'summary': 'Olympic Games achieve multiple world records.',
                'is_featured': True,
                'is_public': True,
            },
            {
                'headline': 'Healthcare System Faces Challenges',
                'content': 'Healthcare systems worldwide are struggling with increased demand and limited resources. Medical professionals are calling for systemic reforms to improve patient care.',
                'source': 'bbc',
                'sentiment': 'NEGATIVE',
                'sentiment_score': -0.45,
                'summary': 'Global healthcare systems face resource challenges.',
                'is_featured': False,
                'is_public': True,
            },
        ]
        
        # Create articles with random dates and categories
        for i, article_data in enumerate(articles_data):
            # Random date within last 30 days
            random_days = random.randint(0, 30)
            publication_date = timezone.now() - timedelta(days=random_days)
            
            article = Article.objects.create(
                headline=article_data['headline'],
                content=article_data['content'],
                source=article_data['source'],
                sentiment=article_data['sentiment'],
                sentiment_score=article_data['sentiment_score'],
                summary=article_data['summary'],
                is_featured=article_data['is_featured'],
                is_public=article_data['is_public'],
                publication_date=publication_date,
                category=random.choice(categories),
                views=random.randint(10, 500),
            )
            
            # Add some random likes and bookmarks
            if random.random() > 0.5:
                article.likes.add(User.objects.first())
            if random.random() > 0.7:
                article.bookmarks.add(User.objects.first())
            
            self.stdout.write(f'Created article: {article.headline}')
        
        # Create user profiles for existing users
        for user in User.objects.all():
            UserProfile.objects.get_or_create(user=user)
            self.stdout.write(f'Created profile for user: {user.username}')
        
        self.stdout.write(
            self.style.SUCCESS('Successfully created sample data!')
        ) 