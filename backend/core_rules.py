"""
核心业务规则校验
所有状态流转和业务操作需通过此处校验
"""
import json
import re
from decimal import Decimal
from django.db.models import Q


class ContractRules:
    """10.1 合同规则"""

    @staticmethod
    def can_cancel(contract):
        """
        规则5：合同作废前，需校验是否已有下游批次、结算、付款记录
        """
        from apps.project.models import Project, ProjectContract, TradeChainContract
        from apps.settlement.models import PurchaseSettlement, SalesSettlement
        from apps.payment.models import ContractFinalSettlement, PaymentRequest

        has_projects = Project.objects.filter(
            Q(purchase_contract=contract) | Q(sale_contract=contract)
        ).exists() or ProjectContract.objects.filter(contract=contract).exists()

        has_trade_chains = TradeChainContract.objects.filter(
            contract=contract,
        ).exists()

        has_settlements = PurchaseSettlement.objects.filter(contract=contract).exists() or \
                          SalesSettlement.objects.filter(contract=contract).exists() or \
                          ContractFinalSettlement.objects.filter(contract=contract).exists()

        # 同时覆盖当前直接合同/付款阶段关系和旧批次采购、销售外键；
        # ProjectContract 是多合同批次的权威关系，不能只检查旧外键。
        has_payments = PaymentRequest.objects.filter(
            Q(contract=contract)
            | Q(payment_stage__contract=contract)
            | Q(project__purchase_contract=contract)
            | Q(project__sale_contract=contract)
            | Q(project__contract_links__contract=contract)
        ).exists()

        if has_projects:
            raise ValueError(f"合同{contract.contract_no}已有关联批次，不允许作废")
        if has_trade_chains:
            raise ValueError(f"合同{contract.contract_no}已关联交易链，不允许作废")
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
        ).exclude(status__in=[
            CertificateStatus.APPROVED,
            CertificateStatus.ARCHIVED,
        ])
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
        ).exclude(status__in=[
            CertificateStatus.APPROVED,
            CertificateStatus.ARCHIVED,
        ]).count()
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
        from apps.quality.models import InspectionResult

        quality_results = InspectionResult.objects.filter(
            sample__project=project,
            status__in=['recorded', 'verified'],
        )
        deduction = sum(
            (Decimal(str(result.deduction_amount or 0)) for result in quality_results),
            Decimal('0'),
        )
        reward = sum(
            (Decimal(str(result.reward_amount or 0)) for result in quality_results),
            Decimal('0'),
        )
        penalty = sum(
            (Decimal(str(result.penalty_amount or 0)) for result in quality_results),
            Decimal('0'),
        )

        tail = contract_amount - received - paid - deduction + reward - penalty
        settlement.contract_amount = contract_amount
        settlement.received_amount = received
        settlement.paid_amount = paid
        settlement.final_amount = tail
        return tail



