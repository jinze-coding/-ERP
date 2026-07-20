<template>
  <div class="transport-center">
    <PageHeader
      eyebrow="TRANSPORT CONTROL TOWER"
      title="运输调度中心"
      description="先确定批次与列次，再依次办理铁路、到站、汽车请车、逐车调度和异常；列表页用于集中查看，任务工作台负责提示当前下一步。"
    >
      <el-button @click="loadData">刷新</el-button>
      <el-button v-if="activeTab === 'railway' && canManageRailway" type="primary" @click="router.push(legacyRoute('/logistics/railway'))">办理铁路计划</el-button>
      <el-button v-else-if="activeTab === 'arrivals' && canManageArrivals" type="primary" @click="router.push(legacyRoute('/logistics/arrival'))">办理到站计划</el-button>
      <el-button v-else-if="activeTab === 'requests' && canCreateRequest" type="primary" @click="openRequestDrawer">发起汽车请车</el-button>
      <el-button v-else-if="activeTab === 'tasks' && canChangeTasks" type="primary" @click="router.push(legacyRoute('/logistics/dispatch'))">维护派车信息</el-button>
    </PageHeader>

    <TransportSubnav active="dispatch" />

    <section class="erp-panel dispatch-context">
      <div class="scope-copy">
        <small>当前业务范围</small>
        <strong>{{ scopeTitle }}</strong>
        <span>{{ filters.project ? '下方统计、待办和列表均按此范围查询。' : '先选择批次；列次会随批次联动。' }}</span>
      </div>
      <div class="scope-selectors">
        <el-select v-model="filters.project" clearable filterable :loading="projectsLoading" :disabled="!canViewProjects" :placeholder="canViewProjects ? '选择批次' : '无批次查看权限'" @change="handleProjectChange">
          <el-option v-for="item in projects" :key="item.id" :value="item.id" :label="`${item.project_no || ''} ${item.project_name || ''}`" />
        </el-select>
        <el-select v-model="filters.trainGroup" clearable filterable :loading="trainGroupsLoading" placeholder="全部列次" :disabled="!filters.project || !canViewTrainGroups" @change="handleTrainGroupChange">
          <el-option v-for="item in trainGroups" :key="item.id" :value="item.id" :label="item.train_group_code || item.train_no || `列次 #${item.id}`" />
        </el-select>
        <el-button v-if="filters.project || filters.trainGroup" @click="clearBusinessScope">清除范围</el-button>
      </div>
      <div class="context-links">
        <el-button v-if="filters.project && has('project.view_project')" size="small" @click="router.push(`/project/${filters.project}/workbench`)">批次工作台</el-button>
        <el-button v-if="filters.project && has('certificate.view_certificaterecord')" size="small" @click="router.push({ path: '/document/upload', query: { project: filters.project } })">批次单证</el-button>
        <el-button v-if="filters.project && has('payment.view_paymentrequest')" size="small" @click="router.push({ path: '/payment/request', query: { project: filters.project } })">资金申请</el-button>
      </div>
    </section>

    <section v-if="activeFilterItems.length" class="erp-panel active-filter-strip">
      <span>当前列表条件</span>
      <el-tag v-for="item in activeFilterItems" :key="item" type="info" effect="plain">{{ item }}</el-tag>
      <el-button link type="primary" @click="clearListFilters">清除列表条件</el-button>
    </section>

    <div v-if="summaryError" class="error-panel page-error">
      <span>{{ summaryError }}</span><el-button size="small" @click="loadSummaries">重试统计</el-button>
    </div>

    <section v-if="hasWorkflowView" class="metric-grid dispatch-metrics" v-loading="summaryLoading">
      <div v-if="canViewRailway" class="metric-action" role="button" tabindex="0" @click="openQueue('railway')" @keydown.enter="openQueue('railway')"><MetricCard label="铁路计划" :value="numberValue(summaries.railway?.total)" :hint="`已发运 ${countStatus(summaries.railway, 'shipped')} 项`" /></div>
      <div v-if="canViewRailway" class="metric-action" role="button" tabindex="0" @click="openQueue('railway', 'submitted')" @keydown.enter="openQueue('railway', 'submitted')"><MetricCard label="铁路待审批" :value="countStatus(summaries.railway, 'submitted')" hint="点击进入待审批计划" tone="warning" /></div>
      <div v-if="canViewArrivals" class="metric-action" role="button" tabindex="0" @click="openQueue('arrivals')" @keydown.enter="openQueue('arrivals')"><MetricCard label="到站计划" :value="numberValue(summaries.arrivals?.total)" :hint="`待到站 ${countStatus(summaries.arrivals, 'pending')} 项`" /></div>
      <div v-if="canViewRequests" class="metric-action" role="button" tabindex="0" @click="openQueue('requests', 'pending')" @keydown.enter="openQueue('requests', 'pending')"><MetricCard label="汽车请车待审批" :value="countStatus(summaries.requests, 'pending')" :hint="`待生成任务 ${countStatus(summaries.requests, 'approved')} 项`" tone="warning" /></div>
      <div v-if="canViewTasks" class="metric-action" role="button" tabindex="0" @click="openQueue('tasks', 'pending_assign')" @keydown.enter="openQueue('tasks', 'pending_assign')"><MetricCard label="任务待分配" :value="countStatus(summaries.tasks, 'pending_assign')" hint="一辆车一次运输趟次" tone="warning" /></div>
      <div v-if="canViewTasks" class="metric-action" role="button" tabindex="0" @click="openQueue('tasks', 'in_transit')" @keydown.enter="openQueue('tasks', 'in_transit')"><MetricCard label="在途任务" :value="countStatus(summaries.tasks, 'in_transit')" :hint="`逾期 ${numberValue(summaries.tasks?.overdue_count)} 项 · 任务总计 ${numberValue(summaries.tasks?.total)}`" :tone="numberValue(summaries.tasks?.overdue_count) ? 'danger' : 'primary'" /></div>
      <div v-if="canViewExceptions" class="metric-action" role="button" tabindex="0" @click="openQueue('exceptions')" @keydown.enter="openQueue('exceptions')"><MetricCard label="活动异常" :value="numberValue(summaries.tasks?.exception_count ?? countStatus(summaries.tasks, 'exception'))" hint="点击进入统一异常队列" tone="danger" /></div>
    </section>

    <el-alert v-else class="permission-empty" type="warning" :closable="false" title="当前账号没有运输调度数据的查看权限。" description="如需办理铁路、到站、请车或调度任务，请联系系统管理员配置相应岗位权限。" />

    <section class="erp-panel dispatch-workspace">
      <el-tabs :model-value="activeTab" class="dispatch-tabs" @tab-change="changeTab">
        <el-tab-pane v-for="item in visibleTabs" :key="item.value" :name="item.value" :label="item.label" />
      </el-tabs>

      <template v-if="activeTab === 'overview'">
        <div class="overview-heading"><div><strong>当前待办</strong><small>只展示数量大于 0 的队列；上方指标可直接进入完整列表。</small></div></div>

        <div v-if="priorityQueues.length" class="queue-grid queue-grid--active">
          <button v-for="item in priorityQueues" :key="item.key" type="button" @click="openPriorityQueue(item)"><span>{{ item.label }}</span><strong>{{ item.count }}</strong><small>{{ item.hint }}</small></button>
        </div>

        <div v-else-if="!hasWorkflowView" class="overview-empty-state">
          <strong>当前账号暂无可办理的调度工作区</strong><p>页面没有隐藏业务数据；需要由管理员授予铁路、到站、请车或运输任务查看权限。</p>
        </div>
        <div v-else-if="missingProjectBase" class="overview-empty-state">
          <strong>系统尚未建立批次基础数据</strong><p>运输计划必须先关联批次；请先建立批次，再维护列次和运输计划。</p>
          <el-button v-if="canCreateProject" type="primary" @click="router.push('/project/new')">建立首个批次</el-button>
          <el-button v-else-if="canViewProjects" @click="router.push('/project')">查看批次中心</el-button>
        </div>
        <div v-else-if="missingTrainGroupBase" class="overview-empty-state">
          <strong>当前批次尚未维护列次</strong><p>铁路计划和汽车请车需要列次上下文，请先在批次中心维护列次。</p>
          <el-button v-if="canViewTrainGroups" type="primary" @click="router.push(`/project/${filters.project}/trains`)">维护当前批次列次</el-button>
        </div>
        <div v-else-if="!summaryLoading && !workflowTotal && hasAnyFilter" class="overview-empty-state">
          <strong>当前业务范围没有匹配数据</strong><p>这不是系统错误。可以清除列表条件，或切换批次、列次后重新查看。</p>
          <el-button v-if="activeFilterItems.length" type="primary" @click="clearListFilters">清除列表条件</el-button>
          <el-button v-if="filters.project || filters.trainGroup" @click="clearBusinessScope">清除业务范围</el-button>
        </div>
        <div v-else-if="!summaryLoading && !workflowTotal" class="first-run-guide">
          <div class="first-run-copy"><strong>从第一笔运输业务开始</strong><p>按顺序办理，系统会把批次、列次和任务关系带到下一环节，无需现场重复填写。</p></div>
          <div class="first-run-steps">
            <article><span>01</span><div><strong>批次与列次</strong><p>先选择上方批次和列次；没有基础数据时到批次中心建立。</p><el-button v-if="canViewProjects" link type="primary" @click="router.push(filters.project ? `/project/${filters.project}/trains` : '/project')">进入批次中心</el-button></div></article>
            <article><span>02</span><div><strong>铁路发运与到站</strong><p>建立铁路计划并推进审批、配车、发运，再登记到站计划。</p><el-button v-if="canViewRailway" link type="primary" @click="openQueue('railway')">查看铁路计划</el-button><el-button v-if="canViewArrivals" link type="primary" @click="openQueue('arrivals')">查看到站计划</el-button></div></article>
            <article><span>03</span><div><strong>汽车请车与任务</strong><p>提交汽车申请，审批后按趟次数批量生成任务。</p><el-button v-if="canCreateRequest" link type="primary" @click="openRequestDrawer">发起汽车请车</el-button><el-button v-else-if="canViewRequests" link type="primary" @click="openQueue('requests')">查看汽车请车</el-button></div></article>
            <article><span>04</span><div><strong>现场执行与交接</strong><p>逐车分配后，到现场作业中心完成装车、称重、卸货和签收。</p><el-button v-if="canOpenField" link type="primary" @click="router.push(fieldCenterRoute)">进入现场作业中心</el-button></div></article>
          </div>
        </div>
        <el-alert v-else-if="!summaryLoading" class="all-clear-overview" type="success" :closable="false" title="当前范围没有待处理队列" description="已有业务记录，但当前没有待审批、待分配、逾期或活动异常；可点击上方指标查看完整列表。" />

        <div v-if="workflowTotal" class="overview-guide overview-guide--compact">
          <article><span>01</span><div><strong>申请一次，批量生成趟次</strong><p>汽车申请审批后按计划趟次数生成任务，再逐车分配车辆和司机。</p></div></article>
          <article><span>02</span><div><strong>现场只新增事实</strong><p>批次、列次、路线等稳定信息由任务带入，后台负责复核与纠错。</p></div></article>
          <article><span>03</span><div><strong>异常单独闭环</strong><p>异常关闭后，在任务工作台恢复到原执行流程。</p></div></article>
        </div>
      </template>

      <template v-else>
        <div class="dispatch-filters">
          <el-input v-model="filters.search" clearable :placeholder="searchPlaceholder" @keyup.enter="applyFilters(true)" />
          <el-select v-model="filters.status" clearable placeholder="全部状态">
            <el-option v-for="item in statusOptions" :key="item.value" :value="item.value" :label="item.label" />
          </el-select>
          <el-date-picker v-model="dateRange" type="daterange" value-format="YYYY-MM-DD" start-placeholder="开始日期" end-placeholder="结束日期" />
          <el-checkbox v-if="activeTab === 'tasks'" v-model="filters.hasException">仅看异常</el-checkbox>
          <el-checkbox v-if="activeTab === 'tasks'" v-model="filters.overdue">仅看逾期</el-checkbox>
          <div class="filter-actions"><el-button type="primary" @click="applyFilters(true)">查询</el-button><el-button @click="clearListFilters">清除列表条件</el-button><el-button @click="resetFilters">清除全部</el-button></div>
        </div>

        <div v-if="referenceError" class="reference-warning">{{ referenceError }}</div>
        <div v-if="listError" class="error-panel page-error"><span>{{ listError }}</span><el-button size="small" @click="loadList">重试列表</el-button></div>

        <div v-loading="listLoading" class="dispatch-table">
          <el-table v-if="activeTab === 'railway'" :data="rows" row-key="id" stripe>
            <el-table-column label="铁路计划" min-width="190"><template #default="{ row }"><button class="primary-link" type="button" @click="router.push(legacyRoute('/logistics/railway', { focus: row.id }))"><strong>{{ row.plan_no }}</strong><small>{{ row.railway_bill_no || '铁路运单待录入' }}</small></button></template></el-table-column>
            <el-table-column label="批次 / 列次" min-width="180"><template #default="{ row }"><div class="stack-cell"><strong>{{ row.project_no || row.project?.project_no || '—' }}</strong><small>{{ row.train_group_code || row.train_group?.train_group_code || '未关联列次' }}</small></div></template></el-table-column>
            <el-table-column label="路线" min-width="210"><template #default="{ row }">{{ row.origin_station || '待确认' }} → {{ row.destination_station || '待确认' }}</template></el-table-column>
            <el-table-column prop="wagon_count" label="车皮" width="82" align="right" />
            <el-table-column label="计划 / 实际发运" width="210"><template #default="{ row }"><div class="stack-cell"><strong>{{ row.planned_ship_date || '待确认' }}</strong><small>{{ row.actual_ship_date || '尚未发运' }}</small></div></template></el-table-column>
            <el-table-column label="状态" width="110"><template #default="{ row }"><el-tag :type="railwayMeta(row.status).type" effect="plain">{{ row.status_label || railwayMeta(row.status).label }}</el-tag></template></el-table-column>
            <el-table-column label="操作" width="120" fixed="right"><template #default="{ row }"><el-button link type="primary" @click="router.push(legacyRoute('/logistics/railway', { focus: row.id }))">{{ canManageRailway ? '进入办理' : '查看计划' }}</el-button></template></el-table-column>
          </el-table>

          <el-table v-else-if="activeTab === 'arrivals'" :data="rows" row-key="id" stripe>
            <el-table-column label="到站计划" min-width="180"><template #default="{ row }"><button class="primary-link" type="button" @click="router.push(legacyRoute('/logistics/arrival', { focus: row.id }))"><strong>{{ row.plan_no }}</strong><small>{{ row.railway_plan_no || row.railway_plan?.plan_no || '未关联铁路计划' }}</small></button></template></el-table-column>
            <el-table-column label="批次" min-width="150"><template #default="{ row }">{{ row.project_no || row.project?.project_no || '—' }}</template></el-table-column>
            <el-table-column label="到站" min-width="150"><template #default="{ row }">{{ row.destination_station || '待确认' }}</template></el-table-column>
            <el-table-column prop="wagon_count" label="车皮" width="82" align="right" />
            <el-table-column label="计划 / 实际到站" width="210"><template #default="{ row }"><div class="stack-cell"><strong>{{ row.planned_arrival_date || '待确认' }}</strong><small>{{ row.actual_arrival_date || '尚未到站' }}</small></div></template></el-table-column>
            <el-table-column label="收货通知" width="105"><template #default="{ row }"><el-tag :type="row.notify_receiver ? 'success' : 'info'" effect="plain">{{ row.notify_receiver ? '已要求通知' : '未要求' }}</el-tag></template></el-table-column>
            <el-table-column label="状态" width="110"><template #default="{ row }"><el-tag :type="arrivalMeta(row.status).type" effect="plain">{{ row.status_label || arrivalMeta(row.status).label }}</el-tag></template></el-table-column>
            <el-table-column label="操作" width="120" fixed="right"><template #default="{ row }"><el-button link type="primary" @click="router.push(legacyRoute('/logistics/arrival', { focus: row.id }))">{{ canManageArrivals ? '进入办理' : '查看计划' }}</el-button></template></el-table-column>
          </el-table>

          <el-table v-else-if="activeTab === 'requests'" :data="rows" row-key="id" stripe>
            <el-table-column label="汽车请车申请" min-width="190"><template #default="{ row }"><div class="stack-cell"><strong>{{ row.request_no }}</strong><small>{{ row.required_date || '需求日期待确认' }}</small></div></template></el-table-column>
            <el-table-column label="批次 / 列次" min-width="180"><template #default="{ row }"><div class="stack-cell"><strong>{{ row.project_no || row.project?.project_no || '—' }}</strong><small>{{ row.train_group_code || row.train_group?.train_group_code || '未关联列次' }}</small></div></template></el-table-column>
            <el-table-column label="装卸路线" min-width="230" show-overflow-tooltip><template #default="{ row }">{{ row.pickup_address || '待确认' }} → {{ row.delivery_address || '待确认' }}</template></el-table-column>
            <el-table-column label="计划趟次" width="100" align="right"><template #default="{ row }">{{ row.requested_trip_count || 1 }}</template></el-table-column>
            <el-table-column label="已生成" width="90" align="right"><template #default="{ row }">{{ row.generated_task_count ?? row.tasks_count ?? (row.status === 'task_generated' ? row.requested_trip_count || 1 : 0) }}</template></el-table-column>
            <el-table-column label="状态" width="120"><template #default="{ row }"><el-tag :type="requestMeta(row.status).type" effect="plain">{{ row.status_label || requestMeta(row.status).label }}</el-tag></template></el-table-column>
            <el-table-column label="操作" width="210" fixed="right"><template #default="{ row }"><el-button v-if="canGenerateTasks(row)" link type="warning" @click="generateTasks(row)">批量生成趟次</el-button><el-button link type="primary" @click="router.push(legacyRoute('/logistics/request', { focus: row.id }))">{{ canChangeRequests ? '进入办理' : '查看申请' }}</el-button></template></el-table-column>
          </el-table>

          <el-table v-else-if="activeTab === 'tasks'" :data="rows" row-key="id" stripe>
            <el-table-column label="运输任务" min-width="190"><template #default="{ row }"><button class="primary-link" type="button" @click="openTask(row)"><strong>{{ row.task_no }}</strong><small>第 {{ row.request_sequence || row.request_trip_sequence || row.sequence_no || 1 }} 趟</small></button></template></el-table-column>
            <el-table-column label="批次 / 列次" min-width="180"><template #default="{ row }"><div class="stack-cell"><strong>{{ row.project_no || row.project?.project_no || '—' }}</strong><small>{{ row.train_group_code || row.train_group?.train_group_code || '未关联列次' }}</small></div></template></el-table-column>
            <el-table-column label="车辆 / 司机" min-width="165"><template #default="{ row }"><div class="stack-cell"><strong>{{ row.vehicle_plate || row.vehicle?.plate_no || '待分配' }}</strong><small>{{ row.driver_name || row.driver?.name || '司机待分配' }}</small></div></template></el-table-column>
            <el-table-column label="路线" min-width="220" show-overflow-tooltip><template #default="{ row }">{{ row.origin_site_name || row.origin_text || '待确认' }} → {{ row.destination_site_name || row.destination_text || '待确认' }}</template></el-table-column>
            <el-table-column label="状态" width="120"><template #default="{ row }"><el-tag :type="taskMeta(row.status).type" effect="plain">{{ row.status_label || taskMeta(row.status).label }}</el-tag></template></el-table-column>
            <el-table-column label="建议下一步" min-width="150"><template #default="{ row }">{{ typeof row.next_step === 'object' ? row.next_step.label : row.next_step || '打开工作台查看' }}</template></el-table-column>
            <el-table-column label="操作" width="245" fixed="right"><template #default="{ row }"><el-button v-if="canAssign(row)" link type="warning" @click="openAssignment(row)">分配人车</el-button><el-button link type="primary" @click="openTask(row)">任务工作台</el-button><el-button link @click="router.push(legacyRoute('/logistics/dispatch', { task: row.id }))">{{ canChangeTasks ? '任务列表维护' : '查看任务列表' }}</el-button></template></el-table-column>
          </el-table>

          <el-table v-else :data="rows" row-key="id" stripe>
            <el-table-column label="异常编号" min-width="155"><template #default="{ row }"><strong>{{ row.exception_no }}</strong></template></el-table-column>
            <el-table-column label="来源" width="150"><template #default="{ row }"><div class="exception-source"><el-tag :type="exceptionSource(row.source).type" effect="plain">{{ exceptionSource(row.source).label }}</el-tag><small v-if="row.handling_type">{{ handlingTypeLabel(row.handling_type) }}</small></div></template></el-table-column>
            <el-table-column label="运输任务" min-width="165"><template #default="{ row }"><button v-if="canViewTasks && row.task_id" class="primary-link" type="button" @click="openTask({ id: row.task_id })"><strong>{{ row.task_no || `任务 #${row.task_id}` }}</strong><small>{{ row.project_no || '批次待确认' }}</small></button><span v-else>{{ row.task_no || (row.task_id ? `任务 #${row.task_id}` : '历史未关联任务') }}</span></template></el-table-column>
            <el-table-column prop="description" label="异常说明" min-width="260" show-overflow-tooltip />
            <el-table-column prop="occurrence_time" label="发生时间" width="170" />
            <el-table-column label="状态" width="110"><template #default="{ row }"><el-tag :type="exceptionMeta(row.status).type" effect="plain">{{ row.status_label || exceptionMeta(row.status).label }}</el-tag></template></el-table-column>
            <el-table-column label="操作" width="140" fixed="right"><template #default="{ row }"><el-button link type="primary" :disabled="!canViewTasks || !row.task_id" @click="openTask({ id: row.task_id })">打开任务工作台</el-button></template></el-table-column>
          </el-table>

          <div v-if="!listLoading && !listError && !rows.length" class="list-empty-state">
            <strong>{{ listEmptyState.title }}</strong>
            <p>{{ listEmptyState.description }}</p>
            <el-button v-if="listEmptyState.action === 'clear'" type="primary" @click="clearListFilters">清除列表条件</el-button>
            <el-button v-else-if="listEmptyState.action === 'clear-scope'" type="primary" @click="clearBusinessScope">清除业务范围</el-button>
            <el-button v-else-if="listEmptyState.action === 'project' && canViewProjects" type="primary" @click="router.push(filters.project ? `/project/${filters.project}/trains` : '/project')">进入批次中心</el-button>
            <el-button v-else-if="listEmptyState.action === 'railway' && canManageRailway" type="primary" @click="router.push(legacyRoute('/logistics/railway'))">办理铁路计划</el-button>
            <el-button v-else-if="listEmptyState.action === 'arrivals' && canManageArrivals" type="primary" @click="router.push(legacyRoute('/logistics/arrival'))">办理到站计划</el-button>
            <el-button v-else-if="listEmptyState.action === 'request' && canCreateRequest" type="primary" @click="openRequestDrawer">发起汽车请车</el-button>
            <el-button v-else-if="listEmptyState.action === 'requests' && canViewRequests" type="primary" @click="openQueue('requests', 'approved')">查看待生成申请</el-button>
            <el-button v-else-if="listEmptyState.action === 'tasks' && canViewTasks" type="primary" @click="openQueue('tasks')">查看运输任务</el-button>
          </div>
        </div>

        <div v-if="total || rows.length" class="pagination-bar"><span>共 {{ total }} 条</span><el-pagination background layout="sizes, prev, pager, next" :total="total" :current-page="filters.page" :page-size="filters.pageSize" :page-sizes="[20, 50, 100]" @current-change="changePage" @size-change="changePageSize" /></div>
      </template>
    </section>

    <TransportTaskWorkbench v-model="workbenchVisible" :task-id="selectedTaskId" mode="dispatch" @update:model-value="handleWorkbenchVisible" @changed="loadData" @action-request="handleWorkbenchActionRequest" />

    <FormDrawer v-model="assignmentVisible" :title="`分配人车 · ${assignmentTarget?.task_no || ''}`" :dirty="assignmentDirty" :loading="assignmentLoading" :show-draft="false" :submit-disabled="Boolean(assignmentRequiredPermissionError)" submit-text="确认分配并建立现场任务包" @submit="submitAssignment" @cancel="assignmentDirty = false">
      <el-alert v-if="assignmentError" class="assignment-error" type="error" :closable="false" :title="assignmentError" />
      <el-alert v-else-if="assignmentPermissionNotice" class="assignment-error" type="warning" :closable="false" :title="assignmentPermissionNotice" />
      <el-form ref="assignmentFormRef" :model="assignment" :rules="assignmentRules" label-position="top">
        <FormSection title="车辆与人员" description="确认分配后自动建立装车、到站、卸货、称重和待签收记录；车辆与司机必须处于可用状态。">
          <div class="assignment-grid">
            <el-form-item label="车辆" prop="vehicle"><el-select v-if="canViewVehicles" v-model="assignment.vehicle" filterable><el-option v-for="item in vehicles" :key="item.id" :value="item.id" :label="item.plate_no" /></el-select><el-input v-else model-value="无车辆资料查看权限" disabled /></el-form-item>
            <el-form-item label="司机" prop="driver"><el-select v-if="canViewDrivers" v-model="assignment.driver" filterable><el-option v-for="item in drivers" :key="item.id" :value="item.id" :label="item.name" /></el-select><el-input v-else model-value="无司机资料查看权限" disabled /></el-form-item>
            <el-form-item label="押运员（可选）"><el-select v-if="canViewEscorts" v-model="assignment.escort" clearable filterable><el-option v-for="item in escorts" :key="item.id" :value="item.id" :label="item.name" /></el-select><el-input v-else model-value="无押运员资料查看权限" disabled /></el-form-item>
          </div>
        </FormSection>
        <FormSection title="计划时间" description="此处只填计划时间；实际作业时间由操作记录自动生成。">
          <div class="assignment-grid assignment-grid--two">
            <el-form-item label="计划出发"><el-date-picker v-model="assignment.planned_departure_time" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" /></el-form-item>
            <el-form-item label="计划到达"><el-date-picker v-model="assignment.planned_arrival_time" type="datetime" value-format="YYYY-MM-DD HH:mm:ss" /></el-form-item>
          </div>
        </FormSection>
      </el-form>
    </FormDrawer>

    <FormDrawer v-model="requestVisible" title="新建汽车请车申请" :dirty="requestDirty" :loading="requestSaving" submit-text="保存并提交审批" @save-draft="saveVehicleRequest(false)" @submit="saveVehicleRequest(true)" @cancel="requestDirty = false">
      <el-alert v-if="requestError" class="assignment-error" type="error" :closable="false" :title="requestError" />
      <el-form ref="requestFormRef" :model="requestForm" :rules="requestRules" label-position="top" @change="requestDirty = true">
        <FormSection title="批次与来源" description="申请编号和申请人自动生成；铁路计划仍在铁路工作区维护，这里只发起汽车运输趟次。">
          <div class="request-grid">
            <el-form-item label="批次" prop="project" :error="requestFieldErrors.project"><el-select v-model="requestForm.project" filterable @change="handleRequestProjectChange"><el-option v-for="item in projects" :key="item.id" :value="item.id" :label="`${item.project_no || ''} ${item.project_name || ''}`" /></el-select></el-form-item>
            <el-form-item label="列次" prop="train_group" :error="requestFieldErrors.train_group"><el-select v-model="requestForm.train_group" clearable filterable @change="handleRequestTrainChange"><el-option v-for="item in requestTrainGroups" :key="item.id" :value="item.id" :label="item.train_group_code || item.train_no || `列次 #${item.id}`" /></el-select></el-form-item>
            <el-form-item label="来源到站计划（可选）" :error="requestFieldErrors.arrival_plan"><el-select v-model="requestForm.arrival_plan" clearable filterable><el-option v-for="item in arrivalPlans" :key="item.id" :value="item.id" :label="`${item.plan_no || ''} ${item.destination_station || ''}`" /></el-select></el-form-item>
            <el-form-item label="关联合同（可选）" :error="requestFieldErrors.contract"><el-select v-model="requestForm.contract" clearable filterable><el-option v-for="item in requestContracts" :key="item.id" :value="item.id" :label="`${item.contract_no || ''} ${item.title || ''}`" /></el-select></el-form-item>
          </div>
        </FormSection>
        <FormSection title="汽车趟次与货物" description="一张申请可计划多趟；审批后按计划趟次数批量生成独立运输任务。">
          <div class="request-grid request-grid--three">
            <el-form-item label="计划汽车趟次数" prop="requested_trip_count" :error="requestFieldErrors.requested_trip_count"><el-input-number v-model="requestForm.requested_trip_count" :min="1" :step="1" step-strictly /></el-form-item>
            <el-form-item label="货物重量（吨，可选）" :error="requestFieldErrors.cargo_weight"><el-input-number v-model="requestForm.cargo_weight" :min="0.001" :precision="3" /></el-form-item>
            <el-form-item label="需求日期" prop="required_date" :error="requestFieldErrors.required_date"><el-date-picker v-model="requestForm.required_date" type="date" value-format="YYYY-MM-DD" /></el-form-item>
          </div>
          <el-form-item label="货物描述" prop="cargo_description" :error="requestFieldErrors.cargo_description"><el-input v-model="requestForm.cargo_description" placeholder="填写本次汽车运输货物，不自动推断结算口径" /></el-form-item>
        </FormSection>
        <FormSection title="起讫地与车辆要求" description="起讫地是生成运输任务的确定性前置；卸货条件在实际开始卸货前核验。">
          <el-form-item label="装货地址" prop="pickup_address" :error="requestFieldErrors.pickup_address"><el-input v-model="requestForm.pickup_address" /></el-form-item>
          <el-form-item label="卸货地址" prop="delivery_address" :error="requestFieldErrors.delivery_address"><el-input v-model="requestForm.delivery_address" /></el-form-item>
          <el-form-item label="车辆要求" :error="requestFieldErrors.vehicle_requirement"><el-input v-model="requestForm.vehicle_requirement" type="textarea" :rows="2" /></el-form-item>
          <el-form-item label="备注" :error="requestFieldErrors.remark"><el-input v-model="requestForm.remark" type="textarea" :rows="3" /></el-form-item>
        </FormSection>
      </el-form>
    </FormDrawer>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/axios'
