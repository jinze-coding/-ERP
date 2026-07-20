import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('logistics', '0005_alter_transporttask_status'),
        ('project', '0012_trade_chain_and_project_contracts'),
    ]

    operations = [
        migrations.AddField(
            model_name='railwayplan',
            name='train_group',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='railway_plans', to='project.traingroup', verbose_name='列车组'),
        ),
    ]
