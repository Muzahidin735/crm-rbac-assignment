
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
            self.permissions[permission_key] = TemplatePermission.objects.create(
                template=self.template,
                permission_key=permission_key,
                allowed=True,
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

        # API URLs
        self.list_url = reverse(
            "lead-list-create",
            kwargs={"organization_id": self.organization.id},
        )

        self.export_url = reverse(
            "lead-export",
            kwargs={"organization_id": self.organization.id},
        )

        self.detail_url = reverse(
            "lead-detail",
            kwargs={
                "organization_id": self.organization.id,
                "pk": self.member_lead.id,
            },
        )

        self.assignment_url = reverse(
            "lead-assignment",
            kwargs={
                "organization_id": self.organization.id,
                "pk": self.member_lead.id,
            },
        )

    def authenticate_as(self, user):
        self.client.force_authenticate(user=user)

    # -------------------------
    # Visibility tests
    # -------------------------

    def test_member_sees_only_assigned_leads(self):
        self.authenticate_as(self.member)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        returned_ids = [lead["id"] for lead in response.data]

        self.assertIn(self.member_lead.id, returned_ids)
        self.assertNotIn(self.owner_lead.id, returned_ids)
        self.assertNotIn(self.other_org_lead.id, returned_ids)

    def test_owner_sees_all_organization_leads(self):
        self.authenticate_as(self.owner)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        returned_ids = [lead["id"] for lead in response.data]

        self.assertIn(self.member_lead.id, returned_ids)
        self.assertIn(self.owner_lead.id, returned_ids)
        self.assertNotIn(self.other_org_lead.id, returned_ids)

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

    # -------------------------
    # Create tests
    # -------------------------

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

        created_lead = Lead.objects.get(id=response.data["id"])

        self.assertEqual(created_lead.created_by, self.member)
        self.assertEqual(created_lead.organization, self.organization)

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

    # -------------------------
    # Edit tests
    # -------------------------

    def test_member_can_edit_lead_with_permission(self):
        self.authenticate_as(self.member)

        response = self.client.patch(
            self.detail_url,
            {"first_name": "Updated"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.member_lead.refresh_from_db()
        self.assertEqual(self.member_lead.first_name, "Updated")

    def test_member_cannot_edit_lead_without_permission(self):
        self.permissions["edit_leads"].allowed = False
        self.permissions["edit_leads"].save()

        self.authenticate_as(self.member)

        response = self.client.patch(
            self.detail_url,
            {"first_name": "Unauthorized Update"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.member_lead.refresh_from_db()
        self.assertEqual(self.member_lead.first_name, "Member")

    # -------------------------
    # Delete tests
    # -------------------------

    def test_member_can_delete_lead_with_permission(self):
        self.authenticate_as(self.member)

        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Lead.objects.filter(id=self.member_lead.id).exists()
        )

    def test_member_cannot_delete_lead_without_permission(self):
        self.permissions["delete_leads"].allowed = False
        self.permissions["delete_leads"].save()

        self.authenticate_as(self.member)

        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertTrue(
            Lead.objects.filter(id=self.member_lead.id).exists()
        )

    
    def test_member_can_edit_without_view_permission(self):
        self.permissions["view_leads"].allowed = False
        self.permissions["view_leads"].save()

        self.authenticate_as(self.member)

        response = self.client.patch(
            self.detail_url,
            {"first_name": "Edited Without View"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.member_lead.refresh_from_db()
        self.assertEqual(
            self.member_lead.first_name,
            "Edited Without View",
        )


    def test_member_can_delete_without_view_permission(self):
        self.permissions["view_leads"].allowed = False
        self.permissions["view_leads"].save()

        self.authenticate_as(self.member)

        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Lead.objects.filter(id=self.member_lead.id).exists()
        )


    # -------------------------
    # Assignment tests
    # -------------------------

    def test_member_can_assign_lead_with_permission(self):
        self.authenticate_as(self.member)

        response = self.client.post(
            self.assignment_url,
            {"membership_id": self.owner_membership.id},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.member_lead.refresh_from_db()
        self.assertEqual(self.member_lead.assigned_to, self.owner)

    def test_member_cannot_assign_lead_without_permission(self):
        self.permissions["assign_leads"].allowed = False
        self.permissions["assign_leads"].save()

        self.authenticate_as(self.member)

        response = self.client.post(
            self.assignment_url,
            {"membership_id": self.owner_membership.id},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.member_lead.refresh_from_db()
        self.assertEqual(self.member_lead.assigned_to, self.member)

    def test_member_cannot_assign_lead_to_another_organization_member(self):
        self.authenticate_as(self.member)

        response = self.client.post(
            self.assignment_url,
            {"membership_id": self.other_membership.id},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.member_lead.refresh_from_db()
        self.assertEqual(self.member_lead.assigned_to, self.member)

    # -------------------------
    # CSV export tests
    # -------------------------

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

    # -------------------------
    # Immediate permission update
    # -------------------------

    def test_permission_changes_take_effect_without_reauthentication(self):
        self.authenticate_as(self.member)

        # Initially, the member can view leads.
        first_response = self.client.get(self.list_url)

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )

        # Owner changes the template permission in the database.
        self.permissions["view_leads"].allowed = False
        self.permissions["view_leads"].save()

        # Same authenticated client makes another request.
        second_response = self.client.get(self.list_url)

        self.assertEqual(
            second_response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
