from uuid import uuid4
import re
from urllib.parse import urlparse, parse_qs

from django.contrib.auth import (
    authenticate,
    login,
    logout,
    get_user_model,
)
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.db import transaction
from django.db.models import Sum
from django.views.decorators.http import require_POST

from .models import (
    Student,
    Teacher,
    Attendance,
    Exam,
    Result,
    MonthlyFee,
    FeePayment,
    Notice,
    Course,
    CourseLesson,
    LessonProgress,
    Enrollment,
    CoursePayment,
    LiveClass,
)

from .teacher_notice_models import TeacherNotice

User = get_user_model()


# ==========================================
# STUDENT ADMISSION ACCESS HELPER
# ==========================================

def is_student_admission_approved(student):
    return (
        student is not None
        and student.admission_status == 'Approved'
    )


# ==========================================
# YOUTUBE EMBED URL HELPER
# ==========================================

def get_youtube_embed_url(youtube_url):
    try:
        parsed_url = urlparse(youtube_url)
        hostname = (parsed_url.hostname or '').lower()

        video_id = None

        if hostname in ['youtu.be', 'www.youtu.be']:
            video_id = parsed_url.path.strip('/').split('/')[0]

        elif hostname in [
            'youtube.com',
            'www.youtube.com',
            'm.youtube.com',
        ]:
            if parsed_url.path == '/watch':
                video_id = parse_qs(
                    parsed_url.query
                ).get('v', [None])[0]

            elif parsed_url.path.startswith((
                '/embed/',
                '/shorts/',
                '/live/',
            )):
                video_id = parsed_url.path.strip('/').split('/')[1]

        if video_id and re.fullmatch(
            r'[A-Za-z0-9_-]{11}',
            video_id
        ):
            return (
                f'https://www.youtube-nocookie.com/embed/{video_id}'
            )

    except (ValueError, IndexError, TypeError):
        return None

    return None


# ==========================================
# PUBLIC HOME PAGE
# ==========================================

def home(request):
    featured_courses = Course.objects.filter(
        is_active=True
    ).order_by('-created_at')[:6]

    featured_teachers = Teacher.objects.filter(
        courses__is_active=True
    ).distinct().order_by('name')[:6]

    context = {
        'featured_courses': featured_courses,
        'featured_teachers': featured_teachers,
    }

    return render(request, 'home.html', context)


# ==========================================
# STUDENT REGISTRATION
# ==========================================

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    gender_choices = Student._meta.get_field('gender').choices

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        username = request.POST.get('username', '').strip()
        phone = request.POST.get('phone', '').strip()
        email = request.POST.get('email', '').strip()
        gender = request.POST.get('gender', '').strip()

        password = request.POST.get('password', '')
        confirm_password = request.POST.get(
            'confirm_password',
            ''
        )

        errors = []

        if not name or not username or not phone or not gender:
            errors.append('Please fill in all required fields.')

        if User.objects.filter(username__iexact=username).exists():
            errors.append('This username is already taken.')

        if password != confirm_password:
            errors.append('Passwords do not match.')

        valid_genders = [choice[0] for choice in gender_choices]

        if valid_genders and gender not in valid_genders:
            errors.append('Please select a valid gender.')

        if password and password == confirm_password:
            try:
                validate_password(password)
            except ValidationError as error:
                errors.extend(error.messages)

        if errors:
            for error in errors:
                messages.error(request, error)

        else:
            try:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=username,
                        email=email,
                        password=password
                    )

                    student_group, created = Group.objects.get_or_create(
                        name='Student'
                    )

                    user.groups.add(student_group)

                    student_id = f'STU{uuid4().hex[:8].upper()}'

                    while Student.objects.filter(
                        student_id=student_id
                    ).exists():
                        student_id = f'STU{uuid4().hex[:8].upper()}'

                    Student.objects.create(
                        user=user,
                        name=name,
                        student_id=student_id,
                        phone=phone,
                        email=email,
                        gender=gender,
                        admission_status='Pending',
                    )

                login(request, user)

                messages.success(
                    request,
                    'Your account has been created successfully. '
                    'Your admission is waiting for Admin approval.'
                )

                return redirect('dashboard')

            except Exception:
                messages.error(
                    request,
                    'Registration could not be completed. Please try again.'
                )

    context = {
        'gender_choices': gender_choices,
    }

    return render(request, 'register.html', context)


