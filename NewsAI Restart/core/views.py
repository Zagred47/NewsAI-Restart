from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView
from django.urls import reverse_lazy
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from .models import Source, Pertinence, Article, UserProfile

@login_required
def dashboard(request):
    # Get user's threshold (get_or_create profile to ensure it exists)
    profile, created = request.user.profile, False
    try:
        profile = request.user.profile
        threshold = profile.threshold
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)
        threshold = profile.threshold
    
    # Show articles where:
    # 1. Interest is active
    # 2. Score >= user's threshold
    # Filter by article's user to show only user's articles
    pertinences = Pertinence.objects.filter(
        article__user=request.user,
        interest__is_active=True,
        score__gte=threshold
    ).select_related('article', 'article__source', 'interest').order_by('-score', '-article__created_at')
    
    # Check if user has any sources and interests
    has_sources = Source.objects.filter(user=request.user).exists()
    has_interests = Interest.objects.filter(user=request.user).exists()
    
    context = {
        'pertinences': pertinences, 
        'threshold': threshold,
        'has_sources': has_sources,
        'has_interests': has_interests
    }
    
    return render(request, 'core/dashboard.html', context)


class SourceListView(LoginRequiredMixin, ListView):
    model = Source
    template_name = 'core/source_list.html'
    context_object_name = 'sources'

    def get_queryset(self):
        return Source.objects.filter(user=self.request.user)

class SourceCreateView(LoginRequiredMixin, CreateView):
    model = Source
    fields = ['url', 'slug']
    template_name = 'core/source_form.html'
    success_url = reverse_lazy('source_list')

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'core/register.html', {'form': form})

@login_required
def toggle_source(request, pk):
    from django.http import JsonResponse
    from django.shortcuts import get_object_or_404
    
    source = get_object_or_404(Source, pk=pk, user=request.user)
    source.is_active = not source.is_active
    source.save()
    
    return JsonResponse({
        'success': True,
        'is_active': source.is_active,
        'status_text': 'active' if source.is_active else 'inactive'
    })

# Interest Management Views
from .models import Interest
from django.views.generic import ListView, CreateView, UpdateView, DeleteView

class InterestListView(LoginRequiredMixin, ListView):
    model = Interest
    template_name = 'core/interest_list.html'
    context_object_name = 'interests'

    def get_queryset(self):
        return Interest.objects.filter(user=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            context['threshold'] = self.request.user.profile.threshold
        except UserProfile.DoesNotExist:
            UserProfile.objects.create(user=self.request.user)
            context['threshold'] = 5
        return context

class InterestCreateView(LoginRequiredMixin, CreateView):
    model = Interest
    fields = ['name', 'description', 'exclusions']
    template_name = 'core/interest_form.html'
    success_url = reverse_lazy('interest_list')

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)

class InterestUpdateView(LoginRequiredMixin, UpdateView):
    model = Interest
    fields = ['name', 'description', 'exclusions', 'is_active']
    template_name = 'core/interest_form.html'
    success_url = reverse_lazy('interest_list')
    
    def get_queryset(self):
        return Interest.objects.filter(user=self.request.user)

class InterestDeleteView(LoginRequiredMixin, DeleteView):
    model = Interest
    success_url = reverse_lazy('interest_list')
    template_name = 'core/interest_confirm_delete.html'
    
    def get_queryset(self):
        return Interest.objects.filter(user=self.request.user)

@login_required
def toggle_interest(request, pk):
    from django.http import JsonResponse
    from django.shortcuts import get_object_or_404
    
    interest = get_object_or_404(Interest, pk=pk, user=request.user)
    interest.is_active = not interest.is_active
    interest.save()
    
    return JsonResponse({
        'success': True,
        'is_active': interest.is_active,
        'status_text': 'active' if interest.is_active else 'inactive'
    })

@login_required
def update_threshold(request):
    from django.http import JsonResponse
    import json
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            threshold = int(data.get('threshold', 5))
            
            # Ensure threshold is in valid range
            if not (0 <= threshold <= 10):
                return JsonResponse({'success': False, 'error': 'Threshold must be between 0 and 10'})
            
            # Update user profile
            profile, created = UserProfile.objects.get_or_create(user=request.user)
            profile.threshold = threshold
            profile.save()
            
            return JsonResponse({'success': True, 'threshold': threshold})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})


@login_required
def run_source_scraping(request, pk):
    from django.http import JsonResponse
    from django.shortcuts import get_object_or_404
    from .services import process_source
    
    source = get_object_or_404(Source, pk=pk, user=request.user)
    
    try:
        results = process_source(source)
        return JsonResponse(results)
    except Exception as e:
        return JsonResponse({'status': 'error', 'errors': [str(e)]}, status=500)

