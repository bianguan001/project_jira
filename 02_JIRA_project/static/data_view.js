// 数据展示页面JavaScript逻辑
let currentData = null;
let allIssues = [];  // 全部数据
let filteredIssues = [];  // 筛选后的数据

function fetchData() {
    // 重置所有状态
    console.log('[前端] 重置页面状态...');
    currentData = null;
    
    // 第一步: 先获取数据总数
    document.getElementById('loadingSpinner').style.display = 'block';
    hideAllContainers();
    
    const subProjectId = window.location.pathname.split('/')[2];
    
    console.log('[前端] 开始获取数据总数...');
    
    fetch(`/api/sub_project/${subProjectId}/count`)
        .then(res => res.json())
        .then(data => {
            if (data.status !== 0) {
                document.getElementById('loadingSpinner').style.display = 'none';
                showError(data.msg, data);
                return;
            }
            
            const total = data.total;
            console.log(`[前端] 数据总数: ${total}`);
            
            // 如果数据量大，给出提示
            if (total > 500) {
                const confirmMsg = `查询到 ${total} 条数据，数据量较大可能需要较长时间加载。

是否继续加载？

建议：
- 数据量超过1000条时，建议优化查询条件
- 可以添加时间范围等条件缩小范围`;
                if (!confirm(confirmMsg)) {
                    document.getElementById('loadingSpinner').style.display = 'none';
                    alert('已取消加载');
                    return;
                }
            }
            
            // 第二步: 加载详细数据
            console.log('[前端] 开始加载详细数据...');
            fetchDetailData(subProjectId, total);
        })
        .catch(err => {
            document.getElementById('loadingSpinner').style.display = 'none';
            alert('获取数据总数失败: ' + err);
            console.error('请求错误:', err);
        });
}

function fetchDetailData(subProjectId, expectedTotal) {
    console.log(`[前端] 开始加载 ${expectedTotal} 条详细数据...`);
    
    fetch(`/api/sub_project/${subProjectId}/fetch_data`)
        .then(res => res.json())
        .then(data => {
            document.getElementById('loadingSpinner').style.display = 'none';
            
            if (data.status !== 0) {
                showError(data.msg, data);
                return;
            }
            
            console.log(`[前端] 成功加载 ${data.total} 条数据`);
            currentData = data;
            renderData(data);
        })
        .catch(err => {
            document.getElementById('loadingSpinner').style.display = 'none';
            alert('加载详细数据失败: ' + err);
            console.error('请求错误:', err);
        });
}

function showError(msg, data) {
    const errorMsg = `${msg}`;
    alert(errorMsg);
    console.error('错误详情:', data);
}

function hideAllContainers() {
    console.log('[前端] 隐藏所有容器...');
    ['statsCards', 'crossTableContainer', 'detailTableContainer'].forEach(id => {
        const element = document.getElementById(id);
        if (element) {
            element.style.display = 'none';
        }
    });
    
    // 清空表格内容
    const tbody = document.getElementById('detailTableBody');
    if (tbody) {
        tbody.innerHTML = '';
    }
}

function renderData(data) {
    console.log('[前端] 开始渲染数据...');
    
    // 保存全部数据
    allIssues = data.issues;
    filteredIssues = data.issues;
    
    // 统计卡片和JQL
    document.getElementById('statsCards').style.display = 'block';
    document.getElementById('totalCount').textContent = data.total;
    document.getElementById('jqlText').textContent = data.jql;
    
    // 初始化经办人下拉框
    initAssigneeFilter();
    
    // 交叉表
    renderCrossTable(data.cross_table);
    
    // 详细表格
    renderDetailTable(filteredIssues);
    
    console.log('[前端] 数据渲染完成!');
}

function renderCrossTable(crossTable) {
    const container = document.getElementById('crossTableContent');
    
    // 按合计从高到低排序
    const sortedData = [...crossTable.data].sort((a, b) => b.total - a.total);
    
    let html = '<table class="table table-bordered table-sm"><thead><tr><th>经办人 \\ 状态</th>';
    
    crossTable.statuses.forEach(status => {
        html += `<th>${status}</th>`;
    });
    html += '<th class="table-primary"><strong>合计</strong></th></tr></thead><tbody>';
    
    sortedData.forEach(row => {
        html += `<tr><td><strong>${row.assignee}</strong></td>`;
        crossTable.statuses.forEach(status => {
            const count = row.statuses[status] || 0;
            html += `<td class="text-center">${count > 0 ? count : '-'}</td>`;
        });
        html += `<td class="table-primary text-center"><strong>${row.total}</strong></td></tr>`;
    });
    
    html += '<tr class="table-warning"><td><strong>合计</strong></td>';
    crossTable.statuses.forEach(status => {
        html += `<td class="text-center"><strong>${crossTable.status_totals[status] || 0}</strong></td>`;
    });
    html += `<td class="table-primary text-center"><strong>${crossTable.grand_total}</strong></td></tr>`;
    html += '</tbody></table>';
    
    container.innerHTML = html;
    document.getElementById('crossTableContainer').style.display = 'block';
}

