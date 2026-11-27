from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def get_user_role(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser or user.is_staff:
        return "admin"
    if hasattr(user, "profile"):
        return user.profile.account_type
    return None


def role_redirect(user, request=None):
    role = get_user_role(user)
    if role == "admin":
        return redirect("admin_dashboard")
    elif role == "agent":
        return redirect("agent_dashboard")
    elif role == "customer":
        from .models import UserProfile

        profile, _ = UserProfile.objects.get_or_create(user=user)
        if not all([
            profile.preferred_location,
            profile.preferred_property_type,
            profile.preferred_purpose,
            profile.preferred_max_price,
        ]):
            if request is not None:
                messages.warning(
                    request,
                    "Complete your property preferences to improve recommendations."
                )
        return redirect("customer_home")
    return redirect("login")


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        role = get_user_role(request.user)
        if role != "admin":
            return role_redirect(request.user, request)
        return view_func(request, *args, **kwargs)
    return wrapper


def agent_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        role = get_user_role(request.user)
        if role != "agent":
            return role_redirect(request.user, request)
        return view_func(request, *args, **kwargs)
    return wrapper


def customer_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        role = get_user_role(request.user)
        if role != "customer":
            return role_redirect(request.user, request)
        return view_func(request, *args, **kwargs)
    return wrapper
