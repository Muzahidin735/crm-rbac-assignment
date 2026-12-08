
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from organizations.models import OrganizationMembership

from .serializers import (
    TemplateAssignmentCreateSerializer,
    TemplateAssignmentSerializer,
)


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

        response_serializer = TemplateAssignmentSerializer(assignment)

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK,
        )
