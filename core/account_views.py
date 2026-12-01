
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth import update_session_auth_hash
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect

from .models import Teacher


@login_required
def teacher_change_password(request):

    # Only Teachers can access this page.
    if not request.user.groups.filter(name='Teacher').exists():
        messages.error(
            request,
            'Only Teachers can access this page.'
        )
        return redirect('dashboard')

    # Check Teacher profile.
    teacher = Teacher.objects.filter(
        user=request.user
    ).first()

    if not teacher:
        messages.error(
            request,
            'Teacher profile not found.'
        )
        return redirect('dashboard')

    errors = []

    if request.method == 'POST':

        current_password = request.POST.get(
            'current_password', ''
        )

        new_password = request.POST.get(
            'new_password', ''
        )

        confirm_password = request.POST.get(
            'confirm_password', ''
        )

        if not request.user.check_password(current_password):
            errors.append(
                'Your current password is incorrect.'
            )

        if not new_password:
            errors.append(
                'Please enter a new password.'
            )

        if new_password != confirm_password:
            errors.append(
                'New passwords do not match.'
            )

        if new_password and new_password == confirm_password:
            try:
                validate_password(
                    new_password,
                    user=request.user
                )
            except ValidationError as error:
                errors.extend(error.messages)

        if errors:
            for error in errors:
                messages.error(request, error)

        else:
            request.user.set_password(new_password)
            request.user.save()

            update_session_auth_hash(
                request,
                request.user
            )

            messages.success(
                request,
                'Your password has been changed successfully.'
            )

            return redirect('teacher_change_password')

    return render(
        request,
        'change_password.html'
    )
