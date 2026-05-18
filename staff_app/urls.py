from django.urls import path
from staff_app import views

urlpatterns = [
    path('<str:token>/', views.staff_home, name='staff_home'),
    # Add more admin-specific routes here as needed
]
