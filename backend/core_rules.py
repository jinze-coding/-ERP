"""
核心业务规则校验
所有状态流转和业务操作需通过此处校验
"""
from decimal import Decimal
from django.db.models import Q


class ContractRules:
    """10.1 合同规则"""

    @staticmethod
    def can_cancel(contract):
        """
        规则5：合同作废前，需校验是否已有下游批次、结算、付款记录
        """
        from apps.project.models import Project
        from apps.settlement.models import PurchaseSettlement, SalesSettlement
        from apps.payment.models import PaymentRequest

        has_projects = Project.objects.filter(
            Q(purchase_contract=contract) | Q(sale_contract=contract)
        ).exists()

        has_settlements = PurchaseSettlement.objects.filter(contract=contract).exists() or \
                          SalesSettlement.objects.filter(contract=contract).exists()

        has_payments = PaymentRequest.objects.filter(contract=contract).exists()

        if has_projects:
            raise ValueError(f"合同{contract.contract_no}已有关联批次，不允许作废")
        if has_settlements:
            raise ValueError(f"合同{contract.contract_no}已有结算记录，不允许作废")
        if has_payments:
            raise ValueError(f"合同{contract.contract_no}已有付款记录，不允许作废")


class ProjectRules:
    """10.2 批次规则"""

    @staticmethod
    def require_purchase_contract(project):
        """规则3：批次必须关联采购合同"""
        if not project.purchase_contract_id:
            raise ValueError("批次必须关联采购合同")

    @staticmethod
    def require_sale_contract_if_configured(project):
        """规则4：是否强制关联销售合同，由系统参数控制"""
        from apps.system.models import SystemConfig
        require = SystemConfig.objects.filter(key='project_require_sale_contract', is_active=True).exists()
        if require and not project.sale_contract_id:
            raise ValueError("系统配置要求批次必须关联销售合同")

    @staticmethod
    def can_settle(project):
        """规则5：异常批次不可直接结算，必须先关闭异常"""
        from apps.project.models import ProjectException
        open_exceptions = ProjectException.objects.filter(
            project=project,
            status__in=['reported', 'handling']
        ).exists()
        if open_exceptions:
            raise ValueError(f"批次{project.project_no}存在未关闭异常，必须先处理异常才能结算")

    @staticmethod
    def can_change_status(project, new_status):
        """规则：批次关键时间节点自动记录"""
        from apps.project.models import ProjectStatus, ProjectStatusHistory
        # 自动记录时间节点
        if new_status == ProjectStatus.DEPARTED and not project.actual_departure_date:
            from django.utils import timezone
            project.actual_departure_date = timezone.now().date()
        if new_status == ProjectStatus.ARRIVED and not project.actual_arrival_date:
            from django.utils import timezone
            project.actual_arrival_date = timezone.now().date()


class CertificateRules:
    """10.3 单证规则"""

    @staticmethod
    def can_submit_for_approval(cert_record):
        """
        规则2：必传单证未上传，不允许提交审核
        """
        if cert_record.is_required and not cert_record.file_path:
            raise ValueError(f"必传单证[{cert_record.get_cert_type_display()}]未上传，不允许提交审核")

    @staticmethod
    def require_reason_on_reject(cert_record, remark):
        """规则4：单证驳回必须填写原因"""
        if not remark or not remark.strip():
            raise ValueError("单证驳回必须填写原因")

    @staticmethod
    def check_certificates_approved(project, exclude_types=None):
        """
        规则3：必传单证未审核通过，不允许触发付款/请车/卸货
        返回未通过的必传单证列表；空列表=全部通过
        """
        from apps.certificate.models import CertificateRecord, CertificateStatus
        qs = CertificateRecord.objects.filter(
            project=project,
            is_required=True,
        ).exclude(status__in=[CertificateStatus.APPROVED, CertificateStatus.NOT_UPLOADED])
        if exclude_types:
            qs = qs.exclude(cert_type__in=exclude_types)
        return list(qs)