class VehicleRequestRules:
    """10.5 请车规则"""

    @staticmethod
    def readiness(request):
        """返回确定性阻断项和 D04/D11 未确认口径提示。"""
        from apps.certificate.models import CertificateRecord, CertificateStatus
        from apps.payment.models import PaymentRequest, PaymentStatus

        blockers = []
        warnings = []
        project = request.project
        if not project:
            blockers.append('请车申请必须关联批次')
            return {'blockers': blockers, 'warnings': warnings, 'can_submit': False}
        if request.request_type == 'highway' and not request.train_group_id:
            blockers.append('汽车请车申请必须关联列车组')
        if not request.requested_trip_count or request.requested_trip_count < 1:
            blockers.append('计划趟次数必须为正整数')
        try:
            VehicleRequestRules.resolve_sites(request)
        except ValueError as exc:
            blockers.append(str(exc))

        unapproved = CertificateRecord.objects.filter(
            project=project,
            is_required=True,
        ).exclude(status__in=[
            CertificateStatus.APPROVED,
            CertificateStatus.ARCHIVED,
        ]).count()
        if unapproved:
            warnings.append({
                'code': 'documents_unconfirmed',
                'message': f'当前有{unapproved}项必传单证未审核或归档；D11未确认，仅提示人工核对。',
                'blocking': False,
            })
        if project.purchase_contract_id:
            has_prepay = PaymentRequest.objects.filter(
                project=project,
                payment_type='prepay',
                status=PaymentStatus.PAID,
            ).exists()
            if not has_prepay:
                warnings.append({
                    'code': 'payment_unconfirmed',
                    'message': '未找到已完成预付款；D04未确认，仅提示人工核对。',
                    'blocking': False,
                })
        return {
            'blockers': blockers,
            'warnings': warnings,
            'can_submit': not blockers,
        }

    @staticmethod
    def can_submit(request):
        readiness = VehicleRequestRules.readiness(request)
        if readiness['blockers']:
            raise ValueError('；'.join(readiness['blockers']))

    @staticmethod
    def resolve_sites(request):
        from apps.partner.models import Site

        project = request.project
        if not project:
            raise ValueError("请车申请必须关联批次")

        def resolve_site(label, field_label, preferred=None):
            if preferred is not None:
                return preferred
            label = (label or '').strip()
            if not label:
                raise ValueError(f"{field_label}未关联物流站点")
            matches = Site.objects.filter(
                Q(name__iexact=label) | Q(address__iexact=label)
            ).order_by('pk')
            count = matches.count()
            if count == 0:
                raise ValueError(f"{field_label}[{label}]未在站点基础资料中找到")
            if count > 1:
                raise ValueError(f"{field_label}[{label}]匹配到多个站点，请先整理基础资料")
            return matches.first()

        origin_label = request.pickup_address or (
            request.contract.departure_place if request.contract_id else ''
        )
        origin_site = resolve_site(origin_label, '装货地')
        destination_site = resolve_site(
            request.delivery_address or project.unload_place,
            '卸货地',
        )
        return origin_site, destination_site

    @staticmethod
    def get_approval_flow(request):
        """
        规则2：请车申请可配置审批流
        返回审批流配置（可扩展为 ApprovalFlow 表查询）
        默认：提交人 -> 调度主管 -> 调度经理
        """
        return ['调度主管', '调度经理']

    @staticmethod
    def auto_generate_task(request, sequence=1):
        """
        规则3：请车通过后可自动生成派车任务
        返回 TransportTask 实例（不保存，由调用方保存）
        """
        from apps.common.api_utils import generate_business_no
        from apps.logistics.models import TransportTask, TransportTaskStatus

        project = request.project
        if not project:
            raise ValueError("请车申请必须关联批次")
        origin_site, destination_site = VehicleRequestRules.resolve_sites(request)
        task = TransportTask(
            task_no=generate_business_no('TSK'),
            contract=request.contract or project.purchase_contract,
            project=project,
            source_request=request,
            train_group=request.train_group,
            transport_mode=request.request_type,
            request_sequence=sequence,
            origin_site=origin_site,
            destination_site=destination_site,
            load_place=request.pickup_address or origin_site.name,
            unload_place=request.delivery_address or project.unload_place,
            cargo_description=request.cargo_description,
            cargo_weight=request.cargo_weight,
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
    def check_unloading_conditions(project, notice=None):
        """
        规则2：卸货执行前必须通过卸货条件检查
        """
        if not project:
            return
        from apps.handling.models import UnloadingCondition
        queryset = UnloadingCondition.objects.filter(notice__project=project)
        if notice is not None:
            queryset = queryset.filter(notice=notice)
        pending = queryset.filter(check_result__in=['pending', 'fail']).count()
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
    def _parse_tax_rate(raw_value):
        """解析 Contract.tax_template 当前的字符串存储格式。

        兼容历史 JSON（{"rate": 13}）、纯数字和带百分号的名称；
        无法识别时明确拒绝重算，避免静默以0税率继续。
        """
        if raw_value in (None, ''):
            return Decimal('0')
        if isinstance(raw_value, dict):
            candidate = raw_value.get('rate', raw_value.get('tax_rate', 0))
        else:
            text = str(raw_value).strip()
            try:
                parsed = json.loads(text)
            except (TypeError, ValueError, json.JSONDecodeError):
                parsed = None
            if isinstance(parsed, dict):
                candidate = parsed.get('rate', parsed.get('tax_rate', 0))
            elif isinstance(parsed, (int, float)):
                candidate = parsed
            else:
                percent_match = re.search(r'(-?\d+(?:\.\d+)?)\s*%', text)
                candidate = percent_match.group(1) if percent_match else text
        try:
            rate = Decimal(str(candidate))
        except (TypeError, ValueError, ArithmeticError) as exc:
            raise ValueError("合同税率模板无法解析，请使用如 {\"rate\": 13} 的格式") from exc
        if rate < 0 or rate > 100:
            raise ValueError("合同税率必须在0到100之间")
        return rate

    @staticmethod
    def recalculate_purchase(settlement):
        """
        规则2：采购结算金额 = 结算净重 × 基础单价 + 奖励 - 扣罚 + 税额调整 ± 其他项
        规则4：尾款 = 调整后应付金额 - 已付金额
        """
        from decimal import Decimal
        project = settlement.project

        # 结算净重（来自过磅汇总）
        net_qty = Decimal(str(project.actual_qty if project and hasattr(project, 'actual_qty') and project.actual_qty else (settlement.settlement_qty or 0)))

        # 基础单价（从采购合同读取）
        unit_price = Decimal('0')
        contract = settlement.contract or (project.purchase_contract if project else None)
        if contract:
            unit_price = Decimal(str(contract.unit_price or 0))

        # 结算金额 = 净重 × 单价
        settlement_amount = net_qty * unit_price

        # 税额（从合同税率模板计算）
        tax_amount = Decimal('0')
        if contract:
            tax_rate = SettlementRules._parse_tax_rate(contract.tax_template)
            tax_amount = settlement_amount * tax_rate / Decimal('100')

        # 奖励/扣罚（从质检结果汇总）
        from apps.quality.models import InspectionResult
        reward = Decimal('0')
        penalty = Decimal('0')
        deduction = Decimal('0')
        if project:
            results = InspectionResult.objects.filter(
                sample__project=project,
                status__in=['recorded', 'verified']
            )
            reward = sum(Decimal(str(r.reward_amount or 0)) for r in results)
            penalty = sum(Decimal(str(r.penalty_amount or 0)) for r in results)
            deduction = sum(Decimal(str(r.deduction_amount or 0)) for r in results)

        # 已确认奖惩和税额调整按类型带符号计入最终金额。
        from apps.settlement.models import RewardPunishmentSettlement, TaxAdjustment
        rp_amount = Decimal('0')
        tax_adj = Decimal('0')
        if project:
            rp_amount = sum(
                (
                    abs(Decimal(str(rp.amount or 0)))
                    if rp.settlement_type == 'reward'
                    else -abs(Decimal(str(rp.amount or 0)))
                )
                for rp in RewardPunishmentSettlement.objects.filter(project=project, status='confirmed')
            )
            tax_adj = sum(
                (
                    abs(Decimal(str(t.tax_difference or 0)))
                    if t.adjustment_type == 'increase'
                    else -abs(Decimal(str(t.tax_difference or 0)))
                )
                for t in TaxAdjustment.objects.filter(project=project, status='confirmed')
            )

        # 结算总额 = 基础金额 + 税额 + 附加费 + 质检奖惩 + 已确认奖惩 ± 税额调整
        settlement.total_amount = (
            settlement_amount + tax_amount + Decimal(str(settlement.surcharge or 0))
            + reward - penalty - deduction + rp_amount + tax_adj
        )
        settlement.settlement_amount = settlement_amount
        settlement.tax_amount = tax_amount
        settlement.deduction_amount = deduction
        settlement.final_amount = settlement.total_amount

        # 尾款 = 最终结算金额 - 已付金额。调整已包含在最终金额中，不再二次扣减。
        already_paid = Decimal(str(settlement.already_paid_amount or 0))
        settlement.tail_amount = settlement.final_amount - already_paid

        return settlement

    @staticmethod
    def recalculate_sale(settlement):
        """
        规则3：销售结算金额 = 结算净重 × 基础单价 + 奖励 - 扣罚 + 税额调整 ± 其他项
        规则4：尾款 = 调整后应收金额 - 已收金额
        """
        from decimal import Decimal
        project = settlement.project

        net_qty = Decimal(str(project.actual_qty if project and hasattr(project, 'actual_qty') and project.actual_qty else (settlement.settlement_qty or 0)))

        unit_price = Decimal('0')
        contract = settlement.contract or (project.sale_contract if project else None)
        if contract:
            unit_price = Decimal(str(contract.unit_price or 0))

        settlement_amount = net_qty * unit_price

        tax_amount = Decimal('0')
        if contract:
            tax_rate = SettlementRules._parse_tax_rate(contract.tax_template)
            tax_amount = settlement_amount * tax_rate / Decimal('100')

        from apps.quality.models import InspectionResult
        reward = Decimal('0')
        penalty = Decimal('0')
        deduction = Decimal('0')
        if project:
            results = InspectionResult.objects.filter(
                sample__project=project,
                status__in=['recorded', 'verified']
            )
            reward = sum(Decimal(str(r.reward_amount or 0)) for r in results)
            penalty = sum(Decimal(str(r.penalty_amount or 0)) for r in results)
            deduction = sum(Decimal(str(r.deduction_amount or 0)) for r in results)

        from apps.settlement.models import RewardPunishmentSettlement, TaxAdjustment
        rp_amount = Decimal('0')
        tax_adj = Decimal('0')
        if project:
            rp_amount = sum(
                (
                    abs(Decimal(str(rp.amount or 0)))
                    if rp.settlement_type == 'reward'
                    else -abs(Decimal(str(rp.amount or 0)))
                )
                for rp in RewardPunishmentSettlement.objects.filter(project=project, status='confirmed')
            )
            tax_adj = sum(
                (
                    abs(Decimal(str(t.tax_difference or 0)))
                    if t.adjustment_type == 'increase'
                    else -abs(Decimal(str(t.tax_difference or 0)))
                )
                for t in TaxAdjustment.objects.filter(project=project, status='confirmed')
            )

        settlement.total_amount = (
            settlement_amount + tax_amount + Decimal(str(settlement.surcharge or 0))
            + reward - penalty - deduction + rp_amount + tax_adj
        )
        settlement.settlement_amount = settlement_amount
        settlement.tax_amount = tax_amount
        settlement.deduction_amount = deduction
        settlement.final_amount = settlement.total_amount

        already_received = Decimal(str(settlement.already_paid_amount or 0))
        settlement.tail_amount = settlement.final_amount - already_received

        return settlement