import FormDrawer from '@/components/FormDrawer.vue'
import FormSection from '@/components/FormSection.vue'
import MetricCard from '@/components/MetricCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import TransportSubnav from '@/components/TransportSubnav.vue'
import TransportTaskWorkbench from '@/components/TransportTaskWorkbench.vue'
import {
  arrivalPlanStatusConfig,
  buildDispatchApiParams,
  buildDispatchQuery,
  dispatchEndpointByTab,
  dispatchTabOptions,
  exceptionSourceMeta,
  exceptionStatusConfig,
  railwayStatusConfig,
  readDispatchQuery,
  resolveTransportWorkbenchState,
  statusMeta,
  transportTaskStatusConfig,
  vehicleRequestStatusConfig,
} from '@/config/transport'
import { useSessionStore } from '@/stores/session'
import { apiErrorMessage, fetchAllPages } from '@/utils/api'

const route = useRoute()
const router = useRouter()
const session = useSessionStore()
const filters = reactive(readDispatchQuery(route.query))
const rows = ref([])
const total = ref(0)
const listLoading = ref(false)
const summaryLoading = ref(false)
const listError = ref('')
const summaryError = ref('')
const referenceError = ref('')
const summaries = reactive({ railway: null, arrivals: null, requests: null, tasks: null })
const projects = ref([])
const trainGroups = ref([])
const projectsLoading = ref(false)
const projectsLoaded = ref(false)
const projectsLoadFailed = ref(false)
const trainGroupsLoading = ref(false)
const trainGroupsLoaded = ref(false)
const trainGroupsLoadFailed = ref(false)
const selectedTaskId = ref(null)
const workbenchVisible = ref(false)
const assignmentVisible = ref(false)
const assignmentLoading = ref(false)
const assignmentDirty = ref(false)
const assignmentError = ref('')
const assignmentTarget = ref(null)
const assignmentFormRef = ref()
const assignment = reactive({ vehicle: null, driver: null, escort: null, planned_departure_time: '', planned_arrival_time: '' })
const vehicles = ref([])
const drivers = ref([])
const escorts = ref([])
const assignmentRules = {
  vehicle: [{ required: true, message: '请选择车辆', trigger: 'change' }],
  driver: [{ required: true, message: '请选择司机', trigger: 'change' }],
}
const requestVisible = ref(false)
const requestSaving = ref(false)
const requestDraftId = ref(null)
const requestDirty = ref(false)
const requestError = ref('')
const requestFormRef = ref()
const requestTrainGroups = ref([])
const arrivalPlans = ref([])
const requestContracts = ref([])
const requestFieldErrors = reactive({})
const requestForm = reactive({
  project: null, contract: null, train_group: null, arrival_plan: null,
  request_type: 'highway', requested_trip_count: 1, cargo_description: '',
  cargo_weight: null, pickup_address: '', delivery_address: '', required_date: '',
  vehicle_requirement: '', remark: '',
})
const requestRules = {
  project: [{ required: true, message: '请选择批次', trigger: 'change' }],
  train_group: [{ required: true, message: '汽车请车必须选择列次', trigger: 'change' }],
  requested_trip_count: [{ required: true, type: 'number', min: 1, message: '计划趟次数必须是正整数', trigger: 'change' }],
  cargo_description: [{ required: true, message: '请填写货物描述', trigger: 'blur' }],
  pickup_address: [{ required: true, message: '请填写装货地址', trigger: 'blur' }],
  delivery_address: [{ required: true, message: '请填写卸货地址', trigger: 'blur' }],
  required_date: [{ required: true, message: '请选择需求日期', trigger: 'change' }],
}

