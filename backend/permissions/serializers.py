
from rest_framework import serializers

from .models import PermissionTemplate, TemplateAssignment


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
