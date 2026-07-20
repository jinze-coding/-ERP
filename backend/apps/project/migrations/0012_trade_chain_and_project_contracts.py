import django.db.models.deletion
from django.db import migrations, models


def backfill_legacy_contract_links(apps, schema_editor):
    Project = apps.get_model('project', 'Project')
    ProjectContract = apps.get_model('project', 'ProjectContract')
    TradeChain = apps.get_model('project', 'TradeChain')
    TradeChainContract = apps.get_model('project', 'TradeChainContract')

    for project in Project.objects.all().iterator():
        if project.status in {'settled', 'archived'}:
            chain_status = 'completed'
        elif project.status == 'draft':
            chain_status = 'draft'
        else:
            chain_status = 'active'
        trade_chain = TradeChain.objects.create(
            chain_no=f'LEGACY-PROJECT-{project.pk}',
            name=f'历史批次 {project.project_no}'[:300],
            status=chain_status,
            remark='由旧批次采购/销售合同关系自动建立；合并到其他交易链前需业务确认。',
        )
        Project.objects.filter(pk=project.pk).update(trade_chain_id=trade_chain.pk)

        legacy_contracts = [
            ('purchase', 'legacy_purchase', project.purchase_contract_id, 1),
            ('sales', 'legacy_sale', project.sale_contract_id, 2),
        ]
        for role, source, contract_id, sequence in legacy_contracts:
            if not contract_id:
                continue
            ProjectContract.objects.get_or_create(
                project_id=project.pk,
                contract_id=contract_id,
                defaults={
                    'role': role,
                    'source': source,
                    'is_primary': True,
                },
            )
            TradeChainContract.objects.get_or_create(
                trade_chain_id=trade_chain.pk,
                contract_id=contract_id,
                defaults={'role': role, 'sequence': sequence},
            )


class Migration(migrations.Migration):

    dependencies = [
        ('contract', '0004_alter_paymentstage_unique_together_and_more'),
        ('project', '0011_project_actual_qty'),
    ]

    operations = [
        migrations.CreateModel(
            name='TradeChain',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('chain_no', models.CharField(max_length=50, unique=True, verbose_name='交易链编号')),
                ('name', models.CharField(max_length=300, verbose_name='交易链名称')),
                ('planned_qty', models.DecimalField(blank=True, decimal_places=3, max_digits=12, null=True, verbose_name='计划数量(吨)')),
                ('status', models.CharField(choices=[('draft', '草稿'), ('active', '执行中'), ('completed', '已完成'), ('cancelled', '已取消')], default='draft', max_length=20, verbose_name='状态')),
                ('remark', models.TextField(blank=True, verbose_name='备注')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
            ],
            options={
                'verbose_name': '交易链',
                'verbose_name_plural': '交易链',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddField(
            model_name='project',
            name='trade_chain',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='projects', to='project.tradechain', verbose_name='交易链'),
        ),
        migrations.CreateModel(
            name='TradeChainContract',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('role', models.CharField(choices=[('purchase', '采购'), ('sales', '销售'), ('railway_logistics', '铁路物流'), ('road_logistics', '汽车物流'), ('processing', '加工'), ('customs_service', '报关/代办'), ('other', '其他')], default='other', max_length=30, verbose_name='合同角色')),
                ('sequence', models.PositiveIntegerField(default=1, verbose_name='链路顺序')),
                ('remark', models.TextField(blank=True, verbose_name='备注')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('contract', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='trade_chain_links', to='contract.contract', verbose_name='合同')),
                ('trade_chain', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='contract_links', to='project.tradechain', verbose_name='交易链')),
            ],
            options={
                'verbose_name': '交易链合同关系',
                'verbose_name_plural': '交易链合同关系',
                'ordering': ['trade_chain', 'sequence', 'id'],
            },
        ),
        migrations.CreateModel(
            name='ProjectContract',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('role', models.CharField(choices=[('purchase', '采购'), ('sales', '销售'), ('railway_logistics', '铁路物流'), ('road_logistics', '汽车物流'), ('processing', '加工'), ('customs_service', '报关/代办'), ('other', '其他')], default='other', max_length=30, verbose_name='合同角色')),
                ('planned_qty', models.DecimalField(blank=True, decimal_places=3, max_digits=12, null=True, verbose_name='本批计划数量(吨)')),
                ('planned_amount', models.DecimalField(blank=True, decimal_places=2, max_digits=15, null=True, verbose_name='本批计划金额')),
                ('is_primary', models.BooleanField(default=False, verbose_name='是否主合同')),
                ('source', models.CharField(choices=[('manual', '人工维护'), ('legacy_purchase', '旧采购合同回填'), ('legacy_sale', '旧销售合同回填')], default='manual', max_length=30, verbose_name='关系来源')),
                ('remark', models.TextField(blank=True, verbose_name='备注')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('contract', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='project_links', to='contract.contract', verbose_name='合同')),
                ('project', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='contract_links', to='project.project', verbose_name='批次')),
            ],
            options={
                'verbose_name': '批次合同关系',
                'verbose_name_plural': '批次合同关系',
                'ordering': ['project', 'role', 'id'],
            },
        ),
        migrations.AddConstraint(
            model_name='tradechaincontract',
            constraint=models.UniqueConstraint(fields=('trade_chain', 'contract'), name='uniq_trade_chain_contract'),
        ),
        migrations.AddConstraint(
            model_name='projectcontract',
            constraint=models.UniqueConstraint(fields=('project', 'contract'), name='uniq_project_contract'),
        ),
        migrations.RunPython(
            backfill_legacy_contract_links,
            migrations.RunPython.noop,
        ),
    ]
