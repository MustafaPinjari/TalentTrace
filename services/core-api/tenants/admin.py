from django.contrib import admin

from .models import Institution, InstitutionInvitation, InstitutionMembership


@admin.register(Institution)
class InstitutionAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "slug", "domain", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "code", "slug", "domain")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(InstitutionMembership)
class InstitutionMembershipAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "institution",
        "role",
        "status",
        "is_active",
        "is_recruiter_visible",
    )
    list_filter = ("role", "status", "is_active", "institution")
    search_fields = ("user__email", "institution__name", "institution__code")


@admin.register(InstitutionInvitation)
class InstitutionInvitationAdmin(admin.ModelAdmin):
    list_display = ("email", "institution", "role", "status", "expires_at", "created_at")
    list_filter = ("status", "role", "institution")
    search_fields = ("email", "institution__name", "institution__code")
