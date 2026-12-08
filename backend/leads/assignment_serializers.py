from rest_framework import serializers

from organizations.models import OrganizationMembership


class LeadAssignmentSerializer(serializers.Serializer):
    membership_id = serializers.IntegerField()

    def validate_membership_id(self, value):
        organization = self.context["organization"]

        try:
            return OrganizationMembership.objects.get(
                id=value,
                organization=organization,
            )
        except OrganizationMembership.DoesNotExist:
            raise serializers.ValidationError(
                "This membership does not exist in this organization."
            )