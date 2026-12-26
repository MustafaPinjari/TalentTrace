from django.contrib import admin

from .models import Institution, InstitutionInvitation, InstitutionMembership


class SuperuserOnlyAdminMixin:
    """Restricts institutional admin surfaces strictly to break-glass Django superusers."""

    def has_module_permission(self, request):
        return bool(request.user and request.user.is_active and request.user.is_superuser)

    def has_view_permission(self, request, obj=None):
        return bool(request.user and request.user.is_active and request.user.is_superuser)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Institution)
class InstitutionAdmin(SuperuserOnlyAdminMixin, admin.ModelAdmin):
    list_display = ("name", "code", "slug", "domain", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "code", "slug", "domain")
    prepopulated_fields = {"slug": ("name",)}

    def has_add_permission(self, request):
        return bool(request.user and request.user.is_active and request.user.is_superuser)

    def has_change_permission(self, request, obj=None):
        return bool(request.user and request.user.is_active and request.user.is_superuser)


@admin.register(InstitutionMembership)
class InstitutionMembershipAdmin(SuperuserOnlyAdminMixin, admin.ModelAdmin):
    """Read-only in Django Admin; mutations must use tenant-scoped APIs with AuditEvent."""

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
class InstitutionInvitationAdmin(SuperuserOnlyAdminMixin, admin.ModelAdmin):
    """Read-only in Django Admin; mutations must use tenant-scoped APIs with AuditEvent."""

    list_display = ("email", "institution", "role", "status", "expires_at", "created_at")
    list_filter = ("status", "role", "institution")
    search_fields = ("email", "institution__name", "institution__code")
