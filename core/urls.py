
from django.urls import path

from . import views
from . import study_material_views as study_views
from . import course_study_material_views as course_material_views
from . import live_class_views as live_views
from . import account_views
from . import teacher_notice_views as notice_views
from . import teacher_exam_views as exam_views
from . import teacher_management_views as lesson_views


urlpatterns = [
    path('', views.home, name='home'),
    path('courses/', views.available_courses, name='available_courses'),
    path('courses/<int:course_id>/', views.course_detail, name='course_detail'),

    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),

    path(
        'teacher/change-password/',
        account_views.teacher_change_password,
        name='teacher_change_password'
    ),

    path('attendance/teacher/', views.teacher_attendance, name='teacher_attendance'),
    path('attendance/student/', views.student_attendance, name='student_attendance'),

    path('payment/<int:enrollment_id>/', views.course_payment, name='course_payment'),

    path('my-courses/<int:course_id>/continue/', views.continue_learning, name='continue_learning'),
    path('my-courses/<int:course_id>/lessons/', views.course_lessons, name='course_lessons'),
    path('my-lessons/<int:lesson_id>/complete/', views.mark_lesson_completed, name='mark_lesson_completed'),

    # Teacher Recorded Lessons
    path('teacher/course-lessons/', lesson_views.teacher_course_lessons, name='teacher_course_lessons'),
    path('teacher/course-lessons/add/', lesson_views.add_teacher_course_lesson, name='add_teacher_course_lesson'),
    path('teacher/course-lessons/<int:lesson_id>/edit/', lesson_views.edit_teacher_course_lesson, name='edit_teacher_course_lesson'),

    # Study Materials
    path('teacher/study-materials/', study_views.teacher_study_materials, name='teacher_study_materials'),
    path('teacher/study-materials/add/', study_views.add_study_material, name='add_study_material'),
    path('teacher/study-materials/<int:material_id>/edit/', study_views.edit_study_material, name='edit_study_material'),
    path('teacher/study-materials/<int:material_id>/delete/', study_views.delete_study_material, name='delete_study_material'),
    path('study-materials/<int:material_id>/view/', study_views.view_study_material, name='view_study_material'),
    path('study-materials/<int:material_id>/download/', study_views.download_study_material, name='download_study_material'),
    path('my-courses/<int:course_id>/materials/', course_material_views.course_study_materials, name='course_study_materials'),

    # Live Classes
    path('teacher/live-classes/', live_views.teacher_live_classes, name='teacher_live_classes'),
    path('teacher/live-classes/create/', live_views.create_live_class, name='create_live_class'),
    path('teacher/live-classes/<int:live_class_id>/edit/', live_views.edit_live_class, name='edit_live_class'),

    # Teacher Exams and Results
    path('teacher/exams/', exam_views.teacher_exams, name='teacher_exams'),
    path('teacher/exams/add/', exam_views.add_teacher_exam, name='add_teacher_exam'),
    path('teacher/exams/<int:exam_id>/edit/', exam_views.edit_teacher_exam, name='edit_teacher_exam'),
    path('teacher/exams/<int:exam_id>/results/', exam_views.teacher_exam_results, name='teacher_exam_results'),
    path('teacher/exams/<int:exam_id>/results/add/', exam_views.add_teacher_result, name='add_teacher_result'),
    path('teacher/results/<int:result_id>/edit/', exam_views.edit_teacher_result, name='edit_teacher_result'),

    # Teacher Notices
    path('teacher/notices/', notice_views.teacher_notices, name='teacher_notices'),
    path('teacher/notices/add/', notice_views.add_teacher_notice, name='add_teacher_notice'),
    path('teacher/notices/<int:notice_id>/edit/', notice_views.edit_teacher_notice, name='edit_teacher_notice'),
    path('teacher/notices/<int:notice_id>/delete/', notice_views.delete_teacher_notice, name='delete_teacher_notice'),
]
