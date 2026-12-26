from django.urls import path

from .views import (
    EducationRecordListCreateView,
    MyStudentProfileView,
    StudentProfileDetailView,
    StudentProfileListView,
)

app_name = "students"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/students/",
        StudentProfileListView.as_view(),
        name="student-list",
    ),
    path(
        "institutions/<uuid:institution_id>/students/me/",
        MyStudentProfileView.as_view(),
        name="student-me",
    ),
    path(
        "institutions/<uuid:institution_id>/students/education/",
        EducationRecordListCreateView.as_view(),
        name="student-education",
    ),
    path(
        "institutions/<uuid:institution_id>/students/<uuid:student_id>/",
        StudentProfileDetailView.as_view(),
        name="student-detail",
    ),
]
