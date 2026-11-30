
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django import forms
from django.utils import timezone

from .models import Teacher, Course, LiveClass


class LiveClassForm(forms.ModelForm):

    scheduled_at = forms.DateTimeField(
        input_formats=['%Y-%m-%dT%H:%M'],
        widget=forms.DateTimeInput(
            format='%Y-%m-%dT%H:%M',
            attrs={'type': 'datetime-local'}
        )
    )

    class Meta:
        model = LiveClass

        fields = [
            'course',
            'title',
            'description',
            'meeting_link',
            'scheduled_at',
            'duration_minutes',
        ]

        widgets = {
            'description': forms.Textarea(
                attrs={'rows': 4}
            ),
        }

    def __init__(self, *args, **kwargs):
        teacher = kwargs.pop('teacher')
        super().__init__(*args, **kwargs)

        self.fields['course'].queryset = (
            Course.objects.filter(
                teachers=teacher,
                is_active=True
            ).distinct()
        )

        # Show existing date and time while editing.
        if self.instance and self.instance.pk and self.instance.scheduled_at:
            self.initial['scheduled_at'] = timezone.localtime(
                self.instance.scheduled_at
            ).strftime('%Y-%m-%dT%H:%M')


@login_required
def teacher_live_classes(request):

    if not request.user.groups.filter(
        name='Teacher'
    ).exists():

        messages.error(
            request,
            'Only Teachers can manage Live Classes.'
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

    live_classes = LiveClass.objects.filter(
        teacher=teacher
    ).select_related(
        'course'
    ).order_by('-scheduled_at')

    context = {
        'teacher': teacher,
        'live_classes': live_classes,
    }

    return render(
        request,
        'teacher_live_classes.html',
        context
    )


@login_required
def create_live_class(request):

    if not request.user.groups.filter(
        name='Teacher'
    ).exists():

        messages.error(
            request,
            'Only Teachers can create Live Classes.'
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

    if request.method == 'POST':

        form = LiveClassForm(
            request.POST,
            teacher=teacher
        )

        if form.is_valid():

            live_class = form.save(commit=False)
            live_class.teacher = teacher
            live_class.is_active = True
            live_class.save()

            messages.success(
                request,
                'Live Class created successfully.'
            )

            return redirect('teacher_live_classes')

    else:

        form = LiveClassForm(
            teacher=teacher
        )

    context = {
        'form': form,
        'teacher': teacher,
    }

    return render(
        request,
        'create_live_class.html',
        context
    )


@login_required
def edit_live_class(request, live_class_id):

    if not request.user.groups.filter(
        name='Teacher'
    ).exists():

        messages.error(
            request,
            'Only Teachers can edit Live Classes.'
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

    # A Teacher can edit only their own Live Classes.
    live_class = get_object_or_404(
        LiveClass,
        id=live_class_id,
        teacher=teacher
    )

    if request.method == 'POST':

        form = LiveClassForm(
            request.POST,
            instance=live_class,
            teacher=teacher
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Live Class updated successfully.'
            )

            return redirect('teacher_live_classes')

    else:

        form = LiveClassForm(
            instance=live_class,
            teacher=teacher
        )

    context = {
        'form': form,
        'teacher': teacher,
        'live_class': live_class,
    }

    return render(
        request,
        'edit_live_class.html',
        context
    )
