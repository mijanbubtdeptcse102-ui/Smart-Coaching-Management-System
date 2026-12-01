
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from .models import Teacher, Course
from .teacher_notice_models import TeacherNotice


# ==========================================
# TEACHER NOTICE FORM
# ==========================================

class TeacherNoticeForm(forms.ModelForm):

    class Meta:
        model = TeacherNotice
        fields = [
            "course",
            "title",
            "description",
            "is_active",
        ]

        widgets = {
            "course": forms.Select(attrs={
                "class": "form-select",
            }),
            "title": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter notice title",
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Write notice details",
            }),
            "is_active": forms.CheckboxInput(attrs={
                "class": "form-check-input",
            }),
        }


# ==========================================
# TEACHER PROFILE
# ==========================================

def get_notice_teacher(request):

    return get_object_or_404(
        Teacher,
        user=request.user
    )


# ==========================================
# TEACHER NOTICE LIST
# ==========================================

@login_required
def teacher_notices(request):

    teacher = get_notice_teacher(request)

    notices = TeacherNotice.objects.filter(
        created_by=request.user,
        course__teachers=teacher
    ).select_related(
        "course"
    ).order_by("-publish_date")

    return render(
        request,
        "teacher_notices.html",
        {
            "teacher": teacher,
            "notices": notices,
        }
    )


# ==========================================
# CREATE TEACHER NOTICE
# ==========================================

@login_required
def add_teacher_notice(request):

    teacher = get_notice_teacher(request)

    form = TeacherNoticeForm(request.POST or None)

    form.fields["course"].queryset = Course.objects.filter(
        teachers=teacher,
        is_active=True
    ).distinct()

    if request.method == "POST" and form.is_valid():

        notice = form.save(commit=False)
        notice.created_by = request.user
        notice.save()

        messages.success(
            request,
            "Notice created successfully."
        )

        return redirect("teacher_notices")

    return render(
        request,
        "teacher_notice_form.html",
        {
            "teacher": teacher,
            "form": form,
            "page_title": "Create Notice",
        }
    )


# ==========================================
# EDIT TEACHER NOTICE
# ==========================================

@login_required
def edit_teacher_notice(request, notice_id):

    teacher = get_notice_teacher(request)

    notice = get_object_or_404(
        TeacherNotice,
        id=notice_id,
        created_by=request.user,
        course__teachers=teacher
    )

    form = TeacherNoticeForm(
        request.POST or None,
        instance=notice
    )

    form.fields["course"].queryset = Course.objects.filter(
        teachers=teacher,
        is_active=True
    ).distinct()

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Notice updated successfully."
        )

        return redirect("teacher_notices")

    return render(
        request,
        "teacher_notice_form.html",
        {
            "teacher": teacher,
            "form": form,
            "notice": notice,
            "page_title": "Edit Notice",
        }
    )


# ==========================================
# DELETE TEACHER NOTICE
# ==========================================

@login_required
def delete_teacher_notice(request, notice_id):

    if request.method != "POST":
        return redirect("teacher_notices")

    teacher = get_notice_teacher(request)

    notice = get_object_or_404(
        TeacherNotice,
        id=notice_id,
        created_by=request.user,
        course__teachers=teacher
    )

    notice.delete()

    messages.success(
        request,
        "Notice deleted successfully."
    )

    return redirect("teacher_notices")
