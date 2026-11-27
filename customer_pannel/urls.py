from django.urls import path
from . import views

urlpatterns = [
    path('', views.CustomerHomeView.as_view(), name='customer_home'),
    path('dashboard/', views.CustomerDashboardView.as_view(), name='customer_dashboard'),
    path('properties/', views.CustomerPropertiesView.as_view(), name='customer_properties'),
    path('favorites/', views.CustomerFavoritesView.as_view(), name='customer_favorites'),
    path('favorites/<int:property_id>/toggle/', views.CustomerToggleFavoriteView.as_view(), name='customer_toggle_favorite'),
    path('inquiries/', views.CustomerInquiriesView.as_view(), name='customer_inquiries'),
    path('inquiries/<int:pk>/reply/', views.CustomerReplyInquiryView.as_view(), name='customer_reply_inquiry'),
    path('profile/', views.CustomerProfileView.as_view(), name='customer_profile'),
    path('settings/', views.CustomerSettingsView.as_view(), name='customer_settings'),
    path('payment_form/<int:pk>/', views.CustomerPaymentFormView.as_view(), name='payment_form'),
    path("payment_form/<int:pk>/",views.CustomerPaymentFormView.as_view(),name="payment_form"),
    path("esewa_payment/<int:pk>/",views.EsewaPaymentView.as_view(),name="esewa_payment"),
    path("esewa/success/",views.esewa_success,name="esewa_success"),
    path("esewa/failure/",views.esewa_failure,name="esewa_failure"),
    path("payment/success/<int:pk>/",views.payment_success,name="payment_success"),
    path("payment/failed/<int:pk>/",views.payment_failed,name="payment_failed"),
    path("khalti_payment/<int:pk>/",views.KhaltiPaymentView.as_view(),name="khalti_payment"),
    path("khalti/success/",views.khalti_success,name="khalti_success"),
    path("khalti/failure/",views.khalti_failure,name="khalti_failure"),
    path("payment_report/",views.payment_report,name="payment_report"),
]