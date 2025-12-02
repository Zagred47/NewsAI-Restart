import os
import django
import time
import sys

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'newsai_project.settings')
django.setup()

from core.models import Source
from core.services import generate_feed_script_code, run_feed_script

def debug_run():
    print("--- Starting Debug Run ---")
    source = Source.objects.first()
    if not source:
        print("No sources found.")
        return

    print(f"Target Source: {source.url}")
    print(f"Current Script Code Length: {len(source.script_code) if source.script_code else 0}")

    if not source.script_code:
        print("Generating script code... (this might take time)")
        start = time.time()
        try:
            code = generate_feed_script_code(source.url)
            print(f"Script generated in {time.time() - start:.2f}s")
            print(f"Code preview: {code[:100]}...")
            source.script_code = code
            source.save()
        except Exception as e:
            print(f"Error generating script: {e}")
            return
    else:
        print("Using existing script code.")
        print(f"--- CODE START ---\n{source.script_code}\n--- CODE END ---")

    print("Running feed script...")
    start = time.time()
    try:
        articles = run_feed_script(source.script_code, source.url)
        print(f"Script executed in {time.time() - start:.2f}s")
        print(f"Found {len(articles)} articles.")
        for art in articles[:3]:
            print(f" - {art.get('title', 'No Title')}")
    except Exception as e:
        print(f"Error running script: {e}")

if __name__ == "__main__":
    debug_run()