class PaymentRules:
    """10.4 付款规则"""

    @staticmethod
    def calc_prepay_amount(project, payment_type='prepay'):
        """
        规则1/2：计算预付款金额
        - 采购合同（买向卖）：第一买家向卖方支付全额*prepay_ratio%
        - 销售合同（卖向买方）：第二买家向第一买家支付全额*prepay_ratio%
        payment_type: 'prepay'=我方预付供应商 / 'advance'=客户预付我方
        """
        from decimal import Decimal
        contract = None
        if payment_type == 'prepay' and project.purchase_contract:
            contract = project.purchase_contract
        elif payment_type == 'advance' and project.sale_contract:
            contract = project.sale_contract
        if not contract:
            return None
        ratio = Decimal(str(contract.prepay_ratio or 80))
        amount = Decimal(str(contract.total_amount or 0))
        return amount * ratio / Decimal('100')

    @staticmethod
    def check_certificate_approved(payment_request):
        """
        规则4：单证审核通过后，才允许付款申请提交审批
        """
        from apps.certificate.models import CertificateRecord, CertificateStatus
        project = payment_request.project
        if not project:
            return
        unapproved = CertificateRecord.objects.filter(
            project=project,
            is_required=True,
        ).exclude(status__in=[CertificateStatus.APPROVED, CertificateStatus.NOT_UPLOADED]).count()
        if unapproved > 0:
            raise ValueError(f"还有{unapproved}项必传单证未审核通过，不允许提交付款申请")

    @staticmethod
    def cannot_exceed_payable(payment_request, pay_amount):
        """
        规则5：已付款金额不可超过可付款金额（申请金额）
        """
        from decimal import Decimal
        from apps.payment.models import PaymentRecord
        payable = Decimal(str(payment_request.amount))
        already_paid = sum(
            Decimal(str(r.amount))
            for r in PaymentRecord.objects.filter(request=payment_request)
        )
        if already_paid + Decimal(str(pay_amount)) > payable:
            raise ValueError(
                f"已付款{already_paid} + 本次{pay_amount} = 超过申请金额{payable}"
            )

    @staticmethod
    def require_bank_flow_on_payment(payment_request, bank_flow_no):
        """
        规则6：所有款项需保留银行流水号或付款凭证
        """
        if not bank_flow_no or not bank_flow_no.strip():
            raise ValueError("付款必须填写银行流水号或付款凭证")

    @staticmethod
    def calc_tail_amount(settlement):
        """
        规则3：尾款按质检结果、税率、奖惩规则自动调整
        尾差金额 = 合同总额 - 已收预付款 - 已付预付款 - 质检扣款 + 奖励 - 处罚
        """
        from decimal import Decimal
        project = settlement.project
        if not project:
            return settlement.final_amount
        contract = project.purchase_contract
        if not contract:
            return settlement.final_amount

        contract_amount = Decimal(str(contract.total_amount or 0))

        received = sum(
            Decimal(str(r.amount))
            for r in project.receivable_records.all()
        )
        paid = sum(
            Decimal(str(r.amount))
            for r in project.payment_records.all()
        )
        deduction = Decimal('0')
        penalty = Decimal('0')
        try:
            from apps.quality.models import QualityResult
            qr = QualityResult.objects.filter(project=project).first()
            if qr and qr.deduction_amount:
                deduction = Decimal(str(qr.deduction_amount))
            from apps.contract.models import RewardPunishmentTemplate
            rp = RewardPunishmentTemplate.objects.filter(is_active=True).first()
            if rp:
                penalty = Decimal(str(rp.penalty_amount or 0))
        except Exception:
            pass

        tail = contract_amount - received - paid - deduction - penalty
        settlement.final_amount = tail
        return tail



