
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from .models import (
    Teacher,
    Student,
    Course,
    Exam,
    Result,
)


# ==========================================
# TEACHER ACCESS
# ==========================================

def get_exam_teacher(request):

    if not request.user.is_authenticated:
        return None

    if not request.user.groups.filter(name="Teacher").exists():
        return None

    try:
        return Teacher.objects.get(user=request.user)
    except Teacher.DoesNotExist:
        return None


def get_teacher_courses(teacher):

    return Course.objects.filter(
        teachers=teacher,
        is_active=True,
    ).distinct()


# ==========================================
# ELIGIBLE STUDENTS
# ==========================================

def get_eligible_students(course):

    return Student.objects.filter(
        enrollments__course=course,
        enrollments__status="Approved",
        admission_status="Approved",
        enrollments__course_payment__status="Successful",
    ).distinct()


# ==========================================
# EXAM FORM
# ==========================================

class TeacherExamForm(forms.ModelForm):

    class Meta:
        model = Exam

        fields = [
            "course",
            "exam_name",
            "subject",
            "exam_date",
            "total_marks",
        ]

        widgets = {
            "course": forms.Select(
                attrs={"class": "form-select"}
            ),
            "exam_name": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "subject": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "exam_date": forms.DateInput(
                attrs={
                    "type": "date",
                    "class": "form-control",
                }
            ),
            "total_marks": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 1,
                }
            ),
        }

    def __init__(self, *args, teacher=None, **kwargs):

        super().__init__(*args, **kwargs)

        if teacher:
            self.fields["course"].queryset = get_teacher_courses(
                teacher
            )


# ==========================================
# RESULT FORM
# ==========================================

class TeacherResultForm(forms.ModelForm):

    class Meta:
        model = Result

        fields = [
            "exam",
            "student",
            "obtained_marks",
            "grade",
        ]

        widgets = {
            "exam": forms.Select(
                attrs={"class": "form-select"}
            ),
            "student": forms.Select(
                attrs={"class": "form-select"}
            ),
            "obtained_marks": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 0,
                }
            ),
            "grade": forms.TextInput(
                attrs={"class": "form-control"}
            ),
        }

    def __init__(self, *args, teacher=None, **kwargs):

        super().__init__(*args, **kwargs)

        self.teacher = teacher

        self.fields["student"].queryset = Student.objects.none()

        if teacher:

            courses = get_teacher_courses(teacher)

            self.fields["exam"].queryset = Exam.objects.filter(
                course__in=courses
            ).select_related("course")

            exam_id = (
                self.data.get("exam")
                or self.initial.get("exam")
                or getattr(self.instance, "exam_id", None)
            )

            if exam_id:

                try:
                    exam = Exam.objects.get(
                        id=exam_id,
                        course__in=courses,
                    )

                    self.fields["student"].queryset = (
                        get_eligible_students(exam.course)
                    )

                except (
                    Exam.DoesNotExist,
                    ValueError,
                    TypeError,
                ):
                    pass

    def clean(self):

        cleaned_data = super().clean()

        exam = cleaned_data.get("exam")
        student = cleaned_data.get("student")
        obtained_marks = cleaned_data.get("obtained_marks")

        if exam and obtained_marks is not None:

            if obtained_marks > exam.total_marks:

                self.add_error(
                    "obtained_marks",
                    "Obtained marks cannot exceed total marks."
                )

        if exam and student:

            eligible = get_eligible_students(
                exam.course
            ).filter(
                id=student.id
            ).exists()

            if not eligible:

                self.add_error(
                    "student",
                    "This student is not eligible for this course."
                )

            duplicate = Result.objects.filter(
                exam=exam,
                student=student,
            ).exclude(
                pk=self.instance.pk
            ).exists()

            if duplicate:

                self.add_error(
                    "student",
                    "A result already exists for this student in this exam."
                )

        return cleaned_data


# ==========================================
# TEACHER EXAM LIST
# ==========================================

@login_required
def teacher_exams(request):

    teacher = get_exam_teacher(request)

    if not teacher:
        messages.error(request, "Teacher access required.")
        return redirect("dashboard")

    exams = Exam.objects.filter(
        course__in=get_teacher_courses(teacher)
    ).select_related(
        "course"
    ).order_by(
        "-exam_date",
        "exam_name"
    )

    return render(
        request,
        "teacher_exams.html",
        {
            "teacher": teacher,
            "exams": exams,
        },
    )


