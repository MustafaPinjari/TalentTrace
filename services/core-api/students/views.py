import csv
from decimal import Decimal, InvalidOperation
import io
import uuid

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as drf_serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditEvent
from billing.service import check_quota
from evidence.models import EvidenceArtifact
from evidence.validators import sanitize_uploaded_filename
from tenants.models import InstitutionMembership, MembershipRole, MembershipStatus
from tenants.permission_codes import role_has_permission
from tenants.permissions import (
    HasPermissionCode,
    IsScopedRecruiterOrInstitutionStaff,
)
from tenants.scoping import TenantScopedViewMixin

from .models import Department, EducationRecord, StudentImportBatch, StudentProfile
from .serializers import (
    DepartmentSerializer,
    DepartmentWriteSerializer,
    EducationRecordCreateSerializer,
    EducationRecordSerializer,
    EducationRecordUpdateSerializer,
    StudentAcademicUpdateSerializer,
    StudentCreateSerializer,
    StudentImportBatchSerializer,
    StudentImportUploadSerializer,
    StudentOnboardSerializer,
    StudentProfileSerializer,
    StudentProfileUpdateSerializer,
)

User = get_user_model()

MAX_IMPORT_CSV_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_IMPORT_ROWS = 1000
_ALLOWED_ORDERINGS = {
    "enrollment_number",
    "-enrollment_number",
    "cgpa",
    "-cgpa",
    "graduation_year",
    "-graduation_year",
    "created_at",
    "-created_at",
    "user__full_name",
    "-user__full_name",
}
_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _neutralize_csv_cell(value: str | None) -> str:
    cleaned = (value or "").strip()
    while cleaned.startswith(_CSV_FORMULA_PREFIXES):
        cleaned = cleaned[1:].strip()
    return cleaned


def _reject_mismatched_client_tenant(request, verified_institution_id) -> None:
    if not isinstance(request.data, dict):
        return
    for key in ("institution", "institution_id", "tenant_id"):
        if key in request.data and str(request.data[key]) != str(verified_institution_id):
            raise PermissionDenied("Client-supplied tenant identifier is not permitted.")


def _resolve_department(institution, dept_ref_id):
    if not dept_ref_id:
        return None
    return get_object_or_404(
        Department,
        id=dept_ref_id,
        institution_id=institution.id,
    )


class StudentDirectoryPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class DepartmentListCreateView(TenantScopedViewMixin, APIView):
    """Lists institution departments or creates a department catalog entry (T&P Officer)."""

    permission_by_method = {
        "GET": "student.profile.view",
        "POST": "student.profile.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = DepartmentSerializer

    @extend_schema(
        operation_id="v1_students_departments_list",
        responses=DepartmentSerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        qs = Department.objects.filter(institution_id=membership.institution_id)
        if request.query_params.get("active_only") == "true":
            qs = qs.filter(is_active=True)
        return Response(self.serializer_class(qs, many=True).data)

    @extend_schema(
        operation_id="v1_students_departments_create",
        request=DepartmentWriteSerializer,
        responses={201: DepartmentSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        _reject_mismatched_client_tenant(request, membership.institution_id)

        serializer = DepartmentWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if Department.objects.filter(
            institution_id=membership.institution_id,
            code=data["code"],
        ).exists():
            return Response(
                {"detail": f"Department code '{data['code']}' already exists in this institution."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        dept = Department.objects.create(
            institution=membership.institution,
            **data,
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="department.created",
            entity_type="Department",
            entity_id=str(dept.id),
            summary=f"Created department {dept.code} — {dept.name}",
        )
        return Response(self.serializer_class(dept).data, status=status.HTTP_201_CREATED)


class DepartmentDetailView(TenantScopedViewMixin, APIView):
    """Retrieves or updates an institutional department entry."""

    permission_by_method = {
        "GET": "student.profile.view",
        "PATCH": "student.profile.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = DepartmentSerializer

    @extend_schema(
        operation_id="v1_students_departments_retrieve",
        responses=DepartmentSerializer,
    )
    def get(self, request, institution_id, department_id):
        dept = get_object_or_404(Department, id=department_id)
        self.check_object_permissions(request, dept)
        return Response(self.serializer_class(dept).data)

    @extend_schema(
        operation_id="v1_students_departments_partial_update",
        request=DepartmentWriteSerializer,
        responses=DepartmentSerializer,
    )
    def patch(self, request, institution_id, department_id):
        membership = self.get_verified_membership()
        _reject_mismatched_client_tenant(request, membership.institution_id)
        dept = get_object_or_404(Department, id=department_id)
        self.check_object_permissions(request, dept)

        serializer = DepartmentWriteSerializer(dept, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            dept = serializer.save()
        except IntegrityError:
            return Response(
                {"detail": "Another department already uses that code in this institution."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        StudentProfile.objects.filter(
            institution_id=membership.institution_id,
            department_ref=dept,
        ).update(department=dept.name)

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="department.updated",
            entity_type="Department",
            entity_id=str(dept.id),
            summary=f"Updated department {dept.code} — {dept.name} (active={dept.is_active})",
        )
        return Response(self.serializer_class(dept).data)


class StudentProfileListView(TenantScopedViewMixin, APIView):
    """Lists filtered/paginated student profiles or provisions a student profile (T&P Officer)."""

    permission_by_method = {
        "GET": "student.profile.view",
        "POST": "student.profile.manage",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = StudentProfileSerializer
    recruiter_filter = {
        "is_recruiter_visible": True,
        "status": StudentProfile.Status.ACTIVE,
    }

    @extend_schema(
        operation_id="v1_students_list",
        responses=StudentProfileSerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        qs = StudentProfile.objects.select_related("user", "institution", "department_ref")
        scoped = self.scope_queryset(qs)

        q = (request.query_params.get("q") or "").strip()
        if q:
            scoped = scoped.filter(
                Q(user__full_name__icontains=q)
                | Q(user__email__icontains=q)
                | Q(enrollment_number__icontains=q)
                | Q(department__icontains=q)
            )

        dept_id_raw = request.query_params.get("department_id")
        if dept_id_raw:
            try:
                dept_uuid = uuid.UUID(str(dept_id_raw))
            except ValueError as exc:
                raise ValidationError({"department_id": "Invalid department UUID."}) from exc
            scoped = scoped.filter(department_ref_id=dept_uuid)

        dept_name = (request.query_params.get("department") or "").strip()
        if dept_name:
            scoped = scoped.filter(department__iexact=dept_name)

        grad_year_raw = request.query_params.get("graduation_year")
        if grad_year_raw:
            try:
                scoped = scoped.filter(graduation_year=int(grad_year_raw))
            except ValueError as exc:
                raise ValidationError({"graduation_year": "Must be an integer year."}) from exc

        status_param = request.query_params.get("status")
        if status_param:
            if status_param not in StudentProfile.Status.values:
                raise ValidationError({"status": "Unsupported student status filter."})
            if membership.role == MembershipRole.RECRUITER and status_param != StudentProfile.Status.ACTIVE:
                scoped = scoped.none()
            else:
                scoped = scoped.filter(status=status_param)

        min_cgpa_raw = request.query_params.get("min_cgpa")
        if min_cgpa_raw:
            try:
                scoped = scoped.filter(cgpa__gte=Decimal(min_cgpa_raw))
            except (InvalidOperation, ValueError) as exc:
                raise ValidationError({"min_cgpa": "Invalid decimal CGPA threshold."}) from exc

        consented_raw = request.query_params.get("consented")
        if consented_raw in ("true", "false") and membership.role != MembershipRole.RECRUITER:
            scoped = scoped.filter(is_recruiter_visible=(consented_raw == "true"))

        ordering = request.query_params.get("ordering")
        if ordering:
            if ordering not in _ALLOWED_ORDERINGS:
                raise ValidationError({"ordering": "Unsupported ordering field."})
            scoped = scoped.order_by(ordering)

        if "page" in request.query_params or "page_size" in request.query_params:
            paginator = StudentDirectoryPagination()
            page = paginator.paginate_queryset(scoped, request, view=self)
            serializer = self.serializer_class(page, many=True)
            return paginator.get_paginated_response(serializer.data)

        return Response(self.serializer_class(scoped, many=True).data)

    @extend_schema(
        operation_id="v1_students_create",
        request=StudentCreateSerializer,
        responses={201: StudentProfileSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        _reject_mismatched_client_tenant(request, membership.institution_id)

        serializer = StudentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        dept_ref = _resolve_department(membership.institution, data.get("department_ref"))
        dept_label = dept_ref.name if dept_ref else data["department"].strip()

        quota_ok, quota_meta = check_quota(membership.institution, "students", increment=1)
        if not quota_ok:
            return Response({"detail": quota_meta["reason"], "quota": quota_meta}, status=402)

        with transaction.atomic():
            if data.get("user_id"):
                target_user = get_object_or_404(User, id=data["user_id"])
            else:
                target_user = User.objects.filter(email=data["email"]).first()
                if target_user is None:
                    target_user = User.objects.create_user(
                        email=data["email"],
                        full_name=data.get("full_name", "").strip(),
                        is_active=True,
                    )

            target_membership, mem_created = InstitutionMembership.objects.get_or_create(
                institution=membership.institution,
                user=target_user,
                defaults={
                    "role": MembershipRole.STUDENT,
                    "status": MembershipStatus.ACTIVE,
                    "is_active": True,
                    "invited_by": request.user,
                    "joined_at": timezone.now(),
                },
            )
            if not mem_created and target_membership.role != MembershipRole.STUDENT:
                return Response(
                    {"detail": "User already holds a non-student role in this institution."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if StudentProfile.objects.filter(
                institution=membership.institution, user=target_user
            ).exists():
                return Response(
                    {"detail": "A student profile already exists for this user in this institution."},
                    status=status.HTTP_409_CONFLICT,
                )
            if StudentProfile.objects.filter(
                institution=membership.institution,
                enrollment_number=data["enrollment_number"],
            ).exists():
                return Response(
                    {"detail": "Enrollment number already exists in this institution."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            profile = StudentProfile.objects.create(
                institution=membership.institution,
                user=target_user,
                department_ref=dept_ref,
                department=dept_label,
                enrollment_number=data["enrollment_number"],
                graduation_year=data["graduation_year"],
                cgpa=data["cgpa"],
                status=data["status"],
                is_recruiter_visible=data["is_recruiter_visible"],
                onboarded_at=timezone.now(),
                created_by=request.user,
            )

            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action="student.profile_created",
                entity_type="StudentProfile",
                entity_id=str(profile.id),
                summary=f"Onboarded student {profile.enrollment_number} ({target_user.email})",
                payload={
                    "enrollment_number": profile.enrollment_number,
                    "department": profile.department,
                    "status": profile.status,
                },
            )

        return Response(self.serializer_class(profile).data, status=status.HTTP_201_CREATED)


class StudentSelfOnboardView(TenantScopedViewMixin, APIView):
    """Allows an active student member without a StudentProfile to complete onboarding."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("student.profile.update")]
    serializer_class = StudentProfileSerializer

    @extend_schema(
        operation_id="v1_students_onboard",
        request=StudentOnboardSerializer,
        responses={201: StudentProfileSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        _reject_mismatched_client_tenant(request, membership.institution_id)
        if membership.role != MembershipRole.STUDENT:
            raise PermissionDenied("Only student members can self-onboard.")

        if StudentProfile.objects.filter(
            institution_id=membership.institution_id,
            user=request.user,
        ).exists():
            return Response(
                {"detail": "Student profile is already initialized for this institution."},
                status=status.HTTP_409_CONFLICT,
            )

        quota_ok, quota_meta = check_quota(membership.institution, "students", increment=1)
        if not quota_ok:
            return Response({"detail": quota_meta["reason"], "quota": quota_meta}, status=402)

        serializer = StudentOnboardSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        dept_ref = _resolve_department(membership.institution, data.get("department_ref"))
        dept_label = dept_ref.name if dept_ref else data["department"].strip()

        if StudentProfile.objects.filter(
            institution_id=membership.institution_id,
            enrollment_number=data["enrollment_number"],
        ).exists():
            return Response(
                {"detail": "Enrollment number is already registered in this institution."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        profile = StudentProfile.objects.create(
            institution=membership.institution,
            user=request.user,
            department_ref=dept_ref,
            department=dept_label,
            enrollment_number=data["enrollment_number"],
            graduation_year=data["graduation_year"],
            cgpa=Decimal("0.00"),
            status=StudentProfile.Status.ACTIVE,
            github_username=data.get("github_username", ""),
            portfolio_url=data.get("portfolio_url", ""),
            bio=data.get("bio", ""),
            career_interests=data.get("career_interests", []),
            soft_skills=data.get("soft_skills", []),
            is_recruiter_visible=False,
            onboarded_at=timezone.now(),
            created_by=request.user,
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="student.self_onboarded",
            entity_type="StudentProfile",
            entity_id=str(profile.id),
            summary=f"Student self-onboarded as {profile.enrollment_number}",
        )
        return Response(self.serializer_class(profile).data, status=status.HTTP_201_CREATED)


class MyStudentProfileView(TenantScopedViewMixin, APIView):
    """Allows an authenticated student to inspect or update their consent & dossier profile."""

    permission_by_method = {
        "GET": "student.profile.view",
        "PATCH": "student.profile.update",
    }
    permission_classes = [IsAuthenticated, HasPermissionCode]
    serializer_class = StudentProfileSerializer

    @extend_schema(
        operation_id="v1_students_me_retrieve",
        responses=StudentProfileSerializer,
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        profile = get_object_or_404(
            StudentProfile.objects.select_related("user", "institution", "department_ref"),
            institution_id=membership.institution_id,
            user=request.user,
        )
        return Response(self.serializer_class(profile).data)

    @extend_schema(
        operation_id="v1_students_me_update",
        request=StudentProfileUpdateSerializer,
        responses=StudentProfileSerializer,
    )
    def patch(self, request, institution_id):
        membership = self.get_verified_membership()
        profile = get_object_or_404(
            StudentProfile.objects.select_related("user", "institution", "department_ref"),
            institution_id=membership.institution_id,
            user=request.user,
        )
        serializer = StudentProfileUpdateSerializer(
            profile, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="student.profile_updated",
            entity_type="StudentProfile",
            entity_id=str(profile.id),
            summary=f"Updated student profile & recruiter consent ({profile.is_recruiter_visible})",
            payload={"is_recruiter_visible": profile.is_recruiter_visible},
        )
        return Response(self.serializer_class(profile).data)


class StudentProfileDetailView(TenantScopedViewMixin, APIView):
    """Allows staff or scoped recruiters to inspect a profile, or T&P Officer to update academic fields."""

    serializer_class = StudentProfileSerializer

    def get_permissions(self):
        if self.request.method == "PATCH":
            return [
                IsAuthenticated(),
                HasPermissionCode.for_code("student.profile.manage")(),
            ]
        return [IsAuthenticated(), IsScopedRecruiterOrInstitutionStaff()]

    @extend_schema(
        operation_id="v1_students_retrieve",
        responses=StudentProfileSerializer,
    )
    def get(self, request, institution_id, student_id):
        membership = self.get_verified_membership()
        profile = get_object_or_404(
            StudentProfile.objects.select_related("user", "institution", "department_ref"),
            id=student_id,
        )
        self.check_object_permissions(request, profile)
        if (
            membership.role == MembershipRole.RECRUITER
            and profile.status != StudentProfile.Status.ACTIVE
        ):
            raise PermissionDenied("Recruiter access is limited to active consented students.")
        return Response(self.serializer_class(profile).data)

    @extend_schema(
        operation_id="v1_students_partial_update",
        request=StudentAcademicUpdateSerializer,
        responses=StudentProfileSerializer,
    )
    def patch(self, request, institution_id, student_id):
        membership = self.get_verified_membership()
        _reject_mismatched_client_tenant(request, membership.institution_id)
        profile = get_object_or_404(
            StudentProfile.objects.select_related("user", "institution", "department_ref"),
            id=student_id,
        )
        self.check_object_permissions(request, profile)

        serializer = StudentAcademicUpdateSerializer(
            profile, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        validated = dict(serializer.validated_data)

        before = {
            "enrollment_number": profile.enrollment_number,
            "department": profile.department,
            "graduation_year": profile.graduation_year,
            "cgpa": str(profile.cgpa),
            "status": profile.status,
        }

        if "department_ref" in validated:
            dept_ref = _resolve_department(membership.institution, validated.pop("department_ref"))
            profile.department_ref = dept_ref
            if dept_ref is not None and "department" not in validated:
                profile.department = dept_ref.name

        for field, value in validated.items():
            setattr(profile, field, value)

        try:
            profile.full_clean()
            profile.save()
        except IntegrityError:
            return Response(
                {"detail": "Enrollment number already exists in this institution."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="student.academic_updated",
            entity_type="StudentProfile",
            entity_id=str(profile.id),
            summary=f"T&P updated academic record for {profile.enrollment_number}",
            payload={
                "before": before,
                "after": {
                    "enrollment_number": profile.enrollment_number,
                    "department": profile.department,
                    "graduation_year": profile.graduation_year,
                    "cgpa": str(profile.cgpa),
                    "status": profile.status,
                },
            },
        )
        return Response(self.serializer_class(profile).data)


class StudentBulkImportView(TenantScopedViewMixin, APIView):
    """Dry-run validation and transactional CSV bulk import for institutional student cohorts."""

    permission_classes = [
        IsAuthenticated,
        HasPermissionCode.for_code("student.profile.manage"),
    ]
    parser_classes = [MultiPartParser, FormParser]
    serializer_class = StudentImportBatchSerializer

    @extend_schema(
        operation_id="v1_students_import_list",
        responses=StudentImportBatchSerializer(many=True),
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        batches = StudentImportBatch.objects.filter(
            institution_id=membership.institution_id
        ).select_related("uploaded_by")[:25]
        return Response(self.serializer_class(batches, many=True).data)

    @extend_schema(
        operation_id="v1_students_import_create",
        request=StudentImportUploadSerializer,
        responses=StudentImportBatchSerializer,
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        upload_serializer = StudentImportUploadSerializer(data=request.data)
        upload_serializer.is_valid(raise_exception=True)

        csv_file = upload_serializer.validated_data["file"]
        dry_run_raw = request.query_params.get("dry_run")
        dry_run = (
            dry_run_raw.lower() == "true"
            if dry_run_raw is not None
            else bool(upload_serializer.validated_data.get("dry_run", True))
        )

        safe_name = sanitize_uploaded_filename(getattr(csv_file, "name", "import.csv"))
        if not safe_name.lower().endswith(".csv"):
            raise ValidationError({"file": "Only .csv files are supported for student bulk import."})
        if csv_file.size <= 0 or csv_file.size > MAX_IMPORT_CSV_BYTES:
            raise ValidationError({"file": "CSV file must be non-empty and at most 2 MB."})

        raw_bytes = csv_file.read()
        try:
            text_data = raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValidationError({"file": "CSV file must be valid UTF-8 encoded text."}) from exc

        reader = csv.DictReader(io.StringIO(text_data))
        if not reader.fieldnames:
            raise ValidationError({"file": "CSV header row is missing."})
        headers = {h.strip().lower() for h in reader.fieldnames if h}
        if not {"email", "enrollment_number"}.issubset(headers):
            raise ValidationError(
                {"file": "CSV must contain 'email' and 'enrollment_number' columns."}
            )

        rows = list(reader)
        if len(rows) > MAX_IMPORT_ROWS:
            raise ValidationError(
                {"file": f"CSV exceeds the {MAX_IMPORT_ROWS}-row per-batch limit."}
            )

        errors: list[dict] = []
        created_count = 0
        updated_count = 0

        with transaction.atomic():
            sp = transaction.savepoint()
            for idx, raw_row in enumerate(rows, start=2):
                norm_row = {
                    (k or "").strip().lower(): (v or "")
                    for k, v in raw_row.items()
                }
                email = _neutralize_csv_cell(norm_row.get("email")).lower()
                enrollment = _neutralize_csv_cell(norm_row.get("enrollment_number"))
                full_name = _neutralize_csv_cell(norm_row.get("full_name"))
                dept_code = _neutralize_csv_cell(norm_row.get("department_code")).upper()
                dept_name = _neutralize_csv_cell(norm_row.get("department"))
                grad_raw = norm_row.get("graduation_year", "2026").strip() or "2026"
                cgpa_raw = norm_row.get("cgpa", "0.00").strip() or "0.00"
                status_val = (
                    norm_row.get("status", StudentProfile.Status.ACTIVE).strip().lower()
                    or StudentProfile.Status.ACTIVE
                )

                try:
                    validate_email(email)
                except DjangoValidationError:
                    errors.append({"row": idx, "error": f"Invalid email '{email}'."})
                    continue

                if not enrollment:
                    errors.append({"row": idx, "error": "Missing enrollment_number."})
                    continue
                if status_val not in StudentProfile.Status.values:
                    errors.append({"row": idx, "error": f"Invalid status '{status_val}'."})
                    continue
                try:
                    grad_year = int(grad_raw)
                    if grad_year < 2000 or grad_year > 2100:
                        raise ValueError()
                except ValueError:
                    errors.append({"row": idx, "error": f"Invalid graduation_year '{grad_raw}'."})
                    continue
                try:
                    cgpa_dec = Decimal(cgpa_raw)
                    if cgpa_dec < Decimal("0.00") or cgpa_dec > Decimal("10.00"):
                        raise ValueError()
                except (InvalidOperation, ValueError):
                    errors.append({"row": idx, "error": f"Invalid cgpa '{cgpa_raw}'."})
                    continue

                dept_ref = None
                if dept_code:
                    dept_ref = Department.objects.filter(
                        institution_id=membership.institution_id,
                        code=dept_code,
                    ).first()
                    if dept_ref is None and dept_name:
                        dept_ref = Department.objects.create(
                            institution=membership.institution,
                            code=dept_code,
                            name=dept_name,
                        )
                resolved_dept_name = (dept_ref.name if dept_ref else dept_name) or "General"

                user_obj = User.objects.filter(email=email).first()
                if user_obj is None:
                    user_obj = User.objects.create_user(
                        email=email,
                        full_name=full_name,
                        is_active=True,
                    )

                mem, mem_created = InstitutionMembership.objects.get_or_create(
                    institution=membership.institution,
                    user=user_obj,
                    defaults={
                        "role": MembershipRole.STUDENT,
                        "status": MembershipStatus.ACTIVE,
                        "is_active": True,
                        "invited_by": request.user,
                        "joined_at": timezone.now(),
                    },
                )
                if not mem_created and mem.role != MembershipRole.STUDENT:
                    errors.append(
                        {"row": idx, "error": f"User '{email}' already holds non-student role."}
                    )
                    continue

                existing_prof = StudentProfile.objects.filter(
                    institution=membership.institution,
                    user=user_obj,
                ).first()
                if existing_prof:
                    conflict = StudentProfile.objects.filter(
                        institution=membership.institution,
                        enrollment_number=enrollment,
                    ).exclude(id=existing_prof.id).exists()
                    if conflict:
                        errors.append(
                            {"row": idx, "error": f"Enrollment '{enrollment}' belongs to another student."}
                        )
                        continue
                    existing_prof.enrollment_number = enrollment
                    existing_prof.department_ref = dept_ref
                    existing_prof.department = resolved_dept_name
                    existing_prof.graduation_year = grad_year
                    existing_prof.cgpa = cgpa_dec
                    existing_prof.status = status_val
                    existing_prof.save()
                    updated_count += 1
                else:
                    if StudentProfile.objects.filter(
                        institution=membership.institution,
                        enrollment_number=enrollment,
                    ).exists():
                        errors.append(
                            {"row": idx, "error": f"Duplicate enrollment_number '{enrollment}'."}
                        )
                        continue
                    StudentProfile.objects.create(
                        institution=membership.institution,
                        user=user_obj,
                        department_ref=dept_ref,
                        department=resolved_dept_name,
                        enrollment_number=enrollment,
                        graduation_year=grad_year,
                        cgpa=cgpa_dec,
                        status=status_val,
                        onboarded_at=timezone.now(),
                        created_by=request.user,
                    )
                    created_count += 1

            if dry_run:
                transaction.savepoint_rollback(sp)
                batch_status = StudentImportBatch.Status.DRY_RUN
            elif errors:
                transaction.savepoint_rollback(sp)
                created_count = 0
                updated_count = 0
                batch_status = StudentImportBatch.Status.FAILED
            else:
                transaction.savepoint_commit(sp)
                batch_status = StudentImportBatch.Status.COMPLETED

            batch = StudentImportBatch.objects.create(
                institution=membership.institution,
                uploaded_by=request.user,
                filename=safe_name,
                total_rows=len(rows),
                created_count=created_count,
                updated_count=updated_count,
                error_count=len(errors),
                errors_summary=errors[:100],
                status=batch_status,
            )
            AuditEvent.record(
                institution=membership.institution,
                actor=request.user,
                action=f"student.import_{batch_status}",
                entity_type="StudentImportBatch",
                entity_id=str(batch.id),
                summary=(
                    f"CSV import ({safe_name}): status={batch_status}, rows={len(rows)}, "
                    f"created={created_count}, updated={updated_count}, errors={len(errors)}"
                ),
            )

        http_status = (
            status.HTTP_400_BAD_REQUEST
            if batch_status == StudentImportBatch.Status.FAILED
            else status.HTTP_200_OK
        )
        return Response(self.serializer_class(batch).data, status=http_status)


class EducationRecordListCreateView(TenantScopedViewMixin, APIView):
    """Lists role-scoped education history or creates an education record."""

    permission_classes = [IsAuthenticated, HasPermissionCode.for_code("student.profile.view")]
    serializer_class = EducationRecordSerializer
    recruiter_filter = {
        "student__is_recruiter_visible": True,
        "student__status": StudentProfile.Status.ACTIVE,
    }

    @extend_schema(
        operation_id="v1_students_education_list",
        responses=EducationRecordSerializer(many=True),
    )
    def get(self, request, institution_id):
        qs = EducationRecord.objects.select_related("student", "student__user", "institution")
        scoped = self.scope_queryset(qs)
        return Response(self.serializer_class(scoped, many=True).data)

    @extend_schema(
        operation_id="v1_students_education_create",
        request=EducationRecordCreateSerializer,
        responses={201: EducationRecordSerializer},
    )
    def post(self, request, institution_id):
        membership = self.get_verified_membership()
        serializer = EducationRecordCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        requested_student_id = data.pop("student_id", None)

        if membership.role == MembershipRole.STUDENT:
            student = get_object_or_404(
                StudentProfile,
                institution_id=membership.institution_id,
                user=request.user,
            )
            if requested_student_id and requested_student_id != student.id:
                raise PermissionDenied("Students cannot add education records to peer profiles.")
            verified_flag = False
        elif role_has_permission(membership.role, "student.profile.manage"):
            if not requested_student_id:
                return Response(
                    {"detail": "student_id is required when adding verified institutional records."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            student = get_object_or_404(
                StudentProfile,
                id=requested_student_id,
                institution_id=membership.institution_id,
            )
            verified_flag = True
        else:
            raise PermissionDenied("You do not have permission to create education records.")

        record = EducationRecord.objects.create(
            institution=membership.institution,
            user=student.user,
            student=student,
            is_verified_by_institution=verified_flag,
            **data,
        )
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="student.education_added",
            entity_type="EducationRecord",
            entity_id=str(record.id),
            summary=f"Added education record ({record.degree}) verified={verified_flag}",
        )
        return Response(
            self.serializer_class(record).data,
            status=status.HTTP_201_CREATED,
        )


class EducationRecordDetailView(TenantScopedViewMixin, APIView):
    """Updates or deletes an education record respecting institutional verification locks."""

    serializer_class = EducationRecordSerializer
    permission_by_method = {
        "PATCH": "student.profile.update",
        "DELETE": "student.profile.update",
    }

    def get_permissions(self):
        return [IsAuthenticated()]

    def _get_verified_record(self, membership, edu_id) -> EducationRecord:
        record = get_object_or_404(
            EducationRecord.objects.select_related("student", "student__user", "institution"),
            id=edu_id,
            institution_id=membership.institution_id,
        )
        if role_has_permission(membership.role, "student.profile.manage"):
            return record
        if (
            membership.role == MembershipRole.STUDENT
            and record.user_id == self.request.user.id
        ):
            return record
        raise PermissionDenied("You do not have permission to modify this education record.")

    @extend_schema(
        operation_id="v1_students_education_partial_update",
        request=EducationRecordUpdateSerializer,
        responses=EducationRecordSerializer,
    )
    def patch(self, request, institution_id, edu_id):
        membership = self.get_verified_membership()
        record = self._get_verified_record(membership, edu_id)
        is_tpo = role_has_permission(membership.role, "student.profile.manage")

        if not is_tpo and record.is_verified_by_institution:
            return Response(
                {"detail": "Institution-verified education records cannot be edited by students."},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = EducationRecordUpdateSerializer(record, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        validated = dict(serializer.validated_data)
        if not is_tpo:
            validated.pop("is_verified_by_institution", None)

        for field, value in validated.items():
            setattr(record, field, value)
        record.save()

        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="student.education_updated",
            entity_type="EducationRecord",
            entity_id=str(record.id),
            summary=f"Updated education record '{record.degree}' (verified={record.is_verified_by_institution})",
        )
        return Response(self.serializer_class(record).data)

    @extend_schema(
        operation_id="v1_students_education_delete",
        responses={204: None},
    )
    def delete(self, request, institution_id, edu_id):
        membership = self.get_verified_membership()
        record = self._get_verified_record(membership, edu_id)
        is_tpo = role_has_permission(membership.role, "student.profile.manage")

        if not is_tpo and record.is_verified_by_institution:
            return Response(
                {"detail": "Institution-verified education records cannot be deleted by students."},
                status=status.HTTP_409_CONFLICT,
            )

        degree = record.degree
        record_id = str(record.id)
        record.delete()
        AuditEvent.record(
            institution=membership.institution,
            actor=request.user,
            action="student.education_deleted",
            entity_type="EducationRecord",
            entity_id=record_id,
            summary=f"Deleted education record '{degree}'",
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class StudentAnalyticsResponseSerializer(drf_serializers.Serializer):
    institution_id = drf_serializers.CharField()
    total_students = drf_serializers.IntegerField()
    active_students = drf_serializers.IntegerField()
    consented_students = drf_serializers.IntegerField()
    average_cgpa = drf_serializers.CharField()
    status_breakdown = drf_serializers.DictField()
    department_breakdown = drf_serializers.ListField(child=drf_serializers.DictField())
    graduation_year_breakdown = drf_serializers.ListField(child=drf_serializers.DictField())
    evidence_status_breakdown = drf_serializers.DictField()


class StudentAnalyticsView(TenantScopedViewMixin, APIView):
    """Institution- and department-scoped student & evidence summary metrics for staff/admin."""

    permission_classes = [
        IsAuthenticated,
        HasPermissionCode.for_code("student.profile.view_all"),
    ]
    serializer_class = StudentAnalyticsResponseSerializer

    @extend_schema(
        operation_id="v1_students_analytics",
        responses=StudentAnalyticsResponseSerializer,
    )
    def get(self, request, institution_id):
        membership = self.get_verified_membership()
        inst_id = membership.institution_id

        profiles = StudentProfile.objects.filter(institution_id=inst_id)
        ev_qs = EvidenceArtifact.objects.filter(institution_id=inst_id, is_archived=False)

        dept_id_raw = request.query_params.get("department_id")
        if dept_id_raw:
            try:
                dept_uuid = uuid.UUID(str(dept_id_raw))
            except ValueError as exc:
                raise ValidationError({"department_id": "Invalid department UUID."}) from exc
            profiles = profiles.filter(department_ref_id=dept_uuid)
            ev_qs = ev_qs.filter(student__department_ref_id=dept_uuid)

        agg = profiles.aggregate(avg_cgpa=Avg("cgpa"))
        avg_cgpa = agg["avg_cgpa"]
        status_rows = {
            row["status"]: row["count"]
            for row in profiles.values("status").annotate(count=Count("id"))
        }
        dept_rows = list(
            profiles.values("department", "department_ref_id")
            .annotate(
                total=Count("id"),
                active=Count("id", filter=Q(status=StudentProfile.Status.ACTIVE)),
                consented=Count(
                    "id",
                    filter=Q(is_recruiter_visible=True, status=StudentProfile.Status.ACTIVE),
                ),
            )
            .order_by("department")
        )
        grad_rows = list(
            profiles.values("graduation_year")
            .annotate(total=Count("id"))
            .order_by("graduation_year")
        )
        ev_rows = {
            row["verification_status"]: row["count"]
            for row in ev_qs.values("verification_status").annotate(count=Count("id"))
        }

        return Response(
            {
                "institution_id": str(inst_id),
                "total_students": profiles.count(),
                "active_students": profiles.filter(status=StudentProfile.Status.ACTIVE).count(),
                "consented_students": profiles.filter(
                    is_recruiter_visible=True, status=StudentProfile.Status.ACTIVE
                ).count(),
                "average_cgpa": f"{avg_cgpa:.2f}" if avg_cgpa is not None else "0.00",
                "status_breakdown": status_rows,
                "department_breakdown": [
                    {
                        "department": r["department"],
                        "department_id": str(r["department_ref_id"])
                        if r["department_ref_id"]
                        else None,
                        "total": r["total"],
                        "active": r["active"],
                        "consented": r["consented"],
                    }
                    for r in dept_rows
                ],
                "graduation_year_breakdown": grad_rows,
                "evidence_status_breakdown": ev_rows,
            }
        )
