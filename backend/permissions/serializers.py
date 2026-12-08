
from django.db import transaction
from rest_framework import serializers

from .models import (
    PermissionTemplate,
    TemplatePermission,
    TemplateAssignment,
)


PERMISSION_KEYS = [
    "view_leads",
    "create_leads",
    "edit_leads",
    "delete_leads",
    "export_leads",
    "assign_leads",
]


class TemplatePermissionSerializer(serializers.ModelSerializer):
    permission_key = serializers.ChoiceField(
        choices=PERMISSION_KEYS
    )

    class Meta:
        model = TemplatePermission
        fields = ("id", "permission_key", "allowed")
        read_only_fields = ("id",)


class PermissionTemplateSerializer(serializers.ModelSerializer):
    permissions = TemplatePermissionSerializer(many=True)

    class Meta:
        model = PermissionTemplate
        fields = (
            "id",
            "name",
            "description",
            "lead_visibility",
            "permissions",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_permissions(self, value):
        keys = [item["permission_key"] for item in value]

        if len(keys) != len(set(keys)):
            raise serializers.ValidationError(
                "Duplicate permission keys are not allowed."
            )

        return value

    @transaction.atomic
    def create(self, validated_data):
        permissions_data = validated_data.pop("permissions")

        template = PermissionTemplate.objects.create(
            **validated_data
        )

        TemplatePermission.objects.bulk_create([
            TemplatePermission(
                template=template,
                **permission_data,
            )
            for permission_data in permissions_data
        ])

        return template

    @transaction.atomic
    def update(self, instance, validated_data):
        permissions_data = validated_data.pop(
            "permissions",
            None,
        )

        for attribute, value in validated_data.items():
            setattr(instance, attribute, value)

        instance.save()

        if permissions_data is not None:
            instance.permissions.all().delete()

            TemplatePermission.objects.bulk_create([
                TemplatePermission(
                    template=instance,
                    **permission_data,
                )
                for permission_data in permissions_data
            ])

        return instance


class TemplateAssignmentCreateSerializer(serializers.Serializer):
    template_id = serializers.IntegerField()

    def validate_template_id(self, value):
        organization = self.context["organization"]

        try:
            return PermissionTemplate.objects.get(
                id=value,
                organization=organization,
            )
        except PermissionTemplate.DoesNotExist:
            raise serializers.ValidationError(
                "This permission template does not exist "
                "in this organization."
            )

    def create(self, validated_data):
        membership = validated_data["membership"]
        template = validated_data["template_id"]

        assignment, _ = TemplateAssignment.objects.update_or_create(
            membership=membership,
            defaults={"template": template},
        )

        return assignment


class TemplateAssignmentSerializer(serializers.ModelSerializer):
    username = serializers.CharField(
        source="membership.user.username",
        read_only=True,
    )
    template_name = serializers.CharField(
        source="template.name",
        read_only=True,
    )

    class Meta:
        model = TemplateAssignment
        fields = (
            "id",
            "username",
            "template",
            "template_name",
            "assigned_at",
        )
        read_only_fields = fields
