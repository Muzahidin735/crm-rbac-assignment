from django.test import TestCase

# Create your tests here.

from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from organizations.models import Organization, OrganizationMembership
from permissions.models import (
    PermissionTemplate,
    TemplatePermission,
    TemplateAssignment,
)

from .models import Lead


User = get_user_model()


class LeadAPITests(APITestCase):

    def setUp(self):
        # Create users
        self.owner = User.objects.create_user(
            username="owner",
            password="testpassword123",
        )

        self.member = User.objects.create_user(
            username="member",
            password="testpassword123",
        )

        self.other_user = User.objects.create_user(
            username="other",
            password="testpassword123",
        )

        # Create two organizations
        self.organization = Organization.objects.create(
            name="Test Organization",
            slug="test-organization",
        )

        self.other_organization = Organization.objects.create(
            name="Other Organization",
            slug="other-organization",
        )

        # Create memberships
        self.owner_membership = OrganizationMembership.objects.create(
            user=self.owner,
            organization=self.organization,
            is_owner=True,
        )

        self.member_membership = OrganizationMembership.objects.create(
            user=self.member,
            organization=self.organization,
            is_owner=False,
        )

        self.other_membership = OrganizationMembership.objects.create(
            user=self.other_user,
            organization=self.other_organization,
            is_owner=True,
        )

        # Create permission template
        self.template = PermissionTemplate.objects.create(
            organization=self.organization,
            name="Test Member",
            lead_visibility="assigned_only",
        )

        self.permissions = {}

        for permission_key in [
            "view_leads",
            "create_leads",
            "edit_leads",
            "delete_leads",
            "export_leads",
            "assign_leads",
        ]:
            self.permissions[permission_key] = (
                TemplatePermission.objects.create(
                    template=self.template,
                    permission_key=permission_key,
                    allowed=True,
                )
            )

        TemplateAssignment.objects.create(
            membership=self.member_membership,
            template=self.template,
        )

        # Create leads
        self.member_lead = Lead.objects.create(
            organization=self.organization,
            assigned_to=self.member,
            created_by=self.owner,
            first_name="Member",
            last_name="Lead",
        )

        self.owner_lead = Lead.objects.create(
            organization=self.organization,
            assigned_to=self.owner,
            created_by=self.owner,
            first_name="Owner",
            last_name="Lead",
        )

        self.other_org_lead = Lead.objects.create(
            organization=self.other_organization,
            assigned_to=self.other_user,
            created_by=self.other_user,
            first_name="Other",
            last_name="Organization Lead",
        )

        self.list_url = reverse(
            "lead-list-create",
            kwargs={"organization_id": self.organization.id},
        )

        self.export_url = reverse(
            "lead-export",
            kwargs={"organization_id": self.organization.id},
        )

    def authenticate_as(self, user):
        self.client.force_authenticate(user=user)

    def test_member_sees_only_assigned_leads(self):
        self.authenticate_as(self.member)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        returned_ids = [
            lead["id"] for lead in response.data
        ]

        self.assertIn(self.member_lead.id, returned_ids)
        self.assertNotIn(self.owner_lead.id, returned_ids)
        self.assertNotIn(self.other_org_lead.id, returned_ids)

    def test_owner_sees_all_organization_leads(self):
        self.authenticate_as(self.owner)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        returned_ids = [
            lead["id"] for lead in response.data
        ]

        self.assertIn(self.member_lead.id, returned_ids)
        self.assertIn(self.owner_lead.id, returned_ids)
        self.assertNotIn(self.other_org_lead.id, returned_ids)

    def test_member_can_create_lead_with_permission(self):
        self.authenticate_as(self.member)

        response = self.client.post(
            self.list_url,
            {
                "first_name": "New",
                "last_name": "Customer",
                "email": "new@example.com",
                "status": "new",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            Lead.objects.get(id=response.data["id"]).created_by,
            self.member,
        )

        self.assertEqual(
            Lead.objects.get(id=response.data["id"]).organization,
            self.organization,
        )

    def test_member_cannot_create_lead_without_permission(self):
        self.permissions["create_leads"].allowed = False
        self.permissions["create_leads"].save()

        self.authenticate_as(self.member)

        response = self.client.post(
            self.list_url,
            {
                "first_name": "Blocked",
                "last_name": "Customer",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_member_cannot_access_another_organizations_lead(self):
        self.authenticate_as(self.member)

        detail_url = reverse(
            "lead-detail",
            kwargs={
                "organization_id": self.organization.id,
                "pk": self.other_org_lead.id,
            },
        )

        response = self.client.get(detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_export_respects_record_visibility(self):
        self.authenticate_as(self.member)

        response = self.client.get(self.export_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "text/csv")

        csv_content = response.content.decode()

        self.assertIn("Member", csv_content)
        self.assertNotIn("Owner", csv_content)
        self.assertNotIn("Other Organization", csv_content)

    def test_member_cannot_export_without_permission(self):
        self.permissions["export_leads"].allowed = False
        self.permissions["export_leads"].save()

        self.authenticate_as(self.member)

        response = self.client.get(self.export_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