class VehicleRequestRules:
    """10.5 请车规则"""

    @staticmethod
    def can_submit(request):
        """
        规则1：以下条件全部满足，系统才允许请车
        - 单证齐全
        - 单证审核通过
        - 预付款到位
        - 到站/到货信息明确
        - 卸货条件满足
        - 卸货地点明确
        """
        from apps.certificate.models import CertificateRecord, CertificateStatus
        from apps.payment.models import PaymentRequest, PaymentStatus
        from apps.handling.models import UnloadingCondition, ArrivalNotice
        project = request.project

        # 1. 单证齐全 + 审核通过
        if project:
            unapproved = CertificateRecord.objects.filter(
                project=project,
                is_required=True,
            ).exclude(status__in=[CertificateStatus.APPROVED, CertificateStatus.NOT_UPLOADED]).count()
            if unapproved > 0:
                raise ValueError(f"还有{unapproved}项必传单证未审核通过，不允许请车")

        # 2. 预付款到位（有已付款记录）
        if project and project.purchase_contract_id:
            has_prepay = PaymentRequest.objects.filter(
                project=project,
                payment_type='prepay',
                status=PaymentStatus.PAID,
            ).exists()
            if not has_prepay:
                raise ValueError("预付款未到位，不允许请车")

        # 3. 到站/到货信息明确（有到站通知或到站计划）
        if project:
            has_arrival = (
                ArrivalNotice.objects.filter(project=project).exists() or
                project.arrival_station
            )
            if not has_arrival:
                raise ValueError("到站/到货信息不明确，不允许请车")

        # 4. 卸货条件满足（卸货条件检查已通过）
        if project:
            has_condition = UnloadingCondition.objects.filter(
                project=project,
                status='approved',
            ).exists()
            if not has_condition:
                raise ValueError("卸货条件未满足，不允许请车")

        # 5. 卸货地点明确
        if project and not project.unload_place:
            raise ValueError("卸货地点不明确，不允许请车")

    @staticmethod
    def get_approval_flow(request):
        """
        规则2：请车申请可配置审批流
        返回审批流配置（可扩展为 ApprovalFlow 表查询）
        默认：提交人 -> 调度主管 -> 调度经理
        """
        return ['调度主管', '调度经理']

    @staticmethod
    def auto_generate_task(request):
        """
        规则3：请车通过后可自动生成派车任务
        返回 TransportTask 实例（不保存，由调用方保存）
        """
        from apps.logistics.models import TransportTask, TransportTaskStatus
        from apps.project.models import ProjectStatus
        task = TransportTask(
            request_no=f"TT-{request.request_no}",
            project=request.project,
            origin_site=request.project.purchase_contract.departure_place if request.project and request.project.purchase_contract_id else None,
            destination_site=request.project.arrival_station if request.project else None,
            unload_place=request.project.unload_place if request.project else '',
            cargo_description=request.cargo_description,
            cargo_weight=request.cargo_weight,
            required_date=request.required_date,
            status=TransportTaskStatus.PENDING_ASSIGN,
        )
        return task




class HandlingRules:
    """10.6 装卸规则"""

    @staticmethod
    def require_loading_plan(project):
        """
        规则1：装车执行前必须存在装车计划
        """
        if not project:
            return
        from apps.handling.models import LoadingPlan
        if not LoadingPlan.objects.filter(project=project).exists():
            raise ValueError("不存在装车计划，不允许开始装货")

    @staticmethod
    def check_unloading_conditions(project):
        """
        规则2：卸货执行前必须通过卸货条件检查
        """
        if not project:
            return
        from apps.handling.models import UnloadingCondition
        pending = UnloadingCondition.objects.filter(
            notice__project=project,
            check_result__in=['pending', 'fail']
        ).count()
        if pending > 0:
            raise ValueError(f"还有{pending}项卸货条件未通过，不允许开始卸货")

    @staticmethod
    def require_scene_photos(scene_photos):
        """
        规则3：卸货完成前必须采集现场照片
        """
        if not scene_photos or len(scene_photos) == 0:
            raise ValueError("必须采集现场照片才能确认卸货完成")

    @staticmethod
    def require_receiver_signer(receiver_signer):
        """
        规则4：收货签字后确认卸货完成
        """
        if not receiver_signer or not receiver_signer.strip():
            raise ValueError("必须收货方签字后才能确认卸货完成")


