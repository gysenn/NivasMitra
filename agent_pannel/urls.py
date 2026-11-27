from django.urls import path
from . import views

urlpatterns = [
    path('', views.AgentDashboardView.as_view(), name='agent_dashboard'),
    path('properties/', views.AgentPropertiesView.as_view(), name='agent_properties'),
    path('sales-rentals/', views.AgentSalesRentalsView.as_view(), name='agent_sales_rentals'),
    path('properties/add/', views.AgentAddPropertyView.as_view(), name='agent_add_property'),
    path('properties/<int:pk>/edit/', views.AgentEditPropertyView.as_view(), name='agent_edit_property'),
    path('properties/<int:pk>/delete/', views.AgentDeletePropertyView.as_view(), name='agent_delete_property'),
    path('inquiries/', views.AgentInquiriesView.as_view(), name='agent_inquiries'),
    path('inquiries/<int:pk>/status/<str:status>/', views.AgentUpdateInquiryStatusView.as_view(), name='agent_update_inquiry_status'),
    path('inquiries/<int:pk>/reply/', views.AgentReplyInquiryView.as_view(), name='agent_reply_inquiry'),
    path('notifications/', views.AgentNotificationView.as_view(), name='agent_notification'),
    path('notifications/read-all/', views.AgentMarkAllReadView.as_view(), name='agent_mark_all_read'),
    path('notifications/<int:pk>/delete/', views.AgentDeleteNotificationView.as_view(), name='agent_delete_notification'),
    path('profile/', views.AgentProfileView.as_view(), name='agent_profile'),
    path('settings/', views.AgentSettingsView.as_view(), name='agent_settings'),
]
