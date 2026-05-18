from django.urls import path, include
from auth_app import views as auth_views
from auth_app import utils

urlpatterns = [
    # Authentication URLs
    path('', auth_views.landing, name='landing'),
    path('login/', auth_views.login_page, name='login'),
    path('logout/', auth_views.logout, name='logout'),
    path('forgot-password/', auth_views.forgot_password, name='forgot-password'),
    path('reset-password/<str:token>/', auth_views.reset_password, name='reset-password'),
    path('verify-email/<str:token>/', auth_views.verify_email, name='verify_email'),
    path('signup/', auth_views.signup_page, name='signup_page'),  # Optional if signup is enabled

    path('chatbot/', auth_views.chatbot, name='chatbot'),
    path('iKonwLGRC Laguna/', auth_views.landing, name='landing'),
    path('chatbot-api', auth_views.chatbot_api, name='chatbot_api'),

    # Common utility routes
    path('get-device-info/', utils.get_device_info, name='get-device-info'),
    path('save-location/', utils.save_location, name='save-location'),

    # Include role-based URLs (e.g., from admin_app, user_app, etc.)
    path('admin_home/', include('admin_app.urls')),      # Admin role
    path('staff/', include('staff_app.urls')),        # User role
    # path('partner/', include('partner_app.urls')),      # Nurse role
    # path('stakeholder/', include('stakeholder_app.urls')),  # Dentist role
    # path('user/', include('user_app.urls')),  # Optional: Partner role
]
