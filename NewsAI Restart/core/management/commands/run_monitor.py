from django.core.management.base import BaseCommand
from core.models import Source, Article, Pertinence, UserProfile
from core.services import generate_feed_script_code, run_feed_script, filter_with_groq
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

class Command(BaseCommand):
    help = 'Runs the NewsAI monitor to scrape and filter articles'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting NewsAI Monitor...'))
        
        while True:
            sources = Source.objects.filter(status="active", is_active=True)
            self.stdout.write(f"Checking {sources.count()} sources...")
            
            # Simple sequential processing for now, can be parallelized
            for source in sources:
                self.process_source(source)
            
            self.stdout.write("Cycle complete. Sleeping for 60 seconds...")
            time.sleep(60)

    def process_source(self, source):
        self.stdout.write(f"Processing {source.url}...")
        
        from core.services import process_source
        
        results = process_source(source)
        
        if results["status"] == "error":
            for error in results["errors"]:
                self.stdout.write(self.style.ERROR(error))
        else:
            if results["new_articles"] > 0:
                self.stdout.write(self.style.SUCCESS(f"Found and saved {results['new_articles']} new articles."))
            else:
                self.stdout.write("No new articles.")

