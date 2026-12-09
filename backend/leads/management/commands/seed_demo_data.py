
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from organizations.models import Organization, OrganizationMembership
from permissions.models import (
    PermissionTemplate,
    TemplatePermission,
    TemplateAssignment,
)
from leads.models import Lead


User = get_user_model()


class Command(BaseCommand):
    help = "Create reusable LeadZam demo data."

    def get_or_create_user(self, username, email, password):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"email": email},
        )

        if created:
            user.set_password(password)
            user.save()

        return user

    def get_or_create_template(self, organization, name, config):
        template, _ = PermissionTemplate.objects.update_or_create(
            organization=organization,
            name=name,
            defaults={
                "description": f"Demo {name} permission template.",
                "lead_visibility": config["visibility"],
            },
        )

        permissions = config["permissions"]

        # Remove permissions not included in this template definition.
        template.permissions.exclude(
            permission_key__in=permissions.keys()
        ).delete()

        for key, allowed in permissions.items():
            TemplatePermission.objects.update_or_create(
                template=template,
                permission_key=key,
                defaults={"allowed": allowed},
            )

        return template

    @transaction.atomic
    def handle(self, *args, **options):

        # 1. Create or reuse the organisation.
        organization, _ = Organization.objects.get_or_create(
            name="LeadZam Demo",
            defaults={"slug": "leadzam-demo"},
        )

        # 2. Reuse an existing owner or create a demo owner.
        owner_membership = OrganizationMembership.objects.filter(
            organization=organization,
            is_owner=True,
        ).select_related("user").first()

        if owner_membership:
            owner = owner_membership.user
        else:
            owner = self.get_or_create_user(
                "demo_owner",
                "owner@demo.leadzam.local",
                "DemoOwner@123",
            )

            OrganizationMembership.objects.get_or_create(
                user=owner,
                organization=organization,
                defaults={"is_owner": True},
            )

        # 3. Create or reuse regular demo users.
        manager = self.get_or_create_user(
            "demo_manager",
            "manager@demo.leadzam.local",
            "DemoManager@123",
        )

        viewer = self.get_or_create_user(
            "demo_viewer",
            "viewer@demo.leadzam.local",
            "DemoViewer@123",
        )

        for user in [manager, viewer]:
            membership, _ = OrganizationMembership.objects.get_or_create(
                user=user,
                organization=organization,
                defaults={"is_owner": False},
            )

            if membership.is_owner:
                raise ValueError(
                    f"{user.username} cannot be a regular demo member."
                )

        # 4. Define all three permission templates.
        template_configs = {
            "Sales Member": {
                "visibility": "assigned_only",
                "permissions": {
                    "view_leads": True,
                    "create_leads": True,
                    "edit_leads": False,
                    "delete_leads": False,
                    "export_leads": False,
                    "assign_leads": True,
                },
            },
            "Sales Manager": {
                "visibility": "all",
                "permissions": {
                    "view_leads": True,
                    "create_leads": True,
                    "edit_leads": True,
                    "delete_leads": True,
                    "export_leads": True,
                    "assign_leads": True,
                },
            },
            "Viewer": {
                "visibility": "all",
                "permissions": {
                    "view_leads": True,
                    "create_leads": False,
                    "edit_leads": False,
                    "delete_leads": False,
                    "export_leads": False,
                    "assign_leads": False,
                },
            },
        }

        template_objects = {}

        for name, config in template_configs.items():
            template_objects[name] = self.get_or_create_template(
                organization,
                name,
                config,
            )

        # 5. Reuse an existing Sales Member assignment if available.
        sales_template = template_objects["Sales Member"]

        existing_sales_assignment = (
            TemplateAssignment.objects.filter(
                membership__organization=organization,
                template=sales_template,
            )
            .select_related("membership__user")
            .first()
        )

        if existing_sales_assignment:
            sales_user = existing_sales_assignment.membership.user
        else:
            sales_user = self.get_or_create_user(
                "demo_sales",
                "sales@demo.leadzam.local",
                "DemoSales@123",
            )

            OrganizationMembership.objects.get_or_create(
                user=sales_user,
                organization=organization,
                defaults={"is_owner": False},
            )

        # 6. Assign templates to the demo members.
        assignments = {
            sales_user: sales_template,
            manager: template_objects["Sales Manager"],
            viewer: template_objects["Viewer"],
        }

        for user, template in assignments.items():
            membership = OrganizationMembership.objects.get(
                user=user,
                organization=organization,
                is_owner=False,
            )

            TemplateAssignment.objects.update_or_create(
                membership=membership,
                defaults={"template": template},
            )

        # 7. Create sample leads without duplicates.
        sample_leads = [
            ("Aarav", "Mehta", "aarav@example.com", manager),
            ("Priya", "Sharma", "priya@example.com", manager),
            ("Rohan", "Verma", "rohan@example.com", manager),
            ("Ananya", "Gupta", "ananya@example.com", viewer),
            ("Kabir", "Singh", "kabir@example.com", viewer),
            ("Isha", "Kapoor", "isha@example.com", viewer),
            ("Arjun", "Malhotra", "arjun@example.com", None),
            ("Neha", "Reddy", "neha@example.com", None),
        ]

        for first_name, last_name, email, assignee in sample_leads:
            Lead.objects.get_or_create(
                organization=organization,
                email=email,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "company": "Demo Company",
                    "status": "new",
                    "assigned_to": assignee,
                    "created_by": owner,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                "LeadZam demo data created or verified successfully."
            )
        )