const has = (permission) => session.isSystemAdmin || session.hasPerm(permission)
const canViewProjects = computed(() => has('project.view_project'))
const canCreateProject = computed(() => has('project.add_project'))
const canViewTrainGroups = computed(() => has('project.view_traingroup'))
const canViewRailway = computed(() => has('logistics.view_railwayplan'))
const canManageRailway = computed(() => has('logistics.add_railwayplan') || has('logistics.change_railwayplan'))
const canViewArrivals = computed(() => has('logistics.view_arrivalplan'))
const canManageArrivals = computed(() => has('logistics.add_arrivalplan') || has('logistics.change_arrivalplan'))
const canViewRequests = computed(() => has('logistics.view_vehiclerequest'))
const canCreateRequest = computed(() => has('logistics.add_vehiclerequest'))
const canChangeRequests = computed(() => has('logistics.change_vehiclerequest'))
const canViewTasks = computed(() => has('logistics.view_transporttask'))
const canChangeTasks = computed(() => has('logistics.change_transporttask'))
const canViewVehicles = computed(() => has('partner.view_vehicle'))
const canViewDrivers = computed(() => has('partner.view_driver'))
const canViewEscorts = computed(() => has('partner.view_escort'))
const assignmentRequiredPermissionError = computed(() => {
  const missing = []
  if (!canViewVehicles.value) missing.push('车辆')
  if (!canViewDrivers.value) missing.push('司机')
  return missing.length ? `当前账号缺少${missing.join('、')}资料查看权限，无法完成派车。` : ''
})
const assignmentPermissionNotice = computed(() => canViewEscorts.value ? '' : '当前账号无押运员资料查看权限；可不指定押运员。')
const canViewExceptions = computed(() => canViewTasks.value && (has('logistics.view_transportexception') || has('handling.view_handlingexception')))
const canOpenField = computed(() => session.isSystemAdmin || session.hasAnyRole(['dispatcher', 'logistics_auditor', 'field_operator', 'weighbridge_operator']) || session.hasAnyPerm([
  'logistics.view_transporttask', 'handling.view_arrivalnotice', 'handling.view_loadingplan',
  'handling.view_unloadingplan', 'handling.view_goodsreceipt', 'weighing.view_weighingtrip',
]))
const hasWorkflowView = computed(() => canViewRailway.value || canViewArrivals.value || canViewRequests.value || canViewTasks.value)
const visibleTabs = computed(() => dispatchTabOptions.filter((item) => item.value === 'overview'
  || (item.value === 'railway' && canViewRailway.value)
  || (item.value === 'arrivals' && canViewArrivals.value)
  || (item.value === 'requests' && canViewRequests.value)
  || (item.value === 'tasks' && canViewTasks.value)
  || (item.value === 'exceptions' && canViewExceptions.value)))
