from django.contrib import admin

# Register your models here.
from .models import Organization, OrganizationMembership


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at")
    search_fields = ("name", "slug")
    readonly_fields = ("created_at", "updated_at")


@admin.register(OrganizationMembership)
class OrganizationMembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "organization", "is_owner", "joined_at")
    list_filter = ("is_owner", "organization")
    search_fields = ("user__username", "organization__name")
    readonly_fields = ("joined_at",)
