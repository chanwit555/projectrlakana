from django.urls import path
from . import views

urlpatterns = [
    path('webhook/', views.webhook, name='line_webhook'),
    path('subscribers/', views.subscribers, name='line_subscribers'),
    path('notifications/pending/', views.pending_notifications, name='line_notifications_pending'),
    path('users/', views.sync_user, name='line_sync_user'),
    path('users/<str:line_id>/', views.update_user, name='line_update_user'),
    path('notifications/<int:pk>/mark_sent/', views.mark_notification_sent, name='line_mark_sent'),
]
