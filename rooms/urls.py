from django.urls import path
from . import views
from .views_owner_email import owner_email_edit

urlpatterns = [
    path('', views.room_list, name='room_list'),
    path('detail/<int:room_id>/', views.room_detail, name='room_detail'),
    path('book/<int:room_id>/', views.book_room, name='book_room'),
    path('add/', views.add_room, name='add_room'),
    path('edit/<int:room_id>/', views.edit_room, name='edit_room'),
    path('delete/<int:room_id>/', views.delete_room, name='delete_room'),
    path('moveout/<int:room_id>/', views.request_move_out, name='request_move_out'),
    path('start-payment/<int:room_id>/', views.start_payment_for_room, name='start_payment_for_room'),
    path('confirm-booking/<int:booking_id>/', views.confirm_booking, name='confirm_booking'),
    path('upload-proof/<int:booking_id>/', views.upload_payment_proof, name='upload_payment_proof'),
    path('waiting-for-payment/<int:booking_id>/', views.waiting_for_payment, name='waiting_for_payment'),
    path('owner-confirm/<int:booking_id>/', views.owner_confirm_booking, name='owner_confirm_booking'),
    path('owner-decline/<int:booking_id>/', views.owner_decline_booking, name='owner_decline_booking'),
    path('owner-payments/', views.owner_payments, name='owner_payments'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('owner/moveouts/', views.owner_moveouts, name='owner_moveouts'),
    path('owner/notifications/', views.owner_notifications, name='owner_notifications'),
    path('notifications/mark-read/<int:notif_id>/', views.notification_mark_read, name='notification_mark_read'),
    path('notifications/', views.notifications_list, name='notifications'),
    path('notifications/delete-selected/', views.notifications_delete_selected, name='notifications_delete_selected'),
    path('weather/', views.weather_view, name='weather'),
    path('owner/notifications/create/', views.owner_notification_create, name='owner_notification_create'),
    path('owner/notifications/<int:notif_id>/edit/', views.owner_notification_edit, name='owner_notification_edit'),
    path('owner/notifications/<int:notif_id>/delete/', views.owner_notification_delete, name='owner_notification_delete'),
    path('owner/email/edit/', owner_email_edit, name='owner_email_edit'),
]
