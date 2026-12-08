
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Organization, OrganizationMembership
from .serializers import (
    OrganizationSerializer,
    AddOrganizationMemberSerializer,
    OrganizationMembershipSerializer,
)


class OrganizationListCreateView(ListCreateAPIView):
    serializer_class = OrganizationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Organization.objects.filter(
            memberships__user=self.request.user
        ).distinct()

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class OrganizationMemberListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get_organization(self, organization_id):
        return get_object_or_404(
            Organization,
            id=organization_id,
            memberships__user=self.request.user,
            memberships__is_owner=True,
        )

    def get(self, request, organization_id):
        organization = self.get_organization(organization_id)

        memberships = OrganizationMembership.objects.filter(
            organization=organization
        ).select_related("user")

        serializer = OrganizationMembershipSerializer(
            memberships,
            many=True,
        )

        return Response(serializer.data)

    def post(self, request, organization_id):
        organization = self.get_organization(organization_id)

        serializer = AddOrganizationMemberSerializer(
            data=request.data,
            context={"organization": organization},
        )

        serializer.is_valid(raise_exception=True)
        membership = serializer.save()

        response_serializer = OrganizationMembershipSerializer(
            membership
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )
