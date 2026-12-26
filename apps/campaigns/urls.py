from django.urls import path
from . import views

urlpatterns = [
    path('', views.campaign_marketplace, name='campaign_marketplace'),
    path('mine/', views.my_campaigns, name='my_campaigns'),
    path('create/', views.campaign_create, name='campaign_create'),
    path('<slug:slug>/', views.campaign_detail, name='campaign_detail'),
]
