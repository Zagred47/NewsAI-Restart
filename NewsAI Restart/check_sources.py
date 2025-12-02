import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'newsai_project.settings')
django.setup()

from core.models import Source

print("Checking sources...")
for s in Source.objects.all():
    print(f"Slug: {s.slug}")
    print(f"URL: {s.url}")
    print(f"Script Len: {len(s.script_code) if s.script_code else 0}")
    print("-" * 20)