# ==========================================
# LOGIN AND LOGOUT
# ==========================================

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('dashboard')

        messages.error(request, 'Invalid username or password.')

    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


# ==========================================
# ROLE-BASED DASHBOARD
# ==========================================

@login_required
def dashboard(request):
    user = request.user

    # ADMIN DASHBOARD
    if user.is_superuser or user.groups.filter(name='Admin').exists():
        successful_payments = CoursePayment.objects.filter(
            status='Successful'
        )

        revenue = successful_payments.aggregate(
            total=Sum('amount')
        )['total'] or 0

        context = {
            'total_students': Student.objects.count(),
            'total_teachers': Teacher.objects.count(),
            'total_courses': Course.objects.count(),

            'total_enrollments': Enrollment.objects.count(),

            'pending_enrollments': Enrollment.objects.filter(
                status='Pending'
            ).count(),

            'approved_enrollments': Enrollment.objects.filter(
                status='Approved'
            ).count(),

            'successful_payments': successful_payments.count(),
            'total_revenue': revenue,

            'total_notices': Notice.objects.count(),

            'recent_enrollments': Enrollment.objects.select_related(
                'student',
                'course',
                'preferred_teacher'
            ).order_by('-enrolled_at')[:5],

            'recent_payments': successful_payments.select_related(
                'enrollment__student',
                'enrollment__course'
            ).order_by('-payment_date')[:5],
        }

        return render(request, 'dashboard.html', context)

    # TEACHER DASHBOARD
    elif user.groups.filter(name='Teacher').exists():
        teacher = Teacher.objects.filter(user=user).first()

        context = {
            'teacher': teacher,

            'assigned_courses': (
                Course.objects.filter(
                    teachers=teacher,
                    is_active=True
                ).distinct().order_by('title')
                if teacher else Course.objects.none()
            ),
        }

        return render(
            request,
            'teacher_dashboard.html',
            context
        )

    # STUDENT DASHBOARD
    elif user.groups.filter(name='Student').exists():
        student = Student.objects.filter(user=user).first()

        student_enrollments = Enrollment.objects.none()
        student_payments = CoursePayment.objects.none()
        student_live_classes = LiveClass.objects.none()
        student_results = Result.objects.none()

        # ADMIN NOTICES
        admin_notices = Notice.objects.filter(
            is_active=True
        ).order_by('-publish_date')

        # TEACHER NOTICES
        teacher_notices = TeacherNotice.objects.none()

        if student:
            student_enrollments = Enrollment.objects.filter(
                student=student
            ).select_related(
                'course',
                'preferred_teacher'
            ).order_by('-enrolled_at')

            accessible_course_ids = []

            admission_approved = is_student_admission_approved(
                student
            )

            for enrollment in student_enrollments:
                payment = CoursePayment.objects.filter(
                    enrollment=enrollment
                ).first()

                enrollment.payment = payment

                enrollment.has_course_access = (
                    admission_approved
                    and enrollment.status == 'Approved'
                    and payment is not None
                    and payment.status == 'Successful'
                    and enrollment.course.is_active
                )

                if enrollment.has_course_access:
                    accessible_course_ids.append(
                        enrollment.course_id
                    )

                published_lessons = CourseLesson.objects.filter(
                    course=enrollment.course,
                    is_published=True
                )

                enrollment.total_lessons = published_lessons.count()

                enrollment.completed_lessons = (
                    LessonProgress.objects.filter(
                        student=student,
                        lesson__in=published_lessons,
                        is_completed=True
                    ).count()
                )

                if enrollment.total_lessons > 0:
                    enrollment.progress_percentage = round(
                        (
                            enrollment.completed_lessons
                            / enrollment.total_lessons
                        ) * 100
                    )
                else:
                    enrollment.progress_percentage = 0

            student_payments = CoursePayment.objects.filter(
                enrollment__student=student
            ).select_related(
                'enrollment__course'
            ).order_by('-payment_date', '-created_at')

            # STUDENT RESULTS - COURSE ACCESS CONTROL
            if admission_approved and accessible_course_ids:
                student_results = Result.objects.filter(
                    student=student,
                    exam__course_id__in=accessible_course_ids
                ).select_related(
                    'exam',
                    'exam__course'
                ).order_by(
                    '-exam__exam_date',
                    '-id'
                )

            # LIVE CLASSES - COURSE ACCESS CONTROL
            if accessible_course_ids:
                student_live_classes = LiveClass.objects.filter(
                    course_id__in=accessible_course_ids,
                    is_active=True,
                    course__is_active=True
                ).select_related(
                    'course',
                    'teacher'
                ).order_by('scheduled_at')

                current_time = timezone.now()

                for live_class in student_live_classes:
                    live_class.is_upcoming = (
                        live_class.scheduled_at > current_time
                    )

                    live_class.is_past = (
                        live_class.scheduled_at <= current_time
                    )

                # TEACHER NOTICES
                teacher_notices = TeacherNotice.objects.filter(
                    course_id__in=accessible_course_ids,
                    course__is_active=True,
                    is_active=True
                ).select_related(
                    'course',
                    'created_by'
                ).order_by('-publish_date')

        context = {
            'student': student,
            'student_enrollments': student_enrollments,
            'student_payments': student_payments,
            'student_live_classes': student_live_classes,
            'student_results': student_results,

            'admin_notices': admin_notices,
            'teacher_notices': teacher_notices,
        }

        return render(
            request,
            'student_dashboard.html',
            context
        )

    else:
        logout(request)

        messages.error(
            request,
            'Your account role is not assigned.'
        )

        return redirect('login')