const activeTab = computed(() => visibleTabs.value.some((item) => item.value === filters.tab) ? filters.tab : 'overview')
const dateRange = computed({
  get: () => filters.dateFrom && filters.dateTo ? [filters.dateFrom, filters.dateTo] : [],
  set: (value) => { filters.dateFrom = value?.[0] || ''; filters.dateTo = value?.[1] || '' },
})
const statusOptions = computed(() => Object.entries({
  railway: railwayStatusConfig, arrivals: arrivalPlanStatusConfig, requests: vehicleRequestStatusConfig,
  tasks: transportTaskStatusConfig, exceptions: exceptionStatusConfig,
}[activeTab.value] || {}).map(([value, item]) => ({ value, label: item.label })))
const routeSignature = computed(() => JSON.stringify(route.query))
const sessionSignature = computed(() => JSON.stringify({
  loaded: session.loaded,
  roles: session.roles,
  permissions: session.permissions,
}))

const selectedProject = computed(() => projects.value.find((item) => Number(item.id) === Number(filters.project)))
const selectedTrainGroup = computed(() => trainGroups.value.find((item) => Number(item.id) === Number(filters.trainGroup)))
const scopeTitle = computed(() => {
  const project = selectedProject.value
  const train = selectedTrainGroup.value
  if (!filters.project) return '全部批次 · 全部列次'
  const projectLabel = project ? `${project.project_no || ''} ${project.project_name || ''}`.trim() : `批次 #${filters.project}`
  const trainLabel = train ? (train.train_group_code || train.train_no || `列次 #${train.id}`) : (filters.trainGroup ? `列次 #${filters.trainGroup}` : '全部列次')
  return `${projectLabel} · ${trainLabel}`
})
const activeFilterItems = computed(() => [
  filters.search ? `关键词：${filters.search}` : '',
  filters.status ? `状态：${statusOptions.value.find((item) => item.value === filters.status)?.label || filters.status}` : '',
  filters.dateFrom || filters.dateTo ? `日期：${filters.dateFrom || '不限'} 至 ${filters.dateTo || '不限'}` : '',
  filters.hasException ? '仅看异常任务' : '',
  filters.overdue ? '仅看逾期任务' : '',
].filter(Boolean))
const hasAnyFilter = computed(() => Boolean(filters.project || filters.trainGroup || activeFilterItems.value.length))
const missingProjectBase = computed(() => canViewProjects.value && projectsLoaded.value && !projectsLoadFailed.value && !projects.value.length)
const missingTrainGroupBase = computed(() => Boolean(filters.project && canViewTrainGroups.value && trainGroupsLoaded.value && !trainGroupsLoadFailed.value && !trainGroups.value.length))
const workflowTotal = computed(() => [
  canViewRailway.value ? summaries.railway?.total : 0,
  canViewArrivals.value ? summaries.arrivals?.total : 0,
  canViewRequests.value ? summaries.requests?.total : 0,
  canViewTasks.value ? summaries.tasks?.total : 0,
].reduce((sum, value) => sum + numberValue(value), 0))
const priorityQueues = computed(() => [
  { key: 'railway-submitted', tab: 'railway', status: 'submitted', label: '铁路计划', count: countStatus(summaries.railway, 'submitted'), hint: '待审批' },
  { key: 'arrival-pending', tab: 'arrivals', status: 'pending', label: '到站计划', count: countStatus(summaries.arrivals, 'pending'), hint: '待到站' },
  { key: 'request-pending', tab: 'requests', status: 'pending', label: '汽车请车', count: countStatus(summaries.requests, 'pending'), hint: '待审批' },
  { key: 'request-approved', tab: 'requests', status: 'approved', label: '汽车请车', count: countStatus(summaries.requests, 'approved'), hint: '待批量生成趟次' },
  { key: 'task-assign', tab: 'tasks', status: 'pending_assign', label: '运输任务', count: countStatus(summaries.tasks, 'pending_assign'), hint: '待分配车辆 / 司机' },
  { key: 'task-transit', tab: 'tasks', status: 'in_transit', label: '在途跟踪', count: countStatus(summaries.tasks, 'in_transit'), hint: '运输中' },
  { key: 'task-overdue', tab: 'tasks', overdue: true, label: '逾期任务', count: numberValue(summaries.tasks?.overdue_count), hint: '计划到达时间已超期' },
  { key: 'exceptions', tab: 'exceptions', label: '异常队列', count: numberValue(summaries.tasks?.exception_count ?? countStatus(summaries.tasks, 'exception')), hint: '运输与现场统一处理' },
].filter((item) => item.count > 0 && visibleTabs.value.some((tab) => tab.value === item.tab)))
const fieldCenterRoute = computed(() => ({
  path: '/transport/field',
  query: Object.fromEntries([['project', filters.project], ['train_group', filters.trainGroup], ['page_size', filters.pageSize || 20]].filter(([, value]) => value !== null && value !== undefined && value !== '')),
}))
const searchPlaceholder = computed(() => ({
  railway: '计划编号 / 批次 / 发站 / 到站 / 运单号',
  arrivals: '计划编号 / 批次 / 到站',
  requests: '申请编号 / 批次 / 列次 / 货物 / 地址',
  tasks: '任务编号 / 批次 / 列次 / 车牌 / 司机',
  exceptions: '异常编号 / 任务 / 批次 / 车牌 / 说明',
}[activeTab.value] || '输入关键词'))
const listEmptyState = computed(() => {
  if (missingProjectBase.value) return { title: '系统尚未建立批次基础数据', description: '请先到批次中心建立批次和列次，再开始运输业务。', action: 'project' }
  if (missingTrainGroupBase.value) return { title: '当前批次尚未维护列次', description: '请先维护列次，再建立铁路计划或汽车请车申请。', action: 'project' }
  if (activeFilterItems.value.length) return { title: '当前列表条件没有匹配结果', description: '业务数据可能存在，请清除关键词、状态或日期条件后重试。', action: 'clear' }
  if (filters.project || filters.trainGroup) return { title: '当前业务范围暂无数据', description: '可以切换批次、列次，或按本环节的首办入口建立数据。', action: 'clear-scope' }
  return {
    railway: { title: '尚无铁路计划', description: '铁路运输从建立计划开始，随后依次提交、审批、配车和发运。', action: 'railway' },
    arrivals: { title: '尚无到站计划', description: '铁路发运后在此登记预计到站、实际到站和卸货衔接信息。', action: 'arrivals' },
    requests: { title: '尚无汽车请车申请', description: '选择批次和列次后，一次申请可规划多趟汽车运输。', action: 'request' },
    tasks: { title: '尚无运输任务', description: '请先审批汽车请车申请，再按计划趟次数批量生成任务。', action: 'requests' },
    exceptions: { title: '当前没有活动异常', description: '运输、装卸、称重和收货异常出现后会汇总到这里。', action: 'tasks' },
  }[activeTab.value] || { title: '暂无数据', description: '请调整业务范围后重试。' }
})

