
from django.urls import path

from .views import (
    OrganizationListCreateView,
    OrganizationMemberListCreateView,
)

urlpatterns = [
    path(
        "",
        OrganizationListCreateView.as_view(),
        name="organization-list-create",
    ),
    path(
        "<int:organization_id>/members/",
        OrganizationMemberListCreateView.as_view(),
        name="organization-members",
    ),
]
