
from django.shortcuts import get_object_or_404
from django.db.models.deletion import ProtectedError

from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from organizations.models import OrganizationMembership

from .models import PermissionTemplate
from .serializers import (
    PermissionTemplateSerializer,
    TemplateAssignmentCreateSerializer,
    TemplateAssignmentSerializer,
)


class TemplateInUseError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = (
        "This template cannot be deleted because it is assigned "
        "to one or more members."
    )
    default_code = "template_in_use"


def get_owner_organization(user, organization_id):
    membership = get_object_or_404(
        OrganizationMembership,
        organization_id=organization_id,
        user=user,
        is_owner=True,
    )

    return membership.organization


class OrganizationTemplateListCreateView(ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PermissionTemplateSerializer

    def get_organization(self):
        return get_owner_organization(
            self.request.user,
            self.kwargs["organization_id"],
        )

    def get_queryset(self):
        organization = self.get_organization()

        return PermissionTemplate.objects.filter(
            organization=organization
        ).prefetch_related("permissions")

    def perform_create(self, serializer):
        organization = self.get_organization()
        serializer.save(organization=organization)


class OrganizationTemplateDetailView(
    RetrieveUpdateDestroyAPIView
):
    permission_classes = [IsAuthenticated]
    serializer_class = PermissionTemplateSerializer

    def get_queryset(self):
        organization = get_owner_organization(
            self.request.user,
            self.kwargs["organization_id"],
        )

        return PermissionTemplate.objects.filter(
            organization=organization
        ).prefetch_related("permissions")

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise TemplateInUseError()


class MemberTemplateAssignmentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, organization_id, membership_id):

        owner_membership = OrganizationMembership.objects.filter(
            organization_id=organization_id,
            user=request.user,
            is_owner=True,
        ).first()

        if not owner_membership:
            return Response(
                {"detail": "Owner membership not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        membership = OrganizationMembership.objects.filter(
            id=membership_id,
            organization_id=organization_id,
            is_owner=False,
        ).first()

        if not membership:
            return Response(
                {"detail": "Target member membership not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TemplateAssignmentCreateSerializer(
            data=request.data,
            context={
                "organization": membership.organization,
            },
        )

        serializer.is_valid(raise_exception=True)

        assignment = serializer.save(membership=membership)

        response_serializer = TemplateAssignmentSerializer(
            assignment
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK,
        )
    