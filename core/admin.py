
from django.contrib import admin, messages
from django.contrib.auth.models import User, Group
from django import forms
from django.utils.crypto import get_random_string
from django.utils.html import format_html
from django.urls import reverse

from .models import (
    Student,
    Teacher,
    Attendance,
    Exam,
    Result,
    Notice,
    Course,
    CourseLesson,
    LessonProgress,
    StudyMaterial,
    Enrollment,
    CoursePayment,
    LiveClass,
)


# ==========================================
# ACCOUNT UTILITIES
# ==========================================

def generate_unique_username(name):
    base = ''.join(
        ch for ch in name.lower().replace(' ', '')
        if ch.isalnum()
    )

    if not base:
        base = 'user'

    while True:
        username = (
            f"{base}{get_random_string(4, allowed_chars='0123456789')}"
        )

        if not User.objects.filter(username=username).exists():
            return username


def reset_selected_passwords(modeladmin, request, queryset):
    for profile in queryset:
        if not profile.user:
            messages.warning(
                request,
                f"{profile.name}: No linked user account found."
            )
            continue

        new_password = get_random_string(12)

        profile.user.set_password(new_password)
        profile.user.save()

        messages.success(
            request,
            f"Password Reset | Name: {profile.name} | "
            f"Username: {profile.user.username} | "
            f"New Password: {new_password}"
        )


reset_selected_passwords.short_description = (
    "Reset Password and Generate New Password"
)


# ==========================================
# STUDENT ADMISSION APPROVAL ACTIONS
# ==========================================

def approve_selected_students(modeladmin, request, queryset):
    updated = queryset.update(
        admission_status='Approved'
    )

    messages.success(
        request,
        f"{updated} student admission(s) approved successfully."
    )


approve_selected_students.short_description = (
    "Approve selected student admissions"
)


def reject_selected_students(modeladmin, request, queryset):
    updated = queryset.update(
        admission_status='Rejected'
    )

    messages.warning(
        request,
        f"{updated} student admission(s) rejected."
    )


reject_selected_students.short_description = (
    "Reject selected student admissions"
)


# ==========================================
# STUDENT ADMIN
# ==========================================

class StudentAdminForm(forms.ModelForm):

    class Meta:
        model = Student
        exclude = ('user', 'must_change_password')


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):

    form = StudentAdminForm

    list_display = (
        'name',
        'student_id',
        'phone',
        'email',
        'admission_status',
        'admission_date',
    )

    search_fields = (
        'name',
        'student_id',
        'phone',
        'email',
        'user__username',
    )

    list_filter = (
        'admission_status',
        'gender',
        'admission_date',
    )

    list_editable = (
        'admission_status',
    )

    actions = [
        approve_selected_students,
        reject_selected_students,
        reset_selected_passwords,
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ==========================================
# TEACHER ADMIN
# ==========================================

class TeacherAdminForm(forms.ModelForm):

    class Meta:
        model = Teacher
        exclude = ('user', 'must_change_password')


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):

    form = TeacherAdminForm

    readonly_fields = (
        'teacher_id',
    )

    list_display = (
        'name',
        'teacher_id',
        'subject',
        'experience_years',
        'university',
        'phone',
    )

    fieldsets = (
        ('Account Information', {
            'fields': (
                'name',
                'teacher_id',
                'phone',
                'email',
                'address',
                'subject',
            )
        }),

        ('Educational Qualifications', {
            'fields': (
                'education',
                'university',
                'department',
                'graduation_year',
            )
        }),

        ('Professional Experience', {
            'fields': (
                'experience_years',
                'specialization',
                'previous_institution',
            )
        }),

        ('Profile Information', {
            'fields': (
                'bio',
                'profile_photo_url',
            )
        }),
    )

    search_fields = (
        'name',
        'teacher_id',
        'phone',
        'subject',
        'university',
        'department',
        'user__username',
    )

    list_filter = (
        'subject',
        'experience_years',
    )

    actions = [reset_selected_passwords]

    def save_model(self, request, obj, form, change):

        if not change and not obj.user_id:

            username = generate_unique_username(obj.name)
            temporary_password = get_random_string(12)

            user = User.objects.create_user(
                username=username,
                password=temporary_password,
                first_name=obj.name,
            )

            teacher_group, created = Group.objects.get_or_create(
                name='Teacher'
            )

            user.groups.add(teacher_group)

            obj.user = user
            obj.must_change_password = False
            obj.save()

            messages.success(
                request,
                f"Teacher Account Created | Name: {obj.name} | "
                f"Username: {username} | "
                f"Password: {temporary_password}"
            )

        else:
            obj.save()


