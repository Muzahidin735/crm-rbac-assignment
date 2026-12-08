
from django.contrib import admin
from .models import (
    PermissionTemplate,
    TemplatePermission,
    TemplateAssignment,
)


class TemplatePermissionInline(admin.TabularInline):
    model = TemplatePermission
    extra = 1


@admin.register(PermissionTemplate)
class PermissionTemplateAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "organization",
        "lead_visibility",
        "created_at",
    )
    list_filter = ("organization", "lead_visibility")
    search_fields = ("name", "organization__name")
    inlines = [TemplatePermissionInline]


@admin.register(TemplatePermission)
class TemplatePermissionAdmin(admin.ModelAdmin):
    list_display = ("template", "permission_key", "allowed")
    list_filter = ("allowed", "template")
    search_fields = ("permission_key", "template__name")


@admin.register(TemplateAssignment)
class TemplateAssignmentAdmin(admin.ModelAdmin):
    list_display = ("membership", "template", "assigned_at")
    list_filter = ("template",)
    search_fields = (
        "membership__user__username",
        "template__name",
    )
    readonly_fields = ("assigned_at",)
