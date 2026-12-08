
from django.urls import path

from .views import MemberTemplateAssignmentView

urlpatterns = [
    path(
        "<int:organization_id>/members/<int:membership_id>/template/",
        MemberTemplateAssignmentView.as_view(),
        name="member-template-assignment",
    ),
]
