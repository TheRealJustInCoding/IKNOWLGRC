from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from functools import wraps  # Needed for decorator
from admin_app.models import Staff


# Create your views here.
def role_required(allowed_roles=[]):
    """
    Decorator to restrict access based on user roles.

    Usage:
        @role_required(['admin'])
        @role_required(['user', 'admin'])
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required  # Ensures only logged-in users can proceed
        def wrapper(request, *args, **kwargs):
            if request.user.is_superuser:  # Allow Django superusers
                return view_func(request, *args, **kwargs)


            user_role = request.session.get('user_role', None)  # Get role from session

            if user_role in allowed_roles:
                return view_func(request, *args, **kwargs)

            messages.error(request, "You are not authorized to access this page.")
            return redirect('/login')  # Or redirect to a custom unauthorized page

        return wrapper
    return decorator


@login_required
@role_required(['staff'])
def staff_home(request, token):
    try:
        staff_data = Staff.objects.get(user_account=request.user)
    except Staff.DoesNotExist:
        print(f"Your role: {request.session.get('user_role')} User: {request.user.email}")
        messages.error(request, "Staff profile not found.")
        return render(request, "unauthorized.html")

    context = {
        "title": "Staff Dashboard",
        "user": request.user,
        "staff_data": staff_data,
        "token": token,
    }
    return render(request, "home_staff.html", context)