# ==========================================
# TEACHER COURSE-BASED ATTENDANCE
# ==========================================

@login_required
def teacher_attendance(request):
    if not request.user.groups.filter(name='Teacher').exists():
        messages.error(
            request,
            'You are not authorized to take attendance.'
        )
        return redirect('dashboard')

    teacher = Teacher.objects.filter(
        user=request.user
    ).first()

    if not teacher:
        messages.error(
            request,
            'Teacher profile not found.'
        )
        return redirect('dashboard')

    assigned_courses = Course.objects.filter(
        teachers=teacher,
        is_active=True
    ).distinct().order_by('title')

    course_id = (
        request.GET.get('course')
        or request.POST.get('course')
    )

    selected_date = (
        request.GET.get('date')
        or request.POST.get('date')
        or str(timezone.localdate())
    )

    attendance_date = parse_date(selected_date)

    if not attendance_date:
        messages.error(
            request,
            'Please select a valid date.'
        )
        return redirect('teacher_attendance')

    selected_course = None
    students = Student.objects.none()
    existing_attendance = {}

    if course_id:
        selected_course = get_object_or_404(
            assigned_courses,
            id=course_id
        )

        students = Student.objects.filter(
            admission_status='Approved',
            enrollments__course=selected_course,
            enrollments__status='Approved',
            enrollments__course_payment__status='Successful',
        ).distinct().order_by('name')

        existing_attendance = {
            record.student_id: record.status
            for record in Attendance.objects.filter(
                course=selected_course,
                date=attendance_date
            )
        }

    if request.method == 'POST' and selected_course:
        with transaction.atomic():
            for student in students:
                status = request.POST.get(
                    f'status_{student.id}'
                )

                if status not in ['Present', 'Absent']:
                    continue

                Attendance.objects.update_or_create(
                    student=student,
                    course=selected_course,
                    date=attendance_date,
                    defaults={
                        'status': status,
                    }
                )

        messages.success(
            request,
            'Course attendance saved successfully.'
        )

        return redirect(
            f'{request.path}?course={selected_course.id}&date={attendance_date}'
        )

    context = {
        'assigned_courses': assigned_courses,
        'selected_course': selected_course,
        'attendance_date': attendance_date,
        'students': students,
        'existing_attendance': existing_attendance,
    }

    return render(
        request,
        'teacher_attendance.html',
        context
    )


# ==========================================
# STUDENT COURSE-BASED ATTENDANCE
# ==========================================

