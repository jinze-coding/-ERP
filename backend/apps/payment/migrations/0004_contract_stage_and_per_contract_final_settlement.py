import django.db.models.deletion
from django.db import migrations, models


def backfill_contract_relations(apps, schema_editor):
    PaymentRequest = apps.get_model('payment', 'PaymentRequest')
    ContractFinalSettlement = apps.get_model('payment', 'ContractFinalSettlement')
    FinalSettlement = apps.get_model('payment', 'FinalSettlement')

    for payment_request in PaymentRequest.objects.filter(contract__isnull=True).iterator():
        if payment_request.project_id:
            contract_id = payment_request.project.purchase_contract_id
            if contract_id:
                PaymentRequest.objects.filter(pk=payment_request.pk).update(
                    contract_id=contract_id,
                )

    for settlement in FinalSettlement.objects.all().iterator():
        contract_id = settlement.project.purchase_contract_id
        if contract_id:
            ContractFinalSettlement.objects.create(
                settlement_no=f'LEGACY-CFINAL-{settlement.pk}',
                project_id=settlement.project_id,
                contract_id=contract_id,
                contract_amount=settlement.contract_amount,
                received_amount=settlement.received_amount,
                paid_amount=settlement.paid_amount,
                final_amount=settlement.final_amount,
                status=settlement.status,
                remark=(
                    f'由旧尾款结算 {settlement.settlement_no} 回填；'
                    '合同取旧批次采购合同。'
                ),
            )


class Migration(migrations.Migration):

    dependencies = [
        ('contract', '0004_alter_paymentstage_unique_together_and_more'),
        ('payment', '0003_alter_paymentrequest_status'),
        ('project', '0012_trade_chain_and_project_contracts'),
    ]

    operations = [
        migrations.AddField(
            model_name='paymentrequest',
            name='contract',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='payment_requests', to='contract.contract', verbose_name='合同'),
        ),
        migrations.AddField(
            model_name='paymentrequest',
            name='payment_stage',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='payment_requests', to='contract.contractpaymentstage', verbose_name='合同付款阶段'),
        ),
        migrations.CreateModel(
            name='ContractFinalSettlement',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('settlement_no', models.CharField(max_length=50, unique=True, verbose_name='结算单号')),
                ('contract_amount', models.DecimalField(decimal_places=2, default=0, max_digits=15, verbose_name='合同金额快照')),
                ('received_amount', models.DecimalField(decimal_places=2, default=0, max_digits=15, verbose_name='已收款')),
                ('paid_amount', models.DecimalField(decimal_places=2, default=0, max_digits=15, verbose_name='已付款')),
                ('final_amount', models.DecimalField(decimal_places=2, default=0, help_text='模拟/人工确认值；D04-D08确认前不自动计算。', max_digits=15, verbose_name='尾差金额')),
                ('status', models.CharField(choices=[('pending', '待确认'), ('confirmed', '已确认'), ('settled', '已结清'), ('disputed', '有争议')], default='pending', max_length=20, verbose_name='状态')),
                ('remark', models.TextField(blank=True, verbose_name='备注')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
                ('contract', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='project_final_settlements', to='contract.contract', verbose_name='合同')),
                ('project', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='contract_final_settlements', to='project.project', verbose_name='批次')),
            ],
            options={
                'verbose_name': '分合同最终结算',
                'verbose_name_plural': '分合同最终结算',
                'ordering': ['-created_at'],
            },
        ),
        migrations.RunPython(
            backfill_contract_relations,
            migrations.RunPython.noop,
        ),
        migrations.AddConstraint(
            model_name='contractfinalsettlement',
            constraint=models.UniqueConstraint(fields=('project', 'contract'), name='uniq_contract_final_project_contract'),
        ),
    ]
