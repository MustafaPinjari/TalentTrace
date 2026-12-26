from django.urls import path

from .views import AuditEventListView

app_name = "audit"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/audit/",
        AuditEventListView.as_view(),
        name="audit-list",
    ),
]
