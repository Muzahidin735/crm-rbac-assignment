from django.db import models

# Create your models here.
from organizations.models import Organization


class PermissionTemplate(models.Model):
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="permission_templates"
    )

    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "name"],
                name="unique_template_name_per_organization"
            )
        ]

    VISIBILITY_CHOICES = [
        ("assigned_only", "Assigned Leads Only"),
        ("all", "All Organization Leads"),
    ]

    lead_visibility = models.CharField(
        max_length=20,
        choices=VISIBILITY_CHOICES,
        default="assigned_only",
    )
    def __str__(self):
        return f"{self.name} - {self.organization.name}"


class TemplatePermission(models.Model):
    template = models.ForeignKey(
        PermissionTemplate,
        on_delete=models.CASCADE,
        related_name="permissions"
    )

    permission_key = models.CharField(max_length=100)
    allowed = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["template", "permission_key"],
                name="unique_permission_per_template"
            )
        ]

    def __str__(self):
        return f"{self.template.name} - {self.permission_key}"


from organizations.models import OrganizationMembership


class TemplateAssignment(models.Model):
    membership = models.OneToOneField(
        OrganizationMembership,
        on_delete=models.CASCADE,
        related_name="template_assignment",
    )

    template = models.ForeignKey(
        PermissionTemplate,
        on_delete=models.PROTECT,
        related_name="assignments",
    )

    assigned_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.membership.user.username} - "
            f"{self.template.name}"
        )