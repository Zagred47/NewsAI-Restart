from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('sources/', views.SourceListView.as_view(), name='source_list'),
    path('sources/add/', views.SourceCreateView.as_view(), name='source_add'),
    path('sources/<uuid:pk>/toggle/', views.toggle_source, name='source_toggle'),
    path('sources/<uuid:pk>/run/', views.run_source_scraping, name='source_run'),
    path('interests/', views.InterestListView.as_view(), name='interest_list'),
    path('interests/add/', views.InterestCreateView.as_view(), name='interest_add'),
    path('interests/<uuid:pk>/edit/', views.InterestUpdateView.as_view(), name='interest_edit'),
    path('interests/<uuid:pk>/delete/', views.InterestDeleteView.as_view(), name='interest_delete'),
    path('interests/<uuid:pk>/toggle/', views.toggle_interest, name='interest_toggle'),
    path('settings/threshold/', views.update_threshold, name='update_threshold'),
    path('login/', auth_views.LoginView.as_view(template_name='core/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('register/', views.register, name='register'),
]
