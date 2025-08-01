from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('api/voice-transcribe/', views.voice_transcribe_api, name='voice_transcribe_api'), # Renamed for clarity
    path('api/voice-dashboard/', views.voice_dashboard_api, name='voice_dashboard_api'),
    path('filter-expenses-api/', views.filter_expenses_api, name='filter_expenses_api'),
    path('profile/', views.profile_view, name='profile'),
    path('history/', views.history_view, name='history'), # New
    path('reports/', views.reports_view, name='reports'), # New
    path('settings/', views.settings_view, name='settings'), # New
    path('edit-expense/<int:pk>/', views.edit_expense, name='edit_expense'), # New
    path('delete-expense/<int:pk>/', views.delete_expense, name='delete_expense'), # New
]