const hydrateFromRoute = () => Object.assign(filters, readDispatchQuery(route.query))
const countStatus = (summary, status) => Number(summary?.by_status?.[status] || 0)
const numberValue = (value) => Number(value || 0)
const railwayMeta = (value) => statusMeta(value, railwayStatusConfig)
const arrivalMeta = (value) => statusMeta(value, arrivalPlanStatusConfig)
const requestMeta = (value) => statusMeta(value, vehicleRequestStatusConfig)
const taskMeta = (value) => statusMeta(value, transportTaskStatusConfig)
const exceptionMeta = (value) => statusMeta(value, exceptionStatusConfig)
const exceptionSource = (value) => exceptionSourceMeta(value)
const handlingTypeLabels = { loading: '装货', unloading: '卸货', weighing: '过磅' }
const handlingTypeLabel = (value) => handlingTypeLabels[value] || value

const responseCount = (data) => Array.isArray(data) ? data.length : Number(data?.count || 0)
const loadArrivalSummary = async (params) => {
  const [totalResponse, pendingResponse] = await Promise.all([
    api.get('/logistics/arrival/', { params: { ...params, page_size: 1 } }),
    api.get('/logistics/arrival/', { params: { ...params, status: 'pending', page_size: 1 } }),
  ])
  return {
    total: responseCount(totalResponse.data),
    by_status: { pending: responseCount(pendingResponse.data) },
  }
}

