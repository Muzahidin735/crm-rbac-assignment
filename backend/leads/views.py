from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import PermissionDenied

from .assignment_serializers import LeadAssignmentSerializer

# Create your views here.

from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from organizations.models import OrganizationMembership
from permissions.services import has_permission

from .models import Lead
from .serializers import LeadSerializer
from .services import get_visible_leads
from django.http import HttpResponse

from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
import csv

from organizations.models import OrganizationMembership


def get_user_membership(user, organization_id):
    return get_object_or_404(
        OrganizationMembership.objects.select_related("organization"),
        organization_id=organization_id,
        user=user,
    )
class LeadListCreateView(generics.ListCreateAPIView):
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]

    def get_membership(self):
        return get_object_or_404(
            OrganizationMembership.objects.select_related(
                "organization"
            ),
            organization_id=self.kwargs["organization_id"],
            user=self.request.user,
        )

    def get_queryset(self):
        membership = self.get_membership()

        if not has_permission(membership, "view_leads"):
            raise PermissionDenied(
                "You do not have permission to view leads."
            )

        queryset = get_visible_leads(membership)

        search = self.request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
                | Q(phone__icontains=search)
                | Q(company__icontains=search)
            )

        return queryset.select_related(
            "assigned_to",
            "created_by",
        )

    def perform_create(self, serializer):
        membership = self.get_membership()

        if not has_permission(membership, "create_leads"):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied(
                "You do not have permission to create leads."
            )

        serializer.save(
            organization=membership.organization,
            created_by=self.request.user,
        )



class LeadDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]

    def get_membership(self):
        return get_user_membership(
            self.request.user,
            self.kwargs["organization_id"],
        )

    def get_queryset(self):
        membership = self.get_membership()

        # Always enforce organization and record visibility.
        return get_visible_leads(membership).select_related(
            "assigned_to",
            "created_by",
        )

    def retrieve(self, request, *args, **kwargs):
        membership = self.get_membership()

        if not has_permission(membership, "view_leads"):
            raise PermissionDenied(
                "You do not have permission to view leads."
            )

        return super().retrieve(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        membership = self.get_membership()

        if not has_permission(membership, "edit_leads"):
            raise PermissionDenied(
                "You do not have permission to edit leads."
            )

        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        membership = self.get_membership()

        if not has_permission(membership, "edit_leads"):
            raise PermissionDenied(
                "You do not have permission to edit leads."
            )

        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        membership = self.get_membership()

        if not has_permission(membership, "delete_leads"):
            raise PermissionDenied(
                "You do not have permission to delete leads."
            )

        return super().destroy(request, *args, **kwargs)


class LeadAssignmentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, organization_id, pk):
        membership = get_object_or_404(
            OrganizationMembership.objects.select_related("organization"),
            organization_id=organization_id,
            user=request.user,
        )

        if not has_permission(membership, "assign_leads"):
            raise PermissionDenied(
                "You do not have permission to assign leads."
            )

        lead = get_object_or_404(
            get_visible_leads(membership),
            id=pk,
        )

        serializer = LeadAssignmentSerializer(
            data=request.data,
            context={"organization": membership.organization},
        )
        serializer.is_valid(raise_exception=True)

        target_membership = serializer.validated_data["membership_id"]

        lead.assigned_to = target_membership.user
        lead.save(update_fields=["assigned_to", "updated_at"])

        return Response(
            LeadSerializer(lead).data,
            status=status.HTTP_200_OK,
        )



class LeadExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, organization_id):
        membership = get_user_membership(
            request.user,
            organization_id,
        )

        if not has_permission(membership, "export_leads"):
            raise PermissionDenied(
                "You do not have permission to export leads."
            )

        leads = get_visible_leads(membership).select_related(
            "assigned_to",
            "created_by",
        )

        search = request.query_params.get("search")

        if search:
            leads = leads.filter(
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
                | Q(phone__icontains=search)
                | Q(company__icontains=search)
            )

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = (
            'attachment; filename="leads.csv"'
        )

        writer = csv.writer(response)

        writer.writerow([
            "ID", "First Name", "Last Name", "Email",
            "Phone", "Company", "Status", "Assigned To",
            "Created By", "Created At",
        ])

        def safe_cell(value):
            value = "" if value is None else str(value)

            if value.startswith(("=", "+", "-", "@", "\t", "\r")):
                return "'" + value

            return value

        for lead in leads:
            writer.writerow([
                safe_cell(lead.id),
                safe_cell(lead.first_name),
                safe_cell(lead.last_name),
                safe_cell(lead.email),
                safe_cell(lead.phone),
                safe_cell(lead.company),
                safe_cell(lead.status),
                safe_cell(
                    lead.assigned_to.username
                    if lead.assigned_to else ""
                ),
                safe_cell(
                    lead.created_by.username
                    if lead.created_by else ""
                ),
                safe_cell(lead.created_at),
            ])

        return response