function renderDetailTable(issues) {
    const tbody = document.getElementById('detailTableBody');
    tbody.innerHTML = '';
    
    issues.forEach((issue, index) => {
        const row = tbody.insertRow();
        
        // 判断7天更新的样式
        const updateClass = issue.has_recent_update === '有' ? 'has-update-yes' : 'has-update-no';
        
        row.innerHTML = `
            <td>${index + 1}</td>
            <td><a href="https://jira.cvte.com/browse/${issue.jira_id}" target="_blank">${issue.jira_id}</a></td>
            <td title="${issue.summary}">${issue.summary}</td>
            <td>${issue.assignee}</td>
            <td>${issue.developer || '-'}</td>
            <td>${issue.created}</td>
            <td>${issue.issuetype}</td>
            <td>${issue.status}</td>
            <td>${issue.reporter}</td>
            <td>${issue.duedate || '-'}</td>
            <td class="${updateClass}">${issue.has_recent_update}</td>
        `;
    });
    
    document.getElementById('detailTableContainer').style.display = 'block';
}

// 页面加载时初始化
window.addEventListener('load', function() {
    console.log('[前端] 页面加载完成,自动获取数据...');
    fetchData();
});

// 初始化经办人筛选器
function initAssigneeFilter() {
    const assigneeSet = new Set();
    allIssues.forEach(issue => {
        if (issue.assignee) {
            assigneeSet.add(issue.assignee);
        }
    });
    
    const assigneeFilter = document.getElementById('filterAssignee');
    assigneeFilter.innerHTML = '<option value="all">全部</option>';
    
    Array.from(assigneeSet).sort().forEach(assignee => {
        const option = document.createElement('option');
        option.value = assignee;
        option.textContent = assignee;
        assigneeFilter.appendChild(option);
    });
}

// 应用筛选
function applyFilters() {
    const filter7Days = document.getElementById('filter7Days').value;
    const filterAssignee = document.getElementById('filterAssignee').value;
    
    filteredIssues = allIssues.filter(issue => {
        // 7天更新筛选
        if (filter7Days !== 'all') {
            const match7Days = filter7Days === 'yes' ? '有' : '无';
            if (issue.has_recent_update !== match7Days) {
                return false;
            }
        }
        
        // 经办人筛选
        if (filterAssignee !== 'all') {
            if (issue.assignee !== filterAssignee) {
                return false;
            }
        }
        
        return true;
    });
    
    // 重新渲染表格
    renderDetailTable(filteredIssues);
    
    // 更新筛选计数
    const filteredCount = document.getElementById('filteredCount');
    const filterCountRow = document.getElementById('filterCountRow');
    
    if (filteredIssues.length !== allIssues.length) {
        filteredCount.textContent = `已筛选: ${filteredIssues.length} / ${allIssues.length} 条数据`;
        filterCountRow.style.display = 'block';
    } else {
        filteredCount.textContent = '';
        filterCountRow.style.display = 'none';
    }
}

// 重置筛选
function resetFilters() {
    document.getElementById('filter7Days').value = 'all';
    document.getElementById('filterAssignee').value = 'all';
    applyFilters();
}

// 跳转到Jira汇总页面
function jumpToJira() {
    if (!filteredIssues || filteredIssues.length === 0) {
        alert('没有数据可跳转');
        return;
    }
    
    // 提取所有key
    const keys = filteredIssues.map(issue => issue.jira_id);
    
    // 构建JQL
    const jql = `key in (${keys.join(',')})`;
    
    // URL编码
    const encodedJql = encodeURIComponent(jql);
    
    // 构建完整URL
    const url = `https://jira.cvte.com/issues/?jql=${encodedJql}`;
    
    // 新窗口打开
    window.open(url, '_blank');
}
