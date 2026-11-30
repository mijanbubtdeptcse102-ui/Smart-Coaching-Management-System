
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render, get_object_or_404

from .models import (
    Course,
    Enrollment,
    CoursePayment,
    StudyMaterial,
)


@login_required
def course_study_materials(request, course_id):

    # Only Students can access this page.
    if not request.user.groups.filter(name='Student').exists():
        raise Http404("Page not found.")

    # Get the student's profile.
    try:
        student = request.user.student_profile
    except Exception:
        raise Http404("Student profile not found.")

    # Get an active course.
    course = get_object_or_404(
        Course,
        pk=course_id,
        is_active=True,
    )

    # Check approved enrollment.
    enrollment = Enrollment.objects.filter(
        student=student,
        course=course,
        status='Approved',
    ).first()

    if not enrollment:
        raise Http404("Course access not available.")

    # Check successful payment.
    payment_exists = CoursePayment.objects.filter(
        enrollment=enrollment,
        status='Successful',
    ).exists()

    if not payment_exists:
        raise Http404("Course access not available.")

    # Only active study materials are visible.
    materials = StudyMaterial.objects.filter(
        course=course,
        is_active=True,
    ).select_related(
        'course',
        'lesson',
    ).order_by('created_at')

    return render(
        request,
        'course_study_materials.html',
        {
            'course': course,
            'materials': materials,
            'enrollment': enrollment,
        }
    )
