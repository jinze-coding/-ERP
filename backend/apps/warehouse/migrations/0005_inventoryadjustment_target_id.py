from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('warehouse', '0004_inventoryadjustment_approver_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='inventoryadjustment',
            name='target_id',
            field=models.PositiveBigIntegerField(blank=True, null=True, verbose_name='目标库存记录ID'),
        ),
    ]
