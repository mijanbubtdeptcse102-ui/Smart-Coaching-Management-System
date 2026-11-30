
from django.db import migrations, models


def approve_existing_students(apps, schema_editor):
    Student = apps.get_model('core', 'Student')
    Student.objects.all().update(admission_status='Approved')


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0021_liveclass'),
    ]

    operations = [
        migrations.AddField(
            model_name='student',
            name='admission_status',
            field=models.CharField(
                choices=[
                    ('Pending', 'Pending'),
                    ('Approved', 'Approved'),
                    ('Rejected', 'Rejected'),
                ],
                default='Pending',
                max_length=10
            ),
        ),
        migrations.RunPython(
            approve_existing_students,
            migrations.RunPython.noop
        ),
    ]