const loadSummaries = async () => {
  summaryLoading.value = true
  summaryError.value = ''
  const errors = []
  const params = buildDispatchApiParams(filters, { includeStatus: false, includePagination: false, includeFocus: false })
  const summaryRequests = [
    [canViewRailway.value, 'railway', '铁路', () => api.get('/logistics/railway/summary/', { params }).then((response) => response.data)],
    [canViewArrivals.value, 'arrivals', '到站', () => loadArrivalSummary(params)],
    [canViewRequests.value, 'requests', '汽车请车', () => api.get('/logistics/requests/summary/', { params }).then((response) => response.data)],
    [canViewTasks.value, 'tasks', '运输任务', () => api.get('/logistics/tasks/summary/', { params }).then((response) => response.data)],
  ].filter(([allowed]) => allowed).map(async ([, key, label, loader]) => {
    try { summaries[key] = await loader() }
    catch (error) { summaries[key] = null; errors.push(apiErrorMessage(error, `${label}统计加载失败。`)) }
  })
  await Promise.all(summaryRequests)
  summaryError.value = [...new Set(errors)].join('；')
  summaryLoading.value = false
}

const loadList = async () => {
  if (activeTab.value === 'overview') { rows.value = []; total.value = 0; listError.value = ''; return }
  listLoading.value = true
  listError.value = ''
  try {
    const { data } = await api.get(dispatchEndpointByTab[activeTab.value], { params: buildDispatchApiParams(filters) })
    rows.value = Array.isArray(data) ? data : (data.results || [])
    total.value = Array.isArray(data) ? data.length : Number(data.count || 0)
  } catch (error) {
    rows.value = []
    total.value = 0
    listError.value = apiErrorMessage(error, '运输调度列表加载失败，请重试。')
  } finally { listLoading.value = false }
}

const loadData = async () => Promise.all([loadSummaries(), loadList()])

const applyFilters = async (resetPage = false) => {
  if (resetPage) filters.page = 1
  await router.push({ path: '/transport/dispatch', query: buildDispatchQuery(filters, { includeFocus: false }) })
}
const resetFilters = () => {
  const tab = activeTab.value
  Object.assign(filters, readDispatchQuery({ tab, page_size: filters.pageSize }))
  applyFilters(true)
}
const clearListFilters = async () => {
  Object.assign(filters, {
    search: '', status: '', dateFrom: '', dateTo: '', hasException: false, overdue: false, page: 1,
  })
  await applyFilters(false)
}
const clearBusinessScope = async () => {
  filters.project = null
  filters.trainGroup = null
  trainGroups.value = []
  trainGroupsLoaded.value = true
  await applyFilters(true)
}
const changeTab = async (tab) => {
  filters.tab = tab
  filters.status = ''
  filters.hasException = false
  filters.overdue = false
  filters.page = 1
  await applyFilters(false)
}
const openQueue = async (tab, status = '') => { filters.tab = tab; filters.status = status; filters.overdue = false; filters.hasException = false; filters.page = 1; await applyFilters(false) }
const openOverdueQueue = async () => { filters.tab = 'tasks'; filters.status = ''; filters.overdue = true; filters.hasException = false; filters.page = 1; await applyFilters(false) }
const openPriorityQueue = async (item) => item.overdue ? openOverdueQueue() : openQueue(item.tab, item.status || '')
const changePage = async (page) => { filters.page = page; await applyFilters(false) }
const changePageSize = async (pageSize) => { filters.pageSize = pageSize; filters.page = 1; await applyFilters(false) }
const handleProjectChange = async () => { filters.trainGroup = null; await loadTrainGroups(); await applyFilters(true) }
const handleTrainGroupChange = async () => { await applyFilters(true) }

const loadProjects = async () => {
  projectsLoading.value = true
  projectsLoadFailed.value = false
  if (!canViewProjects.value) { projectsLoaded.value = true; projectsLoading.value = false; return }
  try { projects.value = await fetchAllPages(api, '/project/projects/', { params: { page_size: 200 } }) }
  catch (error) { projectsLoadFailed.value = true; referenceError.value = apiErrorMessage(error, '批次选项加载失败，可继续使用其他筛选条件。') }
  finally { projectsLoaded.value = true; projectsLoading.value = false }
}
const loadTrainGroups = async () => {
  trainGroups.value = []
  trainGroupsLoading.value = true
  trainGroupsLoaded.value = false
  trainGroupsLoadFailed.value = false
  if (!filters.project || !canViewTrainGroups.value) { trainGroupsLoaded.value = true; trainGroupsLoading.value = false; return }
  try { trainGroups.value = await fetchAllPages(api, '/project/train-groups/', { params: { project: filters.project, page_size: 200 } }) }
  catch (error) { trainGroupsLoadFailed.value = true; referenceError.value = apiErrorMessage(error, '列次选项加载失败。') }
  finally { trainGroupsLoaded.value = true; trainGroupsLoading.value = false }
}

watch([routeSignature, sessionSignature], async () => {
  hydrateFromRoute()
  if (!session.loaded) return
  if (canViewProjects.value && !projectsLoaded.value && !projectsLoading.value) await loadProjects()
  if (filters.project) await loadTrainGroups()
  else trainGroups.value = []
  const focusState = resolveTransportWorkbenchState(filters.focus, canViewTasks.value)
  selectedTaskId.value = focusState.taskId
  workbenchVisible.value = focusState.visible
  await loadData()
}, { immediate: true })

