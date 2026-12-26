from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("email", "full_name", "role", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_active")
    search_fields = ("email", "full_name", "username")
    ordering = ("email",)
    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "TalentTrace Profile",
            {"fields": ("full_name", "phone_number", "headline", "role")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "full_name", "password1", "password2", "is_active"),
            },
        ),
    )