@login_required
def student_attendance(request):
    if not request.user.groups.filter(name='Student').exists():
        messages.error(
            request,
            'Only Students can view their attendance.'
        )
        return redirect('dashboard')

    student = Student.objects.filter(
        user=request.user
    ).first()

    if not student:
        messages.error(
            request,
            'Student profile not found.'
        )
        return redirect('dashboard')

    if not is_student_admission_approved(student):
        messages.warning(
            request,
            'Your admission must be approved before viewing course attendance.'
        )
        return redirect('dashboard')

    eligible_course_ids = Enrollment.objects.filter(
        student=student,
        status='Approved',
        course__is_active=True,
        course_payment__status='Successful'
    ).values_list(
        'course_id',
        flat=True
    )

    eligible_courses = Course.objects.filter(
        id__in=eligible_course_ids
    ).order_by('title')

    attendance_records = Attendance.objects.filter(
        student=student,
        course__in=eligible_courses
    ).select_related(
        'course'
    ).order_by(
        '-date',
        'course__title'
    )

    context = {
        'student': student,
        'eligible_courses': eligible_courses,
        'attendance_records': attendance_records,
    }

    return render(request, 'student_attendance.html', context)


# ==========================================
# PUBLIC COURSE LIST
# ==========================================

def available_courses(request):
    courses = Course.objects.filter(
        is_active=True
    ).order_by('-created_at')

    context = {
        'courses': courses,
    }

    return render(request, 'available_courses.html', context)


# ==========================================
# PUBLIC COURSE DETAILS
# ==========================================

def course_detail(request, course_id):
    course = get_object_or_404(
        Course,
        id=course_id,
        is_active=True
    )

    teachers = course.teachers.all().order_by('name')

    student = None
    existing_enrollment = None
    can_enroll = False

    if request.user.is_authenticated:
        if request.user.groups.filter(name='Student').exists():
            student = Student.objects.filter(
                user=request.user
            ).first()

            if student:
                can_enroll = is_student_admission_approved(
                    student
                )

                existing_enrollment = Enrollment.objects.filter(
                    student=student,
                    course=course
                ).first()

    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.info(
                request,
                'Please log in or register as a student to enroll.'
            )
            return redirect('login')

        if not request.user.groups.filter(name='Student').exists():
            messages.error(
                request,
                'Only Student accounts can submit enrollment requests.'
            )
            return redirect('dashboard')

        if not student:
            messages.error(
                request,
                'Student profile not found.'
            )
            return redirect('dashboard')

        if not is_student_admission_approved(student):
            messages.warning(
                request,
                'Your student admission must be approved by Admin before enrolling in a course.'
            )
            return redirect(
                'course_detail',
                course_id=course.id
            )

        if existing_enrollment:
            messages.warning(
                request,
                'You have already submitted an enrollment request for this course.'
            )
            return redirect(
                'course_detail',
                course_id=course.id
            )

        teacher_id = request.POST.get('preferred_teacher')
        preferred_teacher = None

        if teacher_id:
            preferred_teacher = get_object_or_404(
                course.teachers,
                id=teacher_id
            )

        Enrollment.objects.create(
            student=student,
            course=course,
            preferred_teacher=preferred_teacher,
            status='Pending'
        )

        messages.success(
            request,
            'Your enrollment request has been submitted successfully.'
        )

        return redirect(
            'course_detail',
            course_id=course.id
        )

    context = {
        'course': course,
        'teachers': teachers,
        'existing_enrollment': existing_enrollment,
        'can_enroll': can_enroll,
    }

    return render(request, 'course_detail.html', context)


# ==========================================
# ONE-TIME DEMO COURSE PAYMENT
# ==========================================

