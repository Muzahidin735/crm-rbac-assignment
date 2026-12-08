from django.contrib import admin

# Register your models here.

from .models import Lead


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = (
        "first_name",
        "last_name",
        "email",
        "company",
        "organization",
        "assigned_to",
        "status",
        "created_at",
    )

    list_filter = (
        "organization",
        "status",
        "created_at",
    )

    search_fields = (
        "first_name",
        "last_name",
        "email",
        "phone",
        "company",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )
