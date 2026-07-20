from django.db import migrations


def remove_non_admin_wildcards(apps, schema_editor):
    Role = apps.get_model('system', 'Role')
    for role in Role.objects.exclude(code='system_admin').only('id', 'permissions'):
        if role.permissions == ['*']:
            role.permissions = []
            role.save(update_fields=['permissions'])


class Migration(migrations.Migration):
    dependencies = [
        ('system', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(remove_non_admin_wildcards, migrations.RunPython.noop),
    ]