@login_required
def course_payment(request, enrollment_id):
    if not request.user.groups.filter(name='Student').exists():
        messages.error(
            request,
            'Only Students can make course payments.'
        )
        return redirect('dashboard')

    student = Student.objects.filter(
        user=request.user
    ).first()

    if not student:
        messages.error(
            request,
            'Student profile not found.'
        )
        return redirect('dashboard')

    if not is_student_admission_approved(student):
        messages.warning(
            request,
            'Your admission must be approved by Admin before making a course payment.'
        )
        return redirect('dashboard')

    enrollment = get_object_or_404(
        Enrollment.objects.select_related(
            'course',
            'student'
        ),
        id=enrollment_id,
        student=student
    )

    if enrollment.status != 'Approved':
        messages.error(
            request,
            'Your enrollment must be approved before payment.'
        )
        return redirect(
            'course_detail',
            course_id=enrollment.course.id
        )

    if enrollment.course.course_fee < 1:
        messages.error(
            request,
            'Course fee must be greater than zero. Please contact Admin.'
        )
        return redirect(
            'course_detail',
            course_id=enrollment.course.id
        )

    payment = CoursePayment.objects.filter(
        enrollment=enrollment
    ).first()

    if request.method == 'POST':
        with transaction.atomic():
            locked_enrollment = Enrollment.objects.select_for_update().get(
                id=enrollment.id,
                student=student
            )

            if not is_student_admission_approved(student):
                messages.error(
                    request,
                    'Your admission is not approved.'
                )
                return redirect('dashboard')

            if locked_enrollment.status != 'Approved':
                messages.error(
                    request,
                    'Your enrollment is not approved.'
                )
                return redirect(
                    'course_detail',
                    course_id=enrollment.course.id
                )

            payment = CoursePayment.objects.filter(
                enrollment=locked_enrollment
            ).first()

            if payment and payment.status == 'Successful':
                messages.info(
                    request,
                    'Payment has already been completed.'
                )
            else:
                transaction_id = (
                    f'DEMO-{uuid4().hex[:16].upper()}'
                )

                if payment:
                    payment.amount = (
                        locked_enrollment.course.course_fee
                    )
                    payment.status = 'Successful'
                    payment.transaction_id = transaction_id
                    payment.payment_date = timezone.now()

                    payment.save(
                        update_fields=[
                            'amount',
                            'status',
                            'transaction_id',
                            'payment_date',
                        ]
                    )
                else:
                    CoursePayment.objects.create(
                        enrollment=locked_enrollment,
                        amount=locked_enrollment.course.course_fee,
                        status='Successful',
                        transaction_id=transaction_id,
                        payment_date=timezone.now()
                    )

                messages.success(
                    request,
                    'Demo payment completed successfully!'
                )

        return redirect(
            'course_payment',
            enrollment_id=enrollment.id
        )

    payment = CoursePayment.objects.filter(
        enrollment=enrollment
    ).first()

    context = {
        'enrollment': enrollment,
        'course': enrollment.course,
        'payment': payment,
    }

    return render(request, 'course_payment.html', context)


# ==========================================
# STUDENT COURSE LEARNING PAGE
# ==========================================

@login_required
def course_lessons(request, course_id):
    if not request.user.groups.filter(name='Student').exists():
        messages.error(
            request,
            'Only Students can access course lessons.'
        )
        return redirect('dashboard')

    student = Student.objects.filter(
        user=request.user
    ).first()

    if not student:
        messages.error(
            request,
            'Student profile not found.'
        )
        return redirect('dashboard')

    if not is_student_admission_approved(student):
        messages.warning(
            request,
            'Your admission must be approved by Admin before accessing lessons.'
        )
        return redirect('dashboard')

    course = get_object_or_404(
        Course,
        id=course_id,
        is_active=True
    )

    enrollment = Enrollment.objects.filter(
        student=student,
        course=course,
        status='Approved'
    ).first()

    if not enrollment:
        messages.error(
            request,
            'You do not have an approved enrollment for this course.'
        )
        return redirect(
            'course_detail',
            course_id=course.id
        )

    payment_exists = CoursePayment.objects.filter(
        enrollment=enrollment,
        status='Successful'
    ).exists()

    if not payment_exists:
        messages.error(
            request,
            'Please complete your course payment to access lessons.'
        )
        return redirect(
            'course_detail',
            course_id=course.id
        )

    lessons = list(
        CourseLesson.objects.filter(
            course=course,
            is_published=True
        ).order_by('order', 'created_at')
    )

    progress_records = LessonProgress.objects.filter(
        student=student,
        lesson__in=lessons
    )

    progress_by_lesson = {
        progress.lesson_id: progress
        for progress in progress_records
    }

    for lesson in lessons:
        lesson.embed_url = get_youtube_embed_url(
            lesson.youtube_url
        )

        lesson.progress_record = progress_by_lesson.get(
            lesson.id
        )

        lesson.is_completed = (
            lesson.progress_record is not None
            and lesson.progress_record.is_completed
        )

    total_lessons = len(lessons)

    completed_lessons = sum(
        1 for lesson in lessons
        if lesson.is_completed
    )

    progress_percentage = (
        round((completed_lessons / total_lessons) * 100)
        if total_lessons else 0
    )

    context = {
        'student': student,
        'course': course,
        'enrollment': enrollment,
        'lessons': lessons,
        'total_lessons': total_lessons,
        'completed_lessons': completed_lessons,
        'remaining_lessons': total_lessons - completed_lessons,
        'progress_percentage': progress_percentage,
    }

    return render(request, 'course_lessons.html', context)


