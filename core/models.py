
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage


# ==========================================
# PRIVATE PDF STORAGE
# ==========================================

private_study_material_storage = FileSystemStorage(
    location=settings.BASE_DIR / 'private_study_materials'
)


# ==========================================
# STUDENT MANAGEMENT
# ==========================================

class Student(models.Model):

    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='student_profile'
    )

    must_change_password = models.BooleanField(default=False)

    name = models.CharField(max_length=100)
    student_id = models.CharField(max_length=20, unique=True)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.TextField(blank=True)

    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES
    )

    admission_date = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.name


# ==========================================
# TEACHER MANAGEMENT
# ==========================================

class Teacher(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='teacher_profile'
    )

    must_change_password = models.BooleanField(default=False)

    name = models.CharField(max_length=100)
    teacher_id = models.CharField(max_length=20, unique=True)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    subject = models.CharField(max_length=100)

    education = models.TextField(
        blank=True,
        help_text="Educational qualifications, degrees and certificates."
    )

    university = models.CharField(max_length=200, blank=True)
    department = models.CharField(max_length=150, blank=True)

    graduation_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True
    )

    experience_years = models.PositiveSmallIntegerField(
        default=0,
        help_text="Total teaching experience in years."
    )

    specialization = models.TextField(
        blank=True,
        help_text="Subjects or areas in which the teacher specializes."
    )

    previous_institution = models.TextField(
        blank=True,
        help_text="Previous schools, colleges or institutions."
    )

    bio = models.TextField(
        blank=True,
        help_text="Short professional introduction about the teacher."
    )

    profile_photo_url = models.URLField(
        blank=True,
        help_text="Optional profile photo URL."
    )

    def __str__(self):
        return self.name


# ==========================================
# BATCH MANAGEMENT
# ==========================================

class Batch(models.Model):

    batch_name = models.CharField(max_length=100)
    class_name = models.CharField(max_length=50)
    subject = models.CharField(max_length=100)

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    students = models.ManyToManyField(
        Student,
        blank=True,
        related_name='batches'
    )

    schedule = models.CharField(max_length=100)
    room = models.CharField(max_length=50)

    def __str__(self):
        return self.batch_name


# ==========================================
# ATTENDANCE MANAGEMENT
# ==========================================

class Attendance(models.Model):

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    date = models.DateField()

    status = models.CharField(
        max_length=10,
        choices=[
            ('Present', 'Present'),
            ('Absent', 'Absent'),
        ]
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'batch', 'date'],
                name='unique_student_batch_attendance'
            )
        ]

    def __str__(self):
        return f"{self.student.name} - {self.date}"


# ==========================================
# EXAM MANAGEMENT
# ==========================================

class Exam(models.Model):

    exam_name = models.CharField(max_length=100)
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    subject = models.CharField(max_length=100)
    exam_date = models.DateField()
    total_marks = models.PositiveIntegerField()

    def __str__(self):
        return self.exam_name


# ==========================================
# RESULT MANAGEMENT
# ==========================================

class Result(models.Model):

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    obtained_marks = models.PositiveIntegerField()
    grade = models.CharField(max_length=5)

    def __str__(self):
        return f"{self.student.name} - {self.exam.exam_name}"


# ==========================================
# LEGACY MONTHLY FEE SYSTEM
# ==========================================

class MonthlyFee(models.Model):

    MONTH_CHOICES = [
        (1, 'January'),
        (2, 'February'),
        (3, 'March'),
        (4, 'April'),
        (5, 'May'),
        (6, 'June'),
        (7, 'July'),
        (8, 'August'),
        (9, 'September'),
        (10, 'October'),
        (11, 'November'),
        (12, 'December'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    month = models.PositiveSmallIntegerField(choices=MONTH_CHOICES)
    year = models.PositiveIntegerField()

    total_fee = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    remarks = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'month', 'year'],
                name='unique_student_monthly_fee'
            )
        ]

    def __str__(self):
        return f"{self.student.name} - {self.get_month_display()} {self.year}"

    @property
    def paid_amount(self):
        return sum(payment.amount for payment in self.payments.all())

    @property
    def due_amount(self):
        return max(self.total_fee - self.paid_amount, 0)

    @property
    def payment_status(self):
        if self.paid_amount == 0:
            return "Due"
        elif self.paid_amount < self.total_fee:
            return "Partial"
        return "Paid"


class FeePayment(models.Model):

    monthly_fee = models.ForeignKey(
        MonthlyFee,
        on_delete=models.CASCADE,
        related_name='payments'
    )

    amount = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    payment_date = models.DateField()
    remarks = models.TextField(blank=True)

    def __str__(self):
        return f"{self.monthly_fee.student.name} - {self.amount} Taka"


