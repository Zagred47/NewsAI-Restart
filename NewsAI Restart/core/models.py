from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    email_artificiale = models.EmailField(blank=True, null=True)
    piano_id = models.IntegerField(default=1)
    threshold = models.IntegerField(
        default=5, 
        validators=[MinValueValidator(0), MaxValueValidator(10)],
        help_text="Global relevance threshold (0-10)"
    )

    def __str__(self):
        return self.user.username

class Interest(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='interests')
    name = models.CharField(max_length=200, help_text="Interest name (e.g., 'AI', 'Tech')")
    description = models.TextField(help_text="What you're interested in")
    exclusions = models.TextField(blank=True, help_text="Topics to exclude (anti-interests), comma-separated")
    is_active = models.BooleanField(default=True, help_text="Whether this interest affects feed visibility")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('user', 'name')

    def __str__(self):
        return f"{self.name} ({self.user.username})"
    
    def get_exclusions_list(self):
        """Returns exclusions as a list"""
        if not self.exclusions:
            return []
        return [e.strip() for e in self.exclusions.split(',') if e.strip()]

class Source(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    url = models.URLField()
    slug = models.CharField(max_length=255, unique=True)
    script_code = models.TextField(blank=True, help_text="Python code for the scraper")
    scraping_mode = models.CharField(max_length=50, default="pubblico")
    status = models.CharField(max_length=50, default="active")
    is_active = models.BooleanField(default=True, help_text="If active, this source will be scraped.")
    last_scraped_at = models.DateTimeField(null=True, blank=True)
    last_scrape_log = models.TextField(null=True, blank=True, help_text="Log output from the last scraping attempt.")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.slug} ({self.user.username})"

class Article(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.ForeignKey(Source, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=500)
    link = models.URLField(max_length=500)
    content = models.TextField()
    pub_date = models.DateTimeField(null=True, blank=True)
    visibility = models.CharField(max_length=50, default="public") # public, private
    read_status = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('source', 'link')

    def __str__(self):
        return self.title

class Pertinence(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='pertinences')
    interest = models.ForeignKey(Interest, on_delete=models.CASCADE, related_name='pertinences', null=True, blank=True)
    score = models.IntegerField()
    reason = models.TextField()

    class Meta:
        unique_together = ('article', 'interest')

    def __str__(self):
        return f"{self.score} - {self.article.title} ({self.interest.name if self.interest else 'N/A'})"