# ==========================================
# COURSE MANAGEMENT
# ==========================================

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'subject',
        'duration',
        'course_fee',
        'is_active',
        'created_at',
    )

    list_filter = (
        'is_active',
        'subject',
    )

    search_fields = (
        'title',
        'subject',
        'description',
    )

    filter_horizontal = ('teachers',)


# ==========================================
# COURSE-BASED ATTENDANCE MANAGEMENT
# ==========================================

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'course',
        'date',
        'status',
    )

    list_filter = (
        'course',
        'date',
        'status',
    )

    search_fields = (
        'student__name',
        'student__student_id',
        'course__title',
    )

    ordering = (
        '-date',
        'course__title',
        'student__name',
    )


# ==========================================
# COURSE-BASED EXAM MANAGEMENT
# ==========================================

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):

    list_display = (
        'exam_name',
        'course',
        'subject',
        'exam_date',
        'total_marks',
    )

    list_filter = (
        'course',
        'exam_date',
        'subject',
    )

    search_fields = (
        'exam_name',
        'course__title',
        'subject',
    )

    ordering = (
        '-exam_date',
        'course__title',
    )


# ==========================================
# RESULT MANAGEMENT
# ==========================================

@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'exam',
        'get_course',
        'obtained_marks',
        'grade',
    )

    list_filter = (
        'exam__course',
        'grade',
    )

    search_fields = (
        'student__name',
        'student__student_id',
        'exam__exam_name',
        'exam__course__title',
    )

    @admin.display(description='Course')
    def get_course(self, obj):
        return obj.exam.course.title


# ==========================================
# RECORDED COURSE LESSON MANAGEMENT
# ==========================================

@admin.register(CourseLesson)
class CourseLessonAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'course',
        'video_status',
        'order',
        'is_published',
        'created_at',
    )

    list_filter = (
        'course',
        'is_published',
    )

    search_fields = (
        'title',
        'description',
        'course__title',
    )

    list_editable = (
        'order',
        'is_published',
    )

    ordering = (
        'course',
        'order',
    )

    readonly_fields = (
        'created_at',
        'video_preview',
    )

    fieldsets = (
        ('Lesson Information', {
            'fields': (
                'course',
                'title',
                'description',
                'order',
                'is_published',
            )
        }),

        ('Recorded Video', {
            'fields': (
                'video_file',
                'youtube_url',
                'video_preview',
            ),
            'description': (
                'Upload an MP4 file from your computer, '
                'or optionally provide a YouTube URL.'
            )
        }),

        ('System Information', {
            'fields': ('created_at',)
        }),
    )

    @admin.display(description='Video')
    def video_status(self, obj):
        if obj.video_file:
            return 'Uploaded Video'
        elif obj.youtube_url:
            return 'YouTube Video'
        return 'No Video'

    @admin.display(description='Video Preview')
    def video_preview(self, obj):
        if obj and obj.video_file:
            return format_html(
                '<a href="{}" target="_blank">View uploaded video</a>',
                obj.video_file.url
            )

        if obj and obj.youtube_url:
            return format_html(
                '<a href="{}" target="_blank">Open YouTube video</a>',
                obj.youtube_url
            )

        return 'No video uploaded yet.'


# ==========================================
# LESSON PROGRESS MANAGEMENT
# ==========================================

@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'lesson',
        'get_course',
        'is_completed',
        'completed_at',
    )

    list_filter = (
        'is_completed',
        'lesson__course',
    )

    search_fields = (
        'student__name',
        'student__student_id',
        'lesson__title',
        'lesson__course__title',
    )

    ordering = (
        'student__name',
        'lesson__order',
    )

    readonly_fields = (
        'student',
        'lesson',
        'is_completed',
        'completed_at',
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description='Course')
    def get_course(self, obj):
        return obj.lesson.course.title


# ==========================================
# STUDY MATERIAL FORM
# ==========================================

class StudyMaterialAdminForm(forms.ModelForm):

    class Meta:
        model = StudyMaterial
        fields = '__all__'

        widgets = {
            'pdf_file': forms.FileInput(),
        }


# ==========================================
# STUDY MATERIAL (PDF) MANAGEMENT
# ==========================================

