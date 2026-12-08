
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils.text import slugify
from rest_framework import serializers

from .models import Organization, OrganizationMembership

User = get_user_model()


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ("id", "name", "slug", "created_at")
        read_only_fields = ("id", "slug", "created_at")

    @transaction.atomic
    def create(self, validated_data):
        owner = validated_data.pop("owner")

        base_slug = slugify(validated_data["name"]) or "organization"
        slug = base_slug
        counter = 2

        while Organization.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1

        organization = Organization.objects.create(
            **validated_data,
            slug=slug,
        )

        OrganizationMembership.objects.create(
            user=owner,
            organization=organization,
            is_owner=True,
        )

        return organization


class AddOrganizationMemberSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)

    def validate_username(self, value):
        try:
            user = User.objects.get(username=value)
        except User.DoesNotExist:
            raise serializers.ValidationError(
                "No user exists with this username."
            )

        if OrganizationMembership.objects.filter(
            user=user,
            organization=self.context["organization"],
        ).exists():
            raise serializers.ValidationError(
                "This user is already a member of this organization."
            )

        return user

    def create(self, validated_data):
        return OrganizationMembership.objects.create(
            user=validated_data["username"],
            organization=self.context["organization"],
            is_owner=False,
        )


class OrganizationMembershipSerializer(serializers.ModelSerializer):
    username = serializers.CharField(
        source="user.username",
        read_only=True,
    )

    class Meta:
        model = OrganizationMembership
        fields = (
            "id",
            "username",
            "organization",
            "is_owner",
            "joined_at",
        )
        read_only_fields = fields
