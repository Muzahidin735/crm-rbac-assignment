
from django.urls import path

from .views import (
    LeadListCreateView,
    LeadDetailView,
    LeadAssignmentView,
    LeadExportView,
)

urlpatterns = [
    path(
        "organizations/<int:organization_id>/leads/",
        LeadListCreateView.as_view(),
        name="lead-list-create",
    ),
    path(
        "organizations/<int:organization_id>/leads/export/",
        LeadExportView.as_view(),
        name="lead-export",
    ),
    path(
        "organizations/<int:organization_id>/leads/<int:pk>/",
        LeadDetailView.as_view(),
        name="lead-detail",
    ),
    path(
        "organizations/<int:organization_id>/leads/<int:pk>/assign/",
        LeadAssignmentView.as_view(),
        name="lead-assignment",
    ),
]