@admin.register(StudyMaterial)
class StudyMaterialAdmin(admin.ModelAdmin):

    form = StudyMaterialAdminForm

    list_display = (
        'title',
        'course',
        'lesson',
        'uploaded_by',
        'pdf_status',
        'is_active',
        'created_at',
    )

    list_filter = (
        'course',
        'is_active',
        'created_at',
    )

    search_fields = (
        'title',
        'description',
        'course__title',
        'lesson__title',
        'uploaded_by__username',
    )

    list_editable = (
        'is_active',
    )

    readonly_fields = (
        'uploaded_by',
        'created_at',
        'updated_at',
        'pdf_preview',
    )

    fieldsets = (
        ('Study Material Information', {
            'fields': (
                'course',
                'lesson',
                'title',
                'description',
                'pdf_file',
                'is_active',
            )
        }),

        ('PDF Preview', {
            'fields': (
                'pdf_preview',
            )
        }),

        ('Upload Information', {
            'fields': (
                'uploaded_by',
                'created_at',
                'updated_at',
            )
        }),
    )

    ordering = (
        '-created_at',
    )

    @admin.display(description='PDF File')
    def pdf_status(self, obj):
        if obj.pdf_file:
            return 'PDF Uploaded'
        return 'No PDF'

    @admin.display(description='Private PDF Preview')
    def pdf_preview(self, obj):

        if not obj or not obj.pk or not obj.pdf_file:
            return 'No PDF uploaded yet.'

        try:
            preview_url = reverse(
                'view_study_material',
                args=[obj.pk]
            )

            return format_html(
                '<a href="{}" target="_blank" rel="noopener">'
                'View PDF securely</a>',
                preview_url
            )

        except Exception:
            return 'PDF preview is currently unavailable.'

    def save_model(self, request, obj, form, change):

        if not obj.uploaded_by_id:
            obj.uploaded_by = request.user

        super().save_model(request, obj, form, change)


# ==========================================
# ENROLLMENT MANAGEMENT
# ==========================================

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'course',
        'preferred_teacher',
        'status',
        'enrolled_at',
    )

    list_filter = (
        'status',
        'course',
    )

    search_fields = (
        'student__name',
        'student__student_id',
        'course__title',
        'preferred_teacher__name',
    )

    list_editable = ('status',)

    readonly_fields = (
        'enrolled_at',
        'updated_at',
    )


# ==========================================
# COURSE PAYMENT MANAGEMENT
# ==========================================

@admin.register(CoursePayment)
class CoursePaymentAdmin(admin.ModelAdmin):

    list_display = (
        'get_student',
        'get_course',
        'amount',
        'status',
        'transaction_id',
        'payment_date',
        'created_at',
    )

    list_filter = (
        'status',
        'payment_date',
    )

    search_fields = (
        'enrollment__student__name',
        'enrollment__student__student_id',
        'enrollment__course__title',
        'transaction_id',
    )

    readonly_fields = (
        'enrollment',
        'amount',
        'status',
        'transaction_id',
        'payment_date',
        'created_at',
    )

    @admin.display(description='Student')
    def get_student(self, obj):
        return obj.enrollment.student.name

    @admin.display(description='Course')
    def get_course(self, obj):
        return obj.enrollment.course.title

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ==========================================
# LIVE CLASS MANAGEMENT
# ==========================================

@admin.register(LiveClass)
class LiveClassAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'course',
        'teacher',
        'scheduled_at',
        'duration_minutes',
        'is_active',
        'created_at',
    )

    list_filter = (
        'is_active',
        'course',
        'teacher',
        'scheduled_at',
    )

    search_fields = (
        'title',
        'description',
        'course__title',
        'teacher__name',
    )

    list_editable = (
        'is_active',
    )

    readonly_fields = (
        'created_at',
    )

    fieldsets = (
        ('Live Class Information', {
            'fields': (
                'course',
                'teacher',
                'title',
                'description',
            )
        }),

        ('Jitsi Meeting Details', {
            'fields': (
                'meeting_link',
                'scheduled_at',
                'duration_minutes',
                'is_active',
            )
        }),

        ('System Information', {
            'fields': (
                'created_at',
            )
        }),
    )

    ordering = (
        '-scheduled_at',
    )


# ==========================================
# NOTICE MANAGEMENT
# ==========================================

@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'publish_date',
        'is_active',
    )

    list_filter = (
        'is_active',
        'publish_date',
    )

    search_fields = (
        'title',
        'description',
    )
from .teacher_notice_models import TeacherNotice

admin.site.register(TeacherNotice)