# ==========================================
# MARK LESSON AS COMPLETED
# ==========================================

@login_required
@require_POST
def mark_lesson_completed(request, lesson_id):
    if not request.user.groups.filter(name='Student').exists():
        messages.error(
            request,
            'Only Students can update lesson progress.'
        )
        return redirect('dashboard')

    student = Student.objects.filter(
        user=request.user
    ).first()

    if not student:
        messages.error(
            request,
            'Student profile not found.'
        )
        return redirect('dashboard')

    if not is_student_admission_approved(student):
        messages.warning(
            request,
            'Your admission must be approved before updating lesson progress.'
        )
        return redirect('dashboard')

    lesson = get_object_or_404(
        CourseLesson.objects.select_related('course'),
        id=lesson_id,
        is_published=True,
        course__is_active=True
    )

    enrollment = Enrollment.objects.filter(
        student=student,
        course=lesson.course,
        status='Approved'
    ).first()

    if not enrollment:
        messages.error(
            request,
            'You do not have access to this course.'
        )
        return redirect('dashboard')

    payment_exists = CoursePayment.objects.filter(
        enrollment=enrollment,
        status='Successful'
    ).exists()

    if not payment_exists:
        messages.error(
            request,
            'Successful course payment is required.'
        )
        return redirect('dashboard')

    with transaction.atomic():
        progress, created = LessonProgress.objects.get_or_create(
            student=student,
            lesson=lesson,
            defaults={
                'is_completed': True,
                'completed_at': timezone.now(),
            }
        )

        if not progress.is_completed:
            progress.is_completed = True
            progress.completed_at = timezone.now()

            progress.save(
                update_fields=[
                    'is_completed',
                    'completed_at',
                ]
            )

    messages.success(
        request,
        f'"{lesson.title}" marked as completed.'
    )

    return redirect(
        'course_lessons',
        course_id=lesson.course.id
    )


# ==========================================
# STUDENT CONTINUE LEARNING
# ==========================================

@login_required
def continue_learning(request, course_id):
    if not request.user.groups.filter(name='Student').exists():
        messages.error(
            request,
            'Only Students can continue course learning.'
        )
        return redirect('dashboard')

    student = Student.objects.filter(
        user=request.user
    ).first()

    if not student:
        messages.error(
            request,
            'Student profile not found.'
        )
        return redirect('dashboard')

    if not is_student_admission_approved(student):
        messages.warning(
            request,
            'Your admission must be approved by Admin before continuing learning.'
        )
        return redirect('dashboard')

    course = get_object_or_404(
        Course,
        id=course_id,
        is_active=True
    )

    enrollment = Enrollment.objects.filter(
        student=student,
        course=course,
        status='Approved'
    ).first()

    if not enrollment:
        messages.error(
            request,
            'You do not have an approved enrollment for this course.'
        )
        return redirect(
            'course_detail',
            course_id=course.id
        )

    payment_exists = CoursePayment.objects.filter(
        enrollment=enrollment,
        status='Successful'
    ).exists()

    if not payment_exists:
        messages.error(
            request,
            'Successful course payment is required.'
        )
        return redirect(
            'course_detail',
            course_id=course.id
        )

    completed_lesson_ids = LessonProgress.objects.filter(
        student=student,
        is_completed=True,
        lesson__course=course
    ).values_list('lesson_id', flat=True)

    next_lesson = CourseLesson.objects.filter(
        course=course,
        is_published=True
    ).exclude(
        id__in=completed_lesson_ids
    ).order_by(
        'order',
        'created_at'
    ).first()

    if next_lesson:
        messages.info(
            request,
            f'Continue with: {next_lesson.title}'
        )

        return redirect(
            f'/my-courses/{course.id}/lessons/#lesson-{next_lesson.id}'
        )

    messages.success(
        request,
        'Congratulations! You have completed all published lessons.'
    )

    return redirect(
        'course_lessons',
        course_id=course.id
    )