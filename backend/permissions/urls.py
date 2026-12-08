
from django.urls import path

from .views import (
    OrganizationTemplateListCreateView,
    OrganizationTemplateDetailView,
    MemberTemplateAssignmentView,
)

urlpatterns = [
    path(
        "<int:organization_id>/templates/",
        OrganizationTemplateListCreateView.as_view(),
        name="organization-template-list-create",
    ),
    path(
        "<int:organization_id>/templates/<int:pk>/",
        OrganizationTemplateDetailView.as_view(),
        name="organization-template-detail",
    ),
    path(
        "<int:organization_id>/members/<int:membership_id>/template/",
        MemberTemplateAssignmentView.as_view(),
        name="member-template-assignment",
    ),
]
