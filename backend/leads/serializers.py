
from rest_framework import serializers

from .models import Lead


class LeadSerializer(serializers.ModelSerializer):
    assigned_to_username = serializers.CharField(
        source="assigned_to.username",
        read_only=True,
    )

    created_by_username = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    class Meta:
        model = Lead
        fields = (
            "id",
            "first_name",
            "last_name",
            "email",
            "phone",
            "company",
            "status",
            "assigned_to",
            "assigned_to_username",
            "created_by_username",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "assigned_to",
            "assigned_to_username",
            "created_by_username",
            "created_at",
            "updated_at",
        )
