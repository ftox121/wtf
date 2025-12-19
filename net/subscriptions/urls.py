from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('analytics/', views.analytics, name='analytics'),
    path('add/', views.add_subscription, name='add_subscription'),
    path('edit/<int:pk>/', views.edit_subscription, name='edit_subscription'),
    path('delete/<int:pk>/', views.delete_subscription, name='delete_subscription'),
    path('register/', views.register, name='register'),
    path('logout/', views.logout_view, name='logout'),
]