from django.db import migrations


def remove_all_non_admin_wildcards(apps, schema_editor):
    Role = apps.get_model('system', 'Role')
    for role in Role.objects.exclude(code='system_admin').only('id', 'permissions'):
        permissions = role.permissions
        if not isinstance(permissions, list) or '*' not in permissions:
            continue
        role.permissions = [permission for permission in permissions if permission != '*']
        role.save(update_fields=['permissions'])


class Migration(migrations.Migration):
    dependencies = [
        ('system', '0002_cleanup_non_admin_wildcards'),
    ]

    operations = [
        migrations.RunPython(
            remove_all_non_admin_wildcards,
            migrations.RunPython.noop,
        ),
    ]
