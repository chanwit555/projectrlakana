from django.urls import path
from . import views

urlpatterns = [
    path('qr/<str:amount>/', views.payment_qr, name='payment_qr'),
    path('promptpay_png/', views.promptpay_png, name='promptpay_png'),
    path('promptpay_payload/', views.promptpay_payload, name='promptpay_payload'),
]
