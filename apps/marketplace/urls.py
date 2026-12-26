from django.urls import path
from . import views

urlpatterns = [
    path('creators/', views.explore_creators, name='explore_creators'),
    path('saved/', views.saved_creators, name='saved_creators'),
    path('creators/<int:creator_id>/toggle-save/', views.toggle_save_creator, name='toggle_save_creator'),
    path('how-it-works/', views.how_it_works, name='how_it_works'),
    path('for-influencers/', views.for_influencers, name='for_influencers'),
    path('for-businesses/', views.for_businesses, name='for_businesses'),
    path('hyderabad/', views.hyderabad_marketplace, name='hyderabad_marketplace'),
    path('contact/', views.contact_page, name='contact_page'),
    path('help/', views.help_center, name='help_center'),
    path('terms/', views.legal_page, {'page_type': 'terms'}, name='terms_page'),
    path('privacy/', views.legal_page, {'page_type': 'privacy'}, name='privacy_page'),
    path('refund-policy/', views.legal_page, {'page_type': 'refund'}, name='refund_policy_page'),
]
