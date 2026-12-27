from django.urls import path

from .views import OpsJobRetryView, OpsJobsStatusView

app_name = "ops"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/ops/jobs/",
        OpsJobsStatusView.as_view(),
        name="ops-jobs-list",
    ),
    path(
        "institutions/<uuid:institution_id>/ops/jobs/<uuid:job_id>/retry/",
        OpsJobRetryView.as_view(),
        name="ops-job-retry",
    ),
]