# ==========================================
# NOTICE MANAGEMENT
# ==========================================

class Notice(models.Model):

    title = models.CharField(max_length=200)
    description = models.TextField()
    publish_date = models.DateField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


# ==========================================
# COURSE MANAGEMENT
# ==========================================

class Course(models.Model):

    title = models.CharField(max_length=200)
    description = models.TextField()
    subject = models.CharField(max_length=100)
    duration = models.CharField(max_length=100)

    course_fee = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)]
    )

    teachers = models.ManyToManyField(
        Teacher,
        blank=True,
        related_name='courses'
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


# ==========================================
# COURSE LESSON MANAGEMENT
# ==========================================

class CourseLesson(models.Model):

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='lessons'
    )

    title = models.CharField(max_length=200)

    description = models.TextField(blank=True)

    video_file = models.FileField(
        upload_to='course_lessons/',
        blank=True,
        null=True,
        help_text="Upload an MP4 recorded class from your computer."
    )

    youtube_url = models.URLField(
        max_length=500,
        blank=True,
        help_text="Optional: Paste a YouTube video URL."
    )

    order = models.PositiveIntegerField(
        default=1,
        help_text="Lesson sequence number."
    )

    is_published = models.BooleanField(
        default=True,
        help_text="Only published lessons are visible to students with course access."
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"{self.course.title} - {self.title}"


# ==========================================
# LESSON PROGRESS TRACKING
# ==========================================

class LessonProgress(models.Model):

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='lesson_progress'
    )

    lesson = models.ForeignKey(
        CourseLesson,
        on_delete=models.CASCADE,
        related_name='student_progress'
    )

    is_completed = models.BooleanField(default=False)

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'lesson'],
                name='unique_student_lesson_progress'
            )
        ]

    def __str__(self):
        return (
            f"{self.student.name} - "
            f"{self.lesson.title} - "
            f"{'Completed' if self.is_completed else 'Pending'}"
        )


# ==========================================
# STUDY MATERIAL MANAGEMENT
# Private PDF storage for course materials.
# ==========================================

class StudyMaterial(models.Model):

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='study_materials'
    )

    lesson = models.ForeignKey(
        CourseLesson,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='study_materials'
    )

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_study_materials'
    )

    title = models.CharField(max_length=200)

    description = models.TextField(blank=True)

    pdf_file = models.FileField(
        storage=private_study_material_storage,
        upload_to='',
        help_text="Upload a PDF study material."
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.course.title} - {self.title}"

    def clean(self):
        super().clean()

        if self.lesson and self.lesson.course_id != self.course_id:
            raise ValidationError({
                'lesson': 'Selected lesson must belong to the selected course.'
            })

    def save(self, *args, **kwargs):
        if self.pdf_file and not self.pdf_file.name.lower().endswith('.pdf'):
            raise ValidationError("Only PDF files are allowed.")
        super().save(*args, **kwargs)


# ==========================================
# ENROLLMENT MANAGEMENT
# ==========================================

class Enrollment(models.Model):

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )

    preferred_teacher = models.ForeignKey(
        Teacher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='preferred_course_enrollments'
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    enrolled_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    admin_note = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'course'],
                name='unique_student_course_enrollment'
            )
        ]

    def __str__(self):
        return f"{self.student.name} - {self.course.title}"


# ==========================================
# ONE-TIME COURSE PAYMENT SYSTEM
# Academic demo only - simulated payment.
# ==========================================

class CoursePayment(models.Model):

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Successful', 'Successful'),
        ('Failed', 'Failed'),
    ]

    enrollment = models.OneToOneField(
        Enrollment,
        on_delete=models.CASCADE,
        related_name='course_payment'
    )

    amount = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    transaction_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True
    )

    payment_date = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.enrollment.student.name} - "
            f"{self.enrollment.course.title} - "
            f"{self.amount} Taka ({self.status})"
        )


# ==========================================
# LIVE CLASS MANAGEMENT
# ==========================================

class LiveClass(models.Model):

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='live_classes'
    )

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name='live_classes'
    )

    title = models.CharField(max_length=200)

    description = models.TextField(blank=True)

    meeting_link = models.URLField(
        max_length=500,
        help_text="Paste the Jitsi Meet meeting URL."
    )

    scheduled_at = models.DateTimeField()

    duration_minutes = models.PositiveIntegerField(
        default=60,
        validators=[MinValueValidator(1)]
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.course.title}"