class SettlementRules:
    """10.9 结算规则"""

    @staticmethod
    def recalculate_purchase(settlement):
        """
        规则2：采购结算金额 = 结算净重 × 基础单价 + 奖励 - 扣罚 + 税额调整 ± 其他项
        规则4：尾款 = 最终结算金额 - 已付预付款 - 已调整金额
        """
        from decimal import Decimal
        project = settlement.project

        # 结算净重（来自过磅汇总）
        net_qty = Decimal(str(project.actual_qty if project and hasattr(project, 'actual_qty') and project.actual_qty else (settlement.settlement_qty or 0)))

        # 基础单价（从采购合同读取）
        unit_price = Decimal('0')
        if project and project.purchase_contract:
            unit_price = Decimal(str(project.purchase_contract.unit_price or 0))

        # 结算金额 = 净重 × 单价
        settlement_amount = net_qty * unit_price

        # 税额（从合同税率模板计算）
        tax_amount = Decimal('0')
        if project and project.purchase_contract:
            tax_template = getattr(project.purchase_contract, 'tax_template', None)
            if tax_template:
                tax_rate = Decimal(str(tax_template.get('rate', 0)))
                tax_amount = settlement_amount * tax_rate / Decimal('100')

        # 奖励/扣罚（从质检结果汇总）
        from apps.quality.models import InspectionResult
        reward = Decimal('0')
        penalty = Decimal('0')
        deduction = Decimal('0')
        if project:
            results = InspectionResult.objects.filter(
                sample__project=project,
                status__in=['recorded', 'verified', 'confirmed']
            )
            reward = sum(Decimal(str(r.reward_amount or 0)) for r in results)
            penalty = sum(Decimal(str(r.penalty_amount or 0)) for r in results)
            deduction = sum(Decimal(str(r.deduction_amount or 0)) for r in results)

        # 附加费/其他项（从奖惩结算汇总）
        from apps.settlement.models import RewardPunishmentSettlement, TaxAdjustment
        rp_amount = Decimal('0')
        tax_adj = Decimal('0')
        if project:
            rp_amount = sum(
                Decimal(str(rp.amount or 0))
                for rp in RewardPunishmentSettlement.objects.filter(project=project, status='confirmed')
            )
            tax_adj = sum(
                Decimal(str(t.tax_difference or 0))
                for t in TaxAdjustment.objects.filter(project=project, status='confirmed')
            )

        # 结算总额 = 结算金额 + 税额 + 附加费 + 奖励 - 扣罚 + 税额调整
        settlement.total_amount = settlement_amount + tax_amount + Decimal(str(settlement.surcharge or 0)) + reward - penalty - deduction + tax_adj
        settlement.settlement_amount = settlement_amount
        settlement.tax_amount = tax_amount
        settlement.deduction_amount = deduction

        # 尾款 = 结算总额 - 已付预付款
        already_paid = Decimal(str(settlement.already_paid_amount or 0))
        # 已调整金额（含奖惩结算）
        total_adjusted = rp_amount + tax_adj
        settlement.tail_amount = settlement.total_amount - already_paid - total_adjusted

        return settlement

    @staticmethod
    def recalculate_sale(settlement):
        """
        规则3：销售结算金额 = 结算净重 × 基础单价 + 奖励 - 扣罚 + 税额调整 ± 其他项
        规则4：尾款 = 最终结算金额 - 已收预收款 - 已调整金额
        """
        from decimal import Decimal
        project = settlement.project

        net_qty = Decimal(str(project.actual_qty if project and hasattr(project, 'actual_qty') and project.actual_qty else (settlement.settlement_qty or 0)))

        unit_price = Decimal('0')
        if project and project.sale_contract:
            unit_price = Decimal(str(project.sale_contract.unit_price or 0))

        settlement_amount = net_qty * unit_price

        tax_amount = Decimal('0')
        if project and project.sale_contract:
            tax_template = getattr(project.sale_contract, 'tax_template', None)
            if tax_template:
                tax_rate = Decimal(str(tax_template.get('rate', 0)))
                tax_amount = settlement_amount * tax_rate / Decimal('100')

        from apps.quality.models import InspectionResult
        reward = Decimal('0')
        penalty = Decimal('0')
        deduction = Decimal('0')
        if project:
            results = InspectionResult.objects.filter(
                sample__project=project,
                status__in=['recorded', 'verified', 'confirmed']
            )
            reward = sum(Decimal(str(r.reward_amount or 0)) for r in results)
            penalty = sum(Decimal(str(r.penalty_amount or 0)) for r in results)
            deduction = sum(Decimal(str(r.deduction_amount or 0)) for r in results)

        from apps.settlement.models import RewardPunishmentSettlement, TaxAdjustment
        rp_amount = Decimal('0')
        tax_adj = Decimal('0')
        if project:
            rp_amount = sum(
                Decimal(str(rp.amount or 0))
                for rp in RewardPunishmentSettlement.objects.filter(project=project, status='confirmed')
            )
            tax_adj = sum(
                Decimal(str(t.tax_difference or 0))
                for t in TaxAdjustment.objects.filter(project=project, status='confirmed')
            )

        settlement.total_amount = settlement_amount + tax_amount + Decimal(str(settlement.surcharge or 0)) + reward - penalty - deduction + tax_adj
        settlement.settlement_amount = settlement_amount
        settlement.tax_amount = tax_amount
        settlement.deduction_amount = deduction

        already_received = Decimal(str(settlement.already_paid_amount or 0))
        total_adjusted = rp_amount + tax_adj
        settlement.tail_amount = settlement.total_amount - already_received - total_adjusted

        return settlement


