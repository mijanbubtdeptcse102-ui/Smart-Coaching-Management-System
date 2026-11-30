
from django.urls import path
from . import views
from . import study_material_views as study_views
from . import course_study_material_views as course_material_views
from . import live_class_views as live_views


urlpatterns = [
    # Public pages
    path('', views.home, name='home'),
    path('courses/', views.available_courses, name='available_courses'),
    path(
        'courses/<int:course_id>/',
        views.course_detail,
        name='course_detail'
    ),

    # Authentication
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Dashboards
    path('dashboard/', views.dashboard, name='dashboard'),

    # Teacher Attendance
    path(
        'attendance/teacher/',
        views.teacher_attendance,
        name='teacher_attendance'
    ),

    # Course Payment
    path(
        'payment/<int:enrollment_id>/',
        views.course_payment,
        name='course_payment'
    ),

    # Student Continue Learning
    path(
        'my-courses/<int:course_id>/continue/',
        views.continue_learning,
        name='continue_learning'
    ),

    # Student Learning Page
    path(
        'my-courses/<int:course_id>/lessons/',
        views.course_lessons,
        name='course_lessons'
    ),

    # Mark Lesson as Completed
    path(
        'my-lessons/<int:lesson_id>/complete/',
        views.mark_lesson_completed,
        name='mark_lesson_completed'
    ),

    # Teacher Study Material Management
    path(
        'teacher/study-materials/',
        study_views.teacher_study_materials,
        name='teacher_study_materials'
    ),
    path(
        'teacher/study-materials/add/',
        study_views.add_study_material,
        name='add_study_material'
    ),
    path(
        'teacher/study-materials/<int:material_id>/edit/',
        study_views.edit_study_material,
        name='edit_study_material'
    ),
    path(
        'teacher/study-materials/<int:material_id>/delete/',
        study_views.delete_study_material,
        name='delete_study_material'
    ),

    # Protected PDF View and Download
    path(
        'study-materials/<int:material_id>/view/',
        study_views.view_study_material,
        name='view_study_material'
    ),
    path(
        'study-materials/<int:material_id>/download/',
        study_views.download_study_material,
        name='download_study_material'
    ),

    # Student Course Study Materials
    path(
        'my-courses/<int:course_id>/materials/',
        course_material_views.course_study_materials,
        name='course_study_materials'
    ),

    # Teacher Live Class Management
    path(
        'teacher/live-classes/',
        live_views.teacher_live_classes,
        name='teacher_live_classes'
    ),
    path(
        'teacher/live-classes/create/',
        live_views.create_live_class,
        name='create_live_class'
    ),
    path(
        'teacher/live-classes/<int:live_class_id>/edit/',
        live_views.edit_live_class,
        name='edit_live_class'
    ),
]