const legacyRoute = (path, { task = null, focus = null } = {}) => ({
  path,
  query: Object.fromEntries([
    ['project', filters.project], ['train_group', filters.trainGroup], ['task', task], ['focus', focus],
  ].filter(([, value]) => value !== null && value !== undefined && value !== '')),
})
const openTask = async (row) => {
  const id = row?.id || row?.task_id
  if (!id) return
  filters.focus = id
  await router.push({ path: '/transport/dispatch', query: buildDispatchQuery(filters) })
}
const handleWorkbenchVisible = async (visible) => {
  workbenchVisible.value = visible
  if (!visible && filters.focus) { filters.focus = null; selectedTaskId.value = null; await router.replace({ path: '/transport/dispatch', query: buildDispatchQuery(filters) }) }
}
const handleWorkbenchActionRequest = ({ action, task } = {}) => {
  if (action?.key === 'assign' && task) openAssignment(task)
}

const rowActions = (row) => Array.isArray(row.allowed_actions) ? row.allowed_actions.map((item) => typeof item === 'string' ? item : item.key || item.action) : []
const canAssign = (row) => has('logistics.change_transporttask') && (rowActions(row).includes('assign') || row.status === 'pending_assign')
const canGenerateTasks = (row) => canChangeRequests.value && (rowActions(row).includes('generate_tasks') || rowActions(row).includes('generate-tasks') || row.status === 'approved')
const generateTasks = async (row) => {
  try {
    await ElMessageBox.confirm(`将按申请 ${row.request_no} 的计划趟次数批量生成运输任务，是否继续？`, '批量生成趟次', { type: 'warning', confirmButtonText: '确认生成' })
    const { data } = await api.post(`/logistics/requests/${row.id}/generate-tasks/`)
    const count = data.created_count ?? data.tasks?.length ?? row.requested_trip_count ?? 1
    ElMessage.success(`已生成 ${count} 个运输任务`)
    await loadData()
  } catch (error) {
    if (error === 'cancel' || error === 'close') return
    ElMessage.error(apiErrorMessage(error, '批量生成运输任务失败。'))
  }
}

const loadAssignmentOptions = async () => {
  if (assignmentRequiredPermissionError.value) {
    vehicles.value = []
    drivers.value = []
    escorts.value = []
    throw new Error(assignmentRequiredPermissionError.value)
  }
  const [vehicleRows, driverRows, escortRows] = await Promise.all([
    canViewVehicles.value ? fetchAllPages(api, '/partner/vehicles/', { params: { is_active: true, page_size: 200 } }) : Promise.resolve([]),
    canViewDrivers.value ? fetchAllPages(api, '/partner/drivers/', { params: { is_active: true, page_size: 200 } }) : Promise.resolve([]),
    canViewEscorts.value ? fetchAllPages(api, '/partner/escorts/', { params: { is_active: true, page_size: 200 } }) : Promise.resolve([]),
  ])
  vehicles.value = vehicleRows.filter((item) => item.is_active !== false)
  drivers.value = driverRows.filter((item) => item.is_active !== false)
  escorts.value = escortRows.filter((item) => item.is_active !== false)
}
const openAssignment = async (row) => {
  assignmentTarget.value = row
  Object.assign(assignment, {
    vehicle: typeof row.vehicle === 'number' ? row.vehicle : row.vehicle?.id || null,
    driver: typeof row.driver === 'number' ? row.driver : row.driver?.id || null,
    escort: typeof row.escort === 'number' ? row.escort : row.escort?.id || null,
    planned_departure_time: row.planned_departure_time || '',
    planned_arrival_time: row.planned_arrival_time || '',
  })
  assignmentError.value = assignmentRequiredPermissionError.value
  assignmentDirty.value = false
  assignmentVisible.value = true
  if (assignmentRequiredPermissionError.value) return
  try { await loadAssignmentOptions() }
  catch (error) { assignmentError.value = apiErrorMessage(error, '车辆和人员选项加载失败。') }
}
const submitAssignment = async () => {
  if (assignmentRequiredPermissionError.value) {
    assignmentError.value = assignmentRequiredPermissionError.value
    return
  }
  if (!(await assignmentFormRef.value?.validate().catch(() => false))) return
  assignmentLoading.value = true
  assignmentError.value = ''
  try {
    const payload = Object.fromEntries(Object.entries(assignment).filter(([, value]) => value !== '' && value !== null))
    await api.post(`/logistics/tasks/${assignmentTarget.value.id}/assign/`, payload)
    assignmentDirty.value = false
    assignmentVisible.value = false
    ElMessage.success('人车已分配，现场任务包已自动建立')
    await loadData()
  } catch (error) {
    assignmentError.value = apiErrorMessage(error, '派车失败，请核对车辆占用和任务状态。')
  } finally { assignmentLoading.value = false }
}

const clearObject = (target) => Object.keys(target).forEach((key) => delete target[key])
const loadRequestRelations = async () => {
  requestTrainGroups.value = []
  arrivalPlans.value = []
  requestContracts.value = []
  if (!requestForm.project) return
  const [trainRows, arrivalRows, contractRows] = await Promise.all([
    has('project.view_traingroup')
      ? fetchAllPages(api, '/project/train-groups/', { params: { project: requestForm.project, page_size: 200 } })
      : Promise.resolve([]),
    has('logistics.view_arrivalplan')
      ? fetchAllPages(api, '/logistics/arrival/', { params: { project: requestForm.project, page_size: 200 } })
      : Promise.resolve([]),
    has('contract.view_contract')
      ? fetchAllPages(api, '/contract/contracts/', { params: { project: requestForm.project, page_size: 200 } })
      : Promise.resolve([]),
  ])
  requestTrainGroups.value = trainRows
  arrivalPlans.value = arrivalRows
  requestContracts.value = contractRows
}
const openRequestDrawer = async () => {
  const selectedProject = projects.value.find((item) => item.id === filters.project)
  Object.assign(requestForm, {
    project: filters.project || null,
    contract: null,
    train_group: filters.trainGroup || null,
    arrival_plan: null,
    request_type: 'highway',
    requested_trip_count: 1,
    cargo_description: '',
    cargo_weight: null,
    pickup_address: selectedProject?.arrival_station_name || '',
    delivery_address: selectedProject?.unload_place || '',
    required_date: '',
    vehicle_requirement: '',
    remark: '',
  })
  clearObject(requestFieldErrors)
  requestDraftId.value = null
  requestError.value = ''
  requestDirty.value = false
  requestVisible.value = true
  try { await loadRequestRelations() }
  catch (error) { requestError.value = apiErrorMessage(error, '请车申请关联选项加载失败。') }
}
const handleRequestProjectChange = async () => {
  requestForm.train_group = null
  requestForm.arrival_plan = null
  requestForm.contract = null
  requestDirty.value = true
  try { await loadRequestRelations() }
  catch (error) { requestError.value = apiErrorMessage(error, '请车申请关联选项加载失败。') }
}
const handleRequestTrainChange = () => {
  requestDirty.value = true
  if (!requestForm.arrival_plan) return
  const selected = arrivalPlans.value.find((item) => item.id === requestForm.arrival_plan)
  const arrivalTrain = selected?.train_group || selected?.railway_plan?.train_group
  if (arrivalTrain && Number(arrivalTrain.id || arrivalTrain) !== Number(requestForm.train_group)) requestForm.arrival_plan = null
}
const normalizeRequestErrors = (error) => {
  const source = error?.response?.data || {}
  if (!source || typeof source !== 'object' || Array.isArray(source)) return {}
  return Object.fromEntries(Object.entries(source).map(([key, value]) => [
    key,
    Array.isArray(value) ? value.map((item) => typeof item === 'string' ? item : JSON.stringify(item)).join('；') : String(value),
  ]))
}
const requestPayload = () => Object.fromEntries(Object.entries(requestForm).filter(([, value]) => value !== '' && value !== null))
const saveVehicleRequest = async (submitAfter) => {
  if (!(await requestFormRef.value?.validate().catch(() => false))) return
  requestSaving.value = true
  requestError.value = ''
  clearObject(requestFieldErrors)
  let draftSaved = false
  try {
    const { data } = requestDraftId.value
      ? await api.patch(`/logistics/requests/${requestDraftId.value}/`, requestPayload())
      : await api.post('/logistics/requests/', requestPayload())
    requestDraftId.value = data.id
    draftSaved = true
    if (submitAfter) await api.post(`/logistics/requests/${requestDraftId.value}/submit/`)
    requestDirty.value = false
    requestVisible.value = false
    ElMessage.success(submitAfter ? '汽车请车申请已提交审批' : '汽车请车草稿已保存')
    filters.tab = 'requests'
    filters.status = submitAfter ? 'pending' : 'draft'
    filters.page = 1
    await router.push({ path: '/transport/dispatch', query: buildDispatchQuery(filters, { includeFocus: false }) })
  } catch (error) {
    Object.assign(requestFieldErrors, normalizeRequestErrors(error))
    requestError.value = draftSaved && submitAfter
      ? `草稿已保存，提交尚未通过：${apiErrorMessage(error, '请核对批次、列次、到站计划和路线。')}`
      : apiErrorMessage(error, '请车申请保存失败，请核对批次、列次、到站计划和路线。')
  } finally { requestSaving.value = false }
}

