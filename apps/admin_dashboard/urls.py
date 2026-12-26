from django.urls import path
from . import views

urlpatterns = [
    path('', views.marketplace_admin_overview, name='marketplace_admin_overview'),
    path('creators/', views.admin_creators_queue, name='marketplace_admin_creators'),
    path('creators/<int:pk>/<str:decision>/', views.admin_creator_verify_action, name='marketplace_admin_creator_verify'),
    path('businesses/', views.admin_businesses_queue, name='marketplace_admin_businesses'),
    path('businesses/<int:pk>/<str:decision>/', views.admin_business_verify_action, name='marketplace_admin_business_verify'),
    path('campaigns/', views.admin_campaigns_queue, name='marketplace_admin_campaigns'),
    path('campaigns/<int:pk>/<str:decision>/', views.admin_campaign_moderate, name='marketplace_admin_campaign_moderate'),
    path('disputes/', views.admin_disputes_queue, name='marketplace_admin_disputes'),
    path('disputes/<int:pk>/resolve/', views.admin_dispute_resolve, name='marketplace_admin_dispute_resolve'),
    path('plans/', views.admin_plans_view, name='marketplace_admin_plans'),
    path('plans/<int:pk>/update/', views.admin_plan_update, name='marketplace_admin_plan_update'),
]
