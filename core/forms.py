from django import forms

from .models import Course, CourseLesson, StudyMaterial


MAX_PDF_SIZE = 15 * 1024 * 1024  # 15 MB


class StudyMaterialForm(forms.ModelForm):

    class Meta:
        model = StudyMaterial

        fields = (
            'course',
            'lesson',
            'title',
            'description',
            'pdf_file',
            'is_active',
        )

        widgets = {
            'description': forms.Textarea(attrs={
                'rows': 4,
            }),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.user = user

        # Get active courses.
        course_queryset = Course.objects.filter(
            is_active=True
        )

        # Restrict teachers to their assigned courses.
        if (
            user
            and user.groups.filter(name='Teacher').exists()
            and not user.is_superuser
        ):
            course_queryset = course_queryset.filter(
                teachers__user_id=user.pk
            )

        course_queryset = (
            course_queryset.distinct().order_by('title')
        )

        self.fields['course'].queryset = course_queryset

        # Initially show lessons from all allowed courses.
        lesson_queryset = CourseLesson.objects.filter(
            course__in=course_queryset
        )

        # If a course is selected, filter lessons by that course.
        selected_course_id = None

        if self.is_bound:
            selected_course_id = self.data.get('course')

        elif self.instance and self.instance.pk:
            selected_course_id = self.instance.course_id

        if selected_course_id:
            lesson_queryset = lesson_queryset.filter(
                course_id=selected_course_id
            )

        self.fields['lesson'].queryset = (
            lesson_queryset.order_by(
                'course__title',
                'order',
                'title'
            )
        )

    def clean_pdf_file(self):

        pdf_file = self.cleaned_data.get('pdf_file')

        if not pdf_file:
            return pdf_file

        if pdf_file.size > MAX_PDF_SIZE:
            raise forms.ValidationError(
                'PDF file size cannot exceed 15 MB.'
            )

        if hasattr(pdf_file, 'read') and hasattr(pdf_file, 'seek'):

            try:
                pdf_file.seek(0)
                signature = pdf_file.read(5)
                pdf_file.seek(0)

            except (OSError, ValueError):
                raise forms.ValidationError(
                    'Unable to read the uploaded file.'
                )

            if signature != b'%PDF-':
                raise forms.ValidationError(
                    'Invalid PDF file. Please upload a genuine PDF.'
                )

        filename = getattr(pdf_file, 'name', '')

        if not filename.lower().endswith('.pdf'):
            raise forms.ValidationError(
                'Only PDF files are allowed.'
            )

        return pdf_file

    def clean(self):

        cleaned_data = super().clean()

        course = cleaned_data.get('course')
        lesson = cleaned_data.get('lesson')

        if course and lesson and lesson.course_id != course.id:
            self.add_error(
                'lesson',
                'Selected lesson must belong to the selected course.'
            )

        return cleaned_data