import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('project', '0012_trade_chain_and_project_contracts'),
        ('quality', '0004_inspectionresult_adjustment_remark_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='inspectionrequest',
            name='train_group',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='inspection_requests', to='project.traingroup', verbose_name='列车组'),
        ),
    ]