# ==========================================
# ADD EXAM
# ==========================================

@login_required
def add_teacher_exam(request):

    teacher = get_exam_teacher(request)

    if not teacher:
        messages.error(request, "Teacher access required.")
        return redirect("dashboard")

    if request.method == "POST":

        form = TeacherExamForm(
            request.POST,
            teacher=teacher,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Exam created successfully."
            )

            return redirect("teacher_exams")

    else:

        form = TeacherExamForm(
            teacher=teacher,
        )

    return render(
        request,
        "teacher_exam_form.html",
        {
            "form": form,
            "page_title": "Create Exam",
        },
    )


# ==========================================
# EDIT EXAM
# ==========================================

@login_required
def edit_teacher_exam(request, exam_id):

    teacher = get_exam_teacher(request)

    if not teacher:
        messages.error(request, "Teacher access required.")
        return redirect("dashboard")

    exam = get_object_or_404(
        Exam.objects.filter(
            course__in=get_teacher_courses(teacher)
        ),
        id=exam_id,
    )

    if request.method == "POST":

        form = TeacherExamForm(
            request.POST,
            instance=exam,
            teacher=teacher,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Exam updated successfully."
            )

            return redirect("teacher_exams")

    else:

        form = TeacherExamForm(
            instance=exam,
            teacher=teacher,
        )

    return render(
        request,
        "teacher_exam_form.html",
        {
            "form": form,
            "page_title": "Edit Exam",
            "exam": exam,
        },
    )


# ==========================================
# EXAM RESULTS
# ==========================================

@login_required
def teacher_exam_results(request, exam_id):

    teacher = get_exam_teacher(request)

    if not teacher:
        messages.error(request, "Teacher access required.")
        return redirect("dashboard")

    exam = get_object_or_404(
        Exam.objects.filter(
            course__in=get_teacher_courses(teacher)
        ),
        id=exam_id,
    )

    results = Result.objects.filter(
        exam=exam
    ).select_related(
        "student"
    ).order_by(
        "student__name"
    )

    return render(
        request,
        "teacher_exam_results.html",
        {
            "teacher": teacher,
            "exam": exam,
            "results": results,
        },
    )


# ==========================================
# ADD STUDENT RESULT
# ==========================================

@login_required
def add_teacher_result(request, exam_id):

    teacher = get_exam_teacher(request)

    if not teacher:
        messages.error(request, "Teacher access required.")
        return redirect("dashboard")

    exam = get_object_or_404(
        Exam.objects.filter(
            course__in=get_teacher_courses(teacher)
        ),
        id=exam_id,
    )

    if request.method == "POST":

        form = TeacherResultForm(
            request.POST,
            initial={"exam": exam.pk},
            teacher=teacher,
        )

        if form.is_valid():

            result = form.save(commit=False)

            if result.exam_id != exam.id:

                messages.error(
                    request,
                    "Invalid exam selected."
                )

            else:

                result.exam = exam
                result.save()

                messages.success(
                    request,
                    "Student result added successfully."
                )

                return redirect(
                    "teacher_exam_results",
                    exam_id=exam.id,
                )

    else:

        form = TeacherResultForm(
            initial={"exam": exam.pk},
            teacher=teacher,
        )

    return render(
        request,
        "teacher_result_form.html",
        {
            "form": form,
            "exam": exam,
            "page_title": "Add Student Result",
        },
    )


# ==========================================
# EDIT STUDENT RESULT
# ==========================================

@login_required
def edit_teacher_result(request, result_id):

    teacher = get_exam_teacher(request)

    if not teacher:
        messages.error(request, "Teacher access required.")
        return redirect("dashboard")

    result = get_object_or_404(
        Result.objects.filter(
            exam__course__in=get_teacher_courses(teacher)
        ),
        id=result_id,
    )

    if request.method == "POST":

        form = TeacherResultForm(
            request.POST,
            instance=result,
            teacher=teacher,
        )

        if form.is_valid():

            updated_result = form.save()

            messages.success(
                request,
                "Student result updated successfully."
            )

            return redirect(
                "teacher_exam_results",
                exam_id=updated_result.exam_id,
            )

    else:

        form = TeacherResultForm(
            instance=result,
            teacher=teacher,
        )

    return render(
        request,
        "teacher_result_form.html",
        {
            "form": form,
            "exam": result.exam,
            "page_title": "Edit Student Result",
        },
    )
