
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404

from .models import Teacher, Course, CourseLesson


# ==========================================
# TEACHER ACCESS
# ==========================================

def get_teacher_for_management(request):
    if not request.user.groups.filter(name='Teacher').exists():
        return None

    try:
        return request.user.teacher_profile
    except Teacher.DoesNotExist:
        return None


def get_teacher_courses(teacher):
    return Course.objects.filter(
        teachers=teacher,
        is_active=True
    ).distinct()


# ==========================================
# RECORDED LESSON FORM
# ==========================================

class TeacherCourseLessonForm(forms.ModelForm):

    class Meta:
        model = CourseLesson
        fields = [
            'course',
            'title',
            'description',
            'video_file',
            'youtube_url',
            'order',
            'is_published',
        ]

        widgets = {
            'course': forms.Select(attrs={
                'class': 'form-select'
            }),
            'title': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4
            }),
            'video_file': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),
            'youtube_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://www.youtube.com/watch?v=...'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1
            }),
            'is_published': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['course'].queryset = get_teacher_courses(teacher)

    def clean(self):
        cleaned_data = super().clean()

        video_file = cleaned_data.get('video_file')
        youtube_url = cleaned_data.get('youtube_url')

        if not video_file and not youtube_url:
            raise forms.ValidationError(
                'Please upload a video file or provide a YouTube URL.'
            )

        if video_file:
            if not video_file.name.lower().endswith('.mp4'):
                self.add_error(
                    'video_file',
                    'Only MP4 video files are allowed.'
                )

        return cleaned_data


# ==========================================
# TEACHER LESSON LIST
# ==========================================

@login_required
def teacher_course_lessons(request):

    teacher = get_teacher_for_management(request)

    if not teacher:
        messages.error(request, 'Teacher access required.')
        return redirect('dashboard')

    assigned_courses = get_teacher_courses(teacher)

    lessons = CourseLesson.objects.filter(
        course__in=assigned_courses
    ).select_related('course').order_by(
        'course__title',
        'order'
    )

    return render(
        request,
        'teacher_course_lessons.html',
        {
            'teacher': teacher,
            'lessons': lessons,
            'assigned_courses': assigned_courses,
        }
    )


# ==========================================
# ADD RECORDED LESSON
# ==========================================

@login_required
def add_teacher_course_lesson(request):

    teacher = get_teacher_for_management(request)

    if not teacher:
        messages.error(request, 'Teacher access required.')
        return redirect('dashboard')

    if request.method == 'POST':
        form = TeacherCourseLessonForm(
            request.POST,
            request.FILES,
            teacher=teacher
        )

        if form.is_valid():
            lesson = form.save(commit=False)

            if not get_teacher_courses(teacher).filter(
                pk=lesson.course_id
            ).exists():
                messages.error(request, 'You cannot manage this course.')
                return redirect('teacher_course_lessons')

            lesson.save()

            messages.success(
                request,
                'Recorded lesson added successfully.'
            )

            return redirect('teacher_course_lessons')

    else:
        form = TeacherCourseLessonForm(teacher=teacher)

    return render(
        request,
        'teacher_course_lesson_form.html',
        {
            'form': form,
            'page_title': 'Add Recorded Lesson',
        }
    )


# ==========================================
# EDIT RECORDED LESSON
# ==========================================

@login_required
def edit_teacher_course_lesson(request, lesson_id):

    teacher = get_teacher_for_management(request)

    if not teacher:
        messages.error(request, 'Teacher access required.')
        return redirect('dashboard')

    assigned_courses = get_teacher_courses(teacher)

    lesson = get_object_or_404(
        CourseLesson,
        pk=lesson_id,
        course__in=assigned_courses
    )

    if request.method == 'POST':
        form = TeacherCourseLessonForm(
            request.POST,
            request.FILES,
            instance=lesson,
            teacher=teacher
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Recorded lesson updated successfully.'
            )

            return redirect('teacher_course_lessons')

    else:
        form = TeacherCourseLessonForm(
            instance=lesson,
            teacher=teacher
        )

    return render(
        request,
        'teacher_course_lesson_form.html',
        {
            'form': form,
            'page_title': 'Edit Recorded Lesson',
            'lesson': lesson,
        }
    )