watch(assignment, () => { if (assignmentVisible.value) assignmentDirty.value = true }, { deep: true })
watch(requestForm, () => { if (requestVisible.value) requestDirty.value = true }, { deep: true })
</script>

<style scoped>
.transport-center { width: 100%; }
.dispatch-context { display: grid; grid-template-columns: minmax(220px, 1fr) minmax(390px, 1.35fr) auto; align-items: center; gap: 16px; margin-bottom: 10px; padding: 14px 18px; border-left: 4px solid var(--erp-primary) !important; }
.dispatch-context small, .dispatch-context strong, .scope-copy span { display: block; }
.dispatch-context small { color: var(--erp-primary); font-size: 10px; font-weight: 900; letter-spacing: .12em; }
.dispatch-context strong { margin-top: 4px; color: var(--erp-navy-900); font-size: 13px; }
.scope-copy span { margin-top: 4px; color: var(--erp-text-muted); font-size: 10px; }
.scope-selectors { display: grid; grid-template-columns: minmax(190px, 1fr) minmax(160px, .8fr) auto; gap: 8px; }
.context-links { display: flex; align-items: center; flex-wrap: wrap; justify-content: flex-end; gap: 7px; }
.context-links span { color: var(--erp-text-muted); font-size: 11px; }
.active-filter-strip { display: flex; align-items: center; flex-wrap: wrap; gap: 7px; margin-bottom: 10px; padding: 9px 14px; }
.active-filter-strip > span { margin-right: 3px; color: var(--erp-text-muted); font-size: 11px; font-weight: 700; }
.dispatch-metrics { grid-template-columns: repeat(auto-fit, minmax(136px, 1fr)); margin-bottom: 16px; }
.metric-action { display: block; min-width: 0; padding: 0; border: 0; border-radius: 7px; background: transparent; text-align: inherit; cursor: pointer; }
.metric-action :deep(.metric-card) { height: 100%; transition: border-color .18s ease, transform .18s ease, box-shadow .18s ease; }
.metric-action:hover :deep(.metric-card), .metric-action:focus-visible :deep(.metric-card) { border-color: var(--erp-orange); box-shadow: 0 6px 18px rgba(31, 47, 68, .1); transform: translateY(-1px); }
.permission-empty { margin-bottom: 16px; }
.dispatch-workspace { padding: 0; overflow: hidden; }
.dispatch-tabs { padding: 0 18px; }
.dispatch-tabs :deep(.el-tabs__header) { margin-bottom: 0; }
.dispatch-tabs :deep(.el-tabs__content) { display: none; }
.overview-heading { padding: 18px 20px 4px; }
.overview-heading strong, .overview-heading small { display: block; }
.overview-heading strong { color: var(--erp-navy-900); }
.overview-heading small { margin-top: 3px; color: var(--erp-text-muted); font-size: 11px; }
.queue-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 10px; padding: 14px 20px 20px; }
.queue-grid button { display: grid; gap: 5px; min-width: 0; padding: 15px; border: 1px solid var(--erp-border); border-left: 3px solid var(--erp-orange); border-radius: 7px; background: var(--erp-surface); color: var(--erp-text); text-align: left; cursor: pointer; }
.queue-grid button:hover { background: var(--erp-surface-soft); border-color: var(--erp-orange); }
.queue-grid span, .queue-grid small { overflow: hidden; color: var(--erp-text-muted); font-size: 11px; text-overflow: ellipsis; white-space: nowrap; }
.queue-grid strong { color: var(--erp-navy-900); font-size: 24px; }
.overview-empty-state, .first-run-guide { margin: 14px 20px 22px; padding: 22px; border: 1px dashed var(--erp-border-strong); border-radius: 8px; background: var(--erp-surface-soft); }
.overview-empty-state > strong, .first-run-copy strong { color: var(--erp-navy-900); font-size: 16px; }
.overview-empty-state > p, .first-run-copy p { margin: 7px 0 14px; color: var(--erp-text-muted); font-size: 12px; line-height: 1.6; }
.first-run-steps { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 9px; margin-top: 15px; }
.first-run-steps article { display: flex; gap: 10px; min-width: 0; padding: 14px; border: 1px solid var(--erp-border); border-radius: 7px; background: white; }
.first-run-steps article > span { color: var(--erp-orange); font-size: 17px; font-weight: 900; }
.first-run-steps strong { color: var(--erp-navy-900); font-size: 12px; }
.first-run-steps p { min-height: 48px; margin: 5px 0 7px; color: var(--erp-text-muted); font-size: 11px; line-height: 1.5; }
.all-clear-overview { margin: 14px 20px 22px; }
.overview-guide { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border-top: 1px solid var(--erp-border); background: var(--erp-surface-soft); }
.overview-guide--compact { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.overview-guide article { display: flex; gap: 11px; min-width: 0; padding: 18px; border-right: 1px solid var(--erp-border); }
.overview-guide article:last-child { border-right: 0; }
.overview-guide article > span { color: var(--erp-border-strong); font-size: 20px; font-weight: 900; }
.overview-guide strong { color: var(--erp-navy-900); font-size: 12px; }
.overview-guide p { margin: 5px 0 0; color: var(--erp-text-muted); font-size: 11px; line-height: 1.5; }
.dispatch-filters { display: grid; grid-template-columns: minmax(260px, 1.4fr) minmax(150px, .6fr) minmax(290px, 1fr) auto auto minmax(290px, auto); gap: 9px; align-items: center; padding: 16px 18px; border-top: 1px solid var(--erp-border); border-bottom: 1px solid var(--erp-border); background: var(--erp-surface-soft); }
.dispatch-filters :deep(.el-date-editor) { width: 100%; }
.filter-actions { display: flex; gap: 7px; }
.reference-warning { padding: 10px 18px; border-bottom: 1px solid #f3dfb5; background: #fff9ed; color: #8a651d; font-size: 11px; }
.page-error { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-bottom: 14px; }
.dispatch-workspace > .page-error { margin: 14px 18px; }
.dispatch-table { min-height: 180px; padding: 0 18px; }
.list-empty-state { display: grid; justify-items: center; min-height: 210px; padding: 45px 18px; text-align: center; }
.list-empty-state strong { color: var(--erp-navy-900); font-size: 16px; }
.list-empty-state p { max-width: 560px; margin: 8px 0 15px; color: var(--erp-text-muted); font-size: 12px; line-height: 1.6; }
.primary-link { display: grid; gap: 3px; padding: 0; border: 0; background: transparent; color: var(--erp-primary); text-align: left; cursor: pointer; }
.primary-link strong, .primary-link small, .stack-cell strong, .stack-cell small { display: block; }
.primary-link small, .stack-cell small { color: var(--erp-text-muted); font-size: 11px; }
.exception-source { display: flex; align-items: center; gap: 6px; }
.exception-source small { color: var(--erp-text-muted); font-size: 11px; }
.pagination-bar { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 14px 18px; border-top: 1px solid var(--erp-border); color: var(--erp-text-muted); font-size: 12px; }
.assignment-error { margin-bottom: 14px; }
.assignment-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0 12px; }
.assignment-grid--two { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.assignment-grid :deep(.el-select), .assignment-grid :deep(.el-date-editor) { width: 100%; }
.request-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 12px; }
.request-grid--three { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.request-grid :deep(.el-select), .request-grid :deep(.el-input-number), .request-grid :deep(.el-date-editor) { width: 100%; }
@media (max-width: 1550px) {
  .queue-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .dispatch-context { grid-template-columns: minmax(210px, .8fr) minmax(350px, 1.2fr); }
  .context-links { grid-column: 1 / -1; justify-content: flex-start; }
  .dispatch-filters { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .filter-actions { justify-content: flex-end; grid-column: 1 / -1; }
}
@media (max-width: 1100px) {
  .overview-guide, .first-run-steps { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .dispatch-context { grid-template-columns: 1fr; align-items: flex-start; }
  .scope-selectors { width: 100%; }
  .context-links { justify-content: flex-start; }
}
</style>
