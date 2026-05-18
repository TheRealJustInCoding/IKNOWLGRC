from django.urls import path
from admin_app import views

urlpatterns = [
    path('<str:token>/', views.admin_home, name='admin_home'),  # ← Put this last
    path('add/staff/<str:token>/', views.add_staff, name='add_staff'),
    path('verify-email/<str:token>/', views.verify_email, name='verify_email'),
    path('file_upload/<str:token>/', views.upload_document, name='upload_document'),
    path('documents/<str:token>/', views.document_list, name='document_list'),
    path("events/list/", views.events_list, name="events_list"),
    path("events/add/", views.add_event, name="add_event"),
    path("events/<int:event_id>/edit/", views.edit_event, name="edit_event"),
    path("events/<int:event_id>/archive/", views.archive_event, name="archive_event"),
    path("events/<int:event_id>/details/", views.event_detail, name="event_detail"),
    # Add more admin-specific routes here as needed
]
