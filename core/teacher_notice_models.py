from django.conf import settings
from django.db import models


class TeacherNotice(models.Model):
    course = models.ForeignKey(
        "core.Course",
        on_delete=models.CASCADE,
        related_name="teacher_notices",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teacher_notices",
    )

    title = models.CharField(max_length=200)

    description = models.TextField()

    publish_date = models.DateTimeField(auto_now_add=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-publish_date"]
        verbose_name = "Teacher Notice"
        verbose_name_plural = "Teacher Notices"

    def __str__(self):
        return f"{self.title} - {self.course.title}"