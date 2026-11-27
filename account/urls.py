from django.urls import path
from django.views.generic import TemplateView

from . import views


urlpatterns = [
    path("", views.IndexView.as_view(), name="index"),
    path("index/", views.IndexView.as_view(), name="index"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("signup/", views.SignupView.as_view(), name="signup"),
    path("otp_conformation_page/", views.OTPConfirmationView.as_view(), name="otp_conformation_page"),
    path("resend-otp/", views.ResendOTPView.as_view(), name="resend_otp"),
    path("exit-signup/", views.ExitOtpConformation.as_view(), name="exit_signup"),
    path("property/<int:pk>/", views.PropertyDetailView.as_view(), name="property_detail"),
    path("properties/<str:listing_type>/", views.PublicPropertyListView.as_view(), name="public_properties"),
    path("services/", views.ServiceView.as_view(), name="services"),
    path("about/", views.AboutView.as_view(), name="about"),
    path("privacy-policy/", TemplateView.as_view(template_name="privacy_policy.html"), name="privacy_policy"),
    path("terms-and-conditions/", TemplateView.as_view(template_name="terms_and_conditions.html"), name="terms_and_conditions"),
]