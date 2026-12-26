from django.urls import path
from . import api_views

urlpatterns = [
    path('', api_views.CollaborationListCreateAPIView.as_view(), name='api_collaborations_list_create'),
    path('<int:pk>/', api_views.CollaborationDetailAPIView.as_view(), name='api_collaboration_detail'),
    path('<int:pk>/submit/', api_views.DeliverableSubmitAPIView.as_view(), name='api_collaboration_submit'),
    path('<int:pk>/review/', api_views.DeliverableReviewAPIView.as_view(), name='api_collaboration_review'),
    path('<int:pk>/dispute/', api_views.RaiseDisputeAPIView.as_view(), name='api_collaboration_dispute'),
    path('<int:pk>/<str:action>/', api_views.CollaborationActionAPIView.as_view(), name='api_collaboration_action'),
]
