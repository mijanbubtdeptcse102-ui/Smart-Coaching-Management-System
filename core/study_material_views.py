
from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .models import (
    Teacher,
    StudyMaterial,
    Enrollment,
    CoursePayment,
)
from .forms import StudyMaterialForm


# ==========================================
# ROLE AND PERMISSION HELPERS
# ==========================================

def _is_admin_user(user):
    return (
        user.is_superuser
        or user.groups.filter(name='Admin').exists()
    )


def _get_teacher_profile(user):
    if not user.groups.filter(name='Teacher').exists():
        raise Http404("Page not found.")

    try:
        return Teacher.objects.get(user=user)
    except Teacher.DoesNotExist:
        raise Http404("Teacher profile not found.")


def _teacher_has_course_access(teacher, course):
    return course.teachers.filter(pk=teacher.pk).exists()


def _get_teacher_owned_material(user, material_id):
    teacher = _get_teacher_profile(user)

    material = get_object_or_404(
        StudyMaterial.objects.select_related('course'),
        pk=material_id,
        uploaded_by=user,
        course__teachers=teacher,
    )

    return material


# ==========================================
# TEACHER: STUDY MATERIAL LIST
# ==========================================

@login_required
def teacher_study_materials(request):

    if _is_admin_user(request.user):
        materials = StudyMaterial.objects.select_related(
            'course',
            'lesson',
            'uploaded_by',
        ).order_by('-created_at')

    else:
        teacher = _get_teacher_profile(request.user)

        materials = StudyMaterial.objects.filter(
            uploaded_by=request.user,
            course__teachers=teacher,
        ).select_related(
            'course',
            'lesson',
        ).order_by('-created_at')

    return render(
        request,
        'teacher_study_materials.html',
        {
            'materials': materials,
        }
    )


# ==========================================
# TEACHER: ADD STUDY MATERIAL
# ==========================================

@login_required
def add_study_material(request):

    if _is_admin_user(request.user):
        pass
    else:
        _get_teacher_profile(request.user)

    if request.method == 'POST':
        form = StudyMaterialForm(
            request.POST,
            request.FILES,
            user=request.user,
        )

        if form.is_valid():

            material = form.save(commit=False)

            if not _is_admin_user(request.user):
                teacher = _get_teacher_profile(request.user)

                if not _teacher_has_course_access(
                    teacher,
                    material.course
                ):
                    raise Http404("Course not found.")

            material.uploaded_by = request.user
            material.save()

            messages.success(
                request,
                "Study material uploaded successfully."
            )

            return redirect('teacher_study_materials')

    else:
        form = StudyMaterialForm(user=request.user)

    return render(
        request,
        'study_material_form.html',
        {
            'form': form,
            'page_title': 'Upload Study Material',
            'button_text': 'Upload PDF',
        }
    )


# ==========================================
# TEACHER: EDIT OWN STUDY MATERIAL
# ==========================================

@login_required
def edit_study_material(request, material_id):

    if _is_admin_user(request.user):
        material = get_object_or_404(
            StudyMaterial,
            pk=material_id,
        )
    else:
        material = _get_teacher_owned_material(
            request.user,
            material_id,
        )

    if request.method == 'POST':

        form = StudyMaterialForm(
            request.POST,
            request.FILES,
            instance=material,
            user=request.user,
        )

        if form.is_valid():

            updated_material = form.save(commit=False)

            if not _is_admin_user(request.user):
                teacher = _get_teacher_profile(request.user)

                if not _teacher_has_course_access(
                    teacher,
                    updated_material.course
                ):
                    raise Http404("Course not found.")

            # Preserve the original uploader.
            updated_material.uploaded_by = material.uploaded_by
            updated_material.save()

            messages.success(
                request,
                "Study material updated successfully."
            )

            return redirect('teacher_study_materials')

    else:
        form = StudyMaterialForm(
            instance=material,
            user=request.user,
        )

    return render(
        request,
        'study_material_form.html',
        {
            'form': form,
            'page_title': 'Edit Study Material',
            'button_text': 'Save Changes',
            'material': material,
        }
    )


# ==========================================
# TEACHER: DELETE OWN STUDY MATERIAL
# ==========================================

@login_required
@require_POST
def delete_study_material(request, material_id):

    if _is_admin_user(request.user):
        material = get_object_or_404(
            StudyMaterial,
            pk=material_id,
        )
    else:
        material = _get_teacher_owned_material(
            request.user,
            material_id,
        )

    material.delete()

    messages.success(
        request,
        "Study material deleted successfully."
    )

    return redirect('teacher_study_materials')


# ==========================================
# CHECK STUDY MATERIAL ACCESS
# ==========================================

def _user_can_access_material(user, material):

    if _is_admin_user(user):
        return True

    # Assigned teachers can view materials
    # belonging to their assigned courses.
    if user.groups.filter(name='Teacher').exists():

        try:
            teacher = Teacher.objects.get(user=user)
        except Teacher.DoesNotExist:
            return False

        return _teacher_has_course_access(
            teacher,
            material.course,
        )

    # Students need an approved enrollment
    # and a successful course payment.
    if user.groups.filter(name='Student').exists():

        try:
            student = user.student_profile
        except Exception:
            return False

        if not material.is_active or not material.course.is_active:
            return False

        enrollment = Enrollment.objects.filter(
            student=student,
            course=material.course,
            status='Approved',
        ).first()

        if not enrollment:
            return False

        return CoursePayment.objects.filter(
            enrollment=enrollment,
            status='Successful',
        ).exists()

    return False


# ==========================================
# SERVE PRIVATE PDF
# ==========================================

def _serve_private_pdf(request, material_id, download=False):

    material = get_object_or_404(
        StudyMaterial.objects.select_related('course'),
        pk=material_id,
    )

    if not _user_can_access_material(
        request.user,
        material,
    ):
        raise Http404("Study material not found.")

    if not material.pdf_file:
        raise Http404("PDF file not found.")

    try:
        pdf_file = material.pdf_file.open('rb')

    except (OSError, ValueError):
        raise Http404("PDF file is unavailable.")

    filename = Path(material.pdf_file.name).name

    response = FileResponse(
        pdf_file,
        as_attachment=download,
        filename=filename,
        content_type='application/pdf',
    )

    response['X-Content-Type-Options'] = 'nosniff'
    response['Cache-Control'] = 'private, no-store'
    response['Content-Security-Policy'] = 'sandbox'

    return response


# ==========================================
# VIEW STUDY MATERIAL
# ==========================================

@login_required
def view_study_material(request, material_id):

    return _serve_private_pdf(
        request,
        material_id,
        download=False,
    )


# ==========================================
# DOWNLOAD STUDY MATERIAL
# ==========================================

@login_required
def download_study_material(request, material_id):

    return _serve_private_pdf(
        request,
        material_id,
        download=True,
    )
