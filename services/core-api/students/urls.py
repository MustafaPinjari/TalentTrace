from django.urls import path

from .views import (
    DepartmentDetailView,
    DepartmentListCreateView,
    EducationRecordDetailView,
    EducationRecordListCreateView,
    MyStudentProfileView,
    StudentAnalyticsView,
    StudentBulkImportView,
    StudentProfileDetailView,
    StudentProfileListView,
    StudentSelfOnboardView,
)

app_name = "students"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/departments/",
        DepartmentListCreateView.as_view(),
        name="department-list-create",
    ),
    path(
        "institutions/<uuid:institution_id>/departments/<uuid:department_id>/",
        DepartmentDetailView.as_view(),
        name="department-detail",
    ),
    path(
        "institutions/<uuid:institution_id>/students/",
        StudentProfileListView.as_view(),
        name="student-list-create",
    ),
    path(
        "institutions/<uuid:institution_id>/students/onboard/",
        StudentSelfOnboardView.as_view(),
        name="student-onboard",
    ),
    path(
        "institutions/<uuid:institution_id>/students/me/",
        MyStudentProfileView.as_view(),
        name="student-me",
    ),
    path(
        "institutions/<uuid:institution_id>/students/import/",
        StudentBulkImportView.as_view(),
        name="student-import",
    ),
    path(
        "institutions/<uuid:institution_id>/students/analytics/",
        StudentAnalyticsView.as_view(),
        name="student-analytics",
    ),
    path(
        "institutions/<uuid:institution_id>/students/education/",
        EducationRecordListCreateView.as_view(),
        name="student-education",
    ),
    path(
        "institutions/<uuid:institution_id>/students/education/<uuid:edu_id>/",
        EducationRecordDetailView.as_view(),
        name="student-education-detail",
    ),
    path(
        "institutions/<uuid:institution_id>/students/<uuid:student_id>/",
        StudentProfileDetailView.as_view(),
        name="student-detail",
    ),
]
