---
title: "Phase 3: Frontend Template"
status: pending
effort: 1.5h
---

# Phase 3: Frontend Template

## Overview

Create `all_tickets.html` template with table, filters, pagination, and SLA indicators.

## Context Links

- Manager Dashboard: `app/templates/manager/dashboard.html` (Bootstrap 5.3 pattern)
- Page Routes: `app/routes/pages.py`

## Requirements

- Table columns: Ticket ID, Subject, Priority, Status, Technician, Created, Closed, Resolution Time
- Filters: Status dropdown, Priority dropdown, Technician dropdown, Date range pickers, Search input
- Pagination controls
- Resolution Time: "Xd Yh" format with SLA badge (green/red)
- Responsive design

## Files to Create/Modify

### 1. New: `app/templates/manager/all_tickets.html`

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>All Tickets - Service Ticket System</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Inter', sans-serif; background: #f8f9fa; }
        .card { border: none; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
        .table th { font-weight: 600; font-size: 0.85rem; text-transform: uppercase; color: #6c757d; }
        .badge-priority-critical { background: #dc3545; }
        .badge-priority-high { background: #fd7e14; }
        .badge-priority-medium { background: #ffc107; color: #212529; }
        .badge-priority-low { background: #198754; }
        .badge-status { font-size: 0.75rem; }
        .sla-on-time { color: #198754; font-weight: 500; }
        .sla-breached { color: #dc3545; font-weight: 500; }
        .sla-pending { color: #6c757d; }
        .filter-section { background: #fff; padding: 1rem; border-radius: 0.5rem; margin-bottom: 1rem; }
        .clickable-row { cursor: pointer; }
        .clickable-row:hover { background: #f8f9fa; }
    </style>
</head>
<body>
    <!-- Navigation (copy from dashboard.html navbar section) -->
    <nav class="navbar navbar-expand-lg navbar-light bg-white border-bottom">
        <div class="container-fluid">
            <a class="navbar-brand" href="/manager">Service Manager</a>
            <div class="navbar-nav">
                <a class="nav-link" href="/manager">Dashboard</a>
                <a class="nav-link active" href="/manager/tickets">All Tickets</a>
            </div>
            <div class="navbar-nav ms-auto">
                <span class="nav-link">{{ current_user.full_name }}</span>
                <a class="nav-link" href="/auth/logout">Logout</a>
            </div>
        </div>
    </nav>

    <div class="container-fluid py-4">
        <h4 class="mb-4">All Tickets</h4>

        <!-- Filters -->
        <div class="filter-section">
            <div class="row g-3">
                <div class="col-md-2">
                    <label class="form-label">Status</label>
                    <select id="filterStatus" class="form-select form-select-sm">
                        <option value="">All Status</option>
                        <option value="new">New</option>
                        <option value="assigned">Assigned</option>
                        <option value="in_progress">In Progress</option>
                        <option value="on_hold">On Hold</option>
                        <option value="pending_signoff">Pending Sign-off</option>
                        <option value="closed">Closed</option>
                        <option value="canceled">Canceled</option>
                    </select>
                </div>
                <div class="col-md-2">
                    <label class="form-label">Priority</label>
                    <select id="filterPriority" class="form-select form-select-sm">
                        <option value="">All Priority</option>
                        <option value="critical">Critical</option>
                        <option value="high">High</option>
                        <option value="medium">Medium</option>
                        <option value="low">Low</option>
                    </select>
                </div>
                <div class="col-md-2">
                    <label class="form-label">Technician</label>
                    <select id="filterTechnician" class="form-select form-select-sm">
                        <option value="">All Technicians</option>
                    </select>
                </div>
                <div class="col-md-2">
                    <label class="form-label">From Date</label>
                    <input type="date" id="filterDateFrom" class="form-control form-control-sm">
                </div>
                <div class="col-md-2">
                    <label class="form-label">To Date</label>
                    <input type="date" id="filterDateTo" class="form-control form-control-sm">
                </div>
                <div class="col-md-2">
                    <label class="form-label">Search</label>
                    <input type="text" id="filterSearch" class="form-control form-control-sm" placeholder="ID or subject...">
                </div>
            </div>
            <div class="row mt-3">
                <div class="col-12">
                    <button id="btnApplyFilters" class="btn btn-primary btn-sm">Apply Filters</button>
                    <button id="btnClearFilters" class="btn btn-outline-secondary btn-sm">Clear</button>
                </div>
            </div>
        </div>

        <!-- Table -->
        <div class="card">
            <div class="card-body p-0">
                <div class="table-responsive">
                    <table class="table table-hover mb-0">
                        <thead class="table-light">
                            <tr>
                                <th>ID</th>
                                <th>Subject</th>
                                <th>Priority</th>
                                <th>Status</th>
                                <th>Technician</th>
                                <th>Created</th>
                                <th>Closed</th>
                                <th>Resolution Time</th>
                            </tr>
                        </thead>
                        <tbody id="ticketsTableBody">
                            <tr><td colspan="8" class="text-center py-4">Loading...</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>
        </div>

        <!-- Pagination -->
        <div class="d-flex justify-content-between align-items-center mt-3">
            <div id="paginationInfo" class="text-muted small">Showing 0-0 of 0</div>
            <nav>
                <ul class="pagination pagination-sm mb-0" id="paginationControls"></ul>
            </nav>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        let currentPage = 1;
        const limit = 20;

        // Priority badge class
        function getPriorityBadge(priority) {
            const classes = {
                'critical': 'badge-priority-critical',
                'high': 'badge-priority-high',
                'medium': 'badge-priority-medium',
                'low': 'badge-priority-low'
            };
            return `<span class="badge ${classes[priority] || 'bg-secondary'}">${priority}</span>`;
        }

        // Status badge
        function getStatusBadge(status) {
            const labels = {
                'new': 'New', 'assigned': 'Assigned', 'in_progress': 'In Progress',
                'on_hold': 'On Hold', 'pending_signoff': 'Pending Sign-off',
                'closed': 'Closed', 'canceled': 'Canceled'
            };
            const colors = {
                'new': 'bg-info', 'assigned': 'bg-primary', 'in_progress': 'bg-warning text-dark',
                'on_hold': 'bg-secondary', 'pending_signoff': 'bg-purple',
                'closed': 'bg-success', 'canceled': 'bg-dark'
            };
            return `<span class="badge badge-status ${colors[status] || 'bg-secondary'}">${labels[status] || status}</span>`;
        }

        // SLA indicator
        function getSlaIndicator(resolutionTime, slaStatus) {
            if (resolutionTime === '-') return '-';
            const cls = slaStatus === 'breached' ? 'sla-breached' : (slaStatus === 'on_time' ? 'sla-on-time' : 'sla-pending');
            const icon = slaStatus === 'breached' ? '!' : (slaStatus === 'on_time' ? '✓' : '');
            return `<span class="${cls}">${icon} ${resolutionTime}</span>`;
        }

        // Format date
        function formatDate(isoString) {
            if (!isoString) return '-';
            const d = new Date(isoString);
            return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
        }

        // Load technicians for filter
        async function loadTechnicians() {
            try {
                const res = await fetch('/api/manager/technicians/list');
                const data = await res.json();
                const select = document.getElementById('filterTechnician');
                data.data.forEach(t => {
                    const opt = document.createElement('option');
                    opt.value = t.id;
                    opt.textContent = t.full_name;
                    select.appendChild(opt);
                });
            } catch (e) { console.error('Failed to load technicians', e); }
        }

        // Load tickets
        async function loadTickets(page = 1) {
            currentPage = page;
            const params = new URLSearchParams({
                page, limit,
                status: document.getElementById('filterStatus').value,
                priority: document.getElementById('filterPriority').value,
                technician_id: document.getElementById('filterTechnician').value,
                date_from: document.getElementById('filterDateFrom').value,
                date_to: document.getElementById('filterDateTo').value,
                search: document.getElementById('filterSearch').value
            });

            try {
                const res = await fetch(`/api/manager/tickets/all?${params}`);
                const data = await res.json();
                renderTable(data.data);
                renderPagination(data.total, data.page, data.total_pages);
            } catch (e) {
                console.error('Failed to load tickets', e);
                document.getElementById('ticketsTableBody').innerHTML =
                    '<tr><td colspan="8" class="text-center text-danger py-4">Error loading tickets</td></tr>';
            }
        }

        // Render table rows
        function renderTable(tickets) {
            const tbody = document.getElementById('ticketsTableBody');
            if (!tickets.length) {
                tbody.innerHTML = '<tr><td colspan="8" class="text-center py-4 text-muted">No tickets found</td></tr>';
                return;
            }
            tbody.innerHTML = tickets.map(t => `
                <tr class="clickable-row" onclick="window.location='/manager/tickets/${t.id}'">
                    <td><strong>#${t.id}</strong></td>
                    <td>${t.subject}</td>
                    <td>${getPriorityBadge(t.priority)}</td>
                    <td>${getStatusBadge(t.status)}</td>
                    <td>${t.technician ? t.technician.full_name : '<span class="text-muted">Unassigned</span>'}</td>
                    <td>${formatDate(t.created_at)}</td>
                    <td>${formatDate(t.closed_at)}</td>
                    <td>${getSlaIndicator(t.resolution_time, t.sla_status)}</td>
                </tr>
            `).join('');
        }

        // Render pagination
        function renderPagination(total, page, totalPages) {
            const start = (page - 1) * limit + 1;
            const end = Math.min(page * limit, total);
            document.getElementById('paginationInfo').textContent =
                total > 0 ? `Showing ${start}-${end} of ${total}` : 'No results';

            const controls = document.getElementById('paginationControls');
            if (totalPages <= 1) { controls.innerHTML = ''; return; }

            let html = `<li class="page-item ${page === 1 ? 'disabled' : ''}">
                <a class="page-link" href="#" onclick="loadTickets(${page - 1}); return false;">Prev</a></li>`;

            for (let i = 1; i <= totalPages; i++) {
                if (i === 1 || i === totalPages || (i >= page - 2 && i <= page + 2)) {
                    html += `<li class="page-item ${i === page ? 'active' : ''}">
                        <a class="page-link" href="#" onclick="loadTickets(${i}); return false;">${i}</a></li>`;
                } else if (i === page - 3 || i === page + 3) {
                    html += '<li class="page-item disabled"><span class="page-link">...</span></li>';
                }
            }

            html += `<li class="page-item ${page === totalPages ? 'disabled' : ''}">
                <a class="page-link" href="#" onclick="loadTickets(${page + 1}); return false;">Next</a></li>`;
            controls.innerHTML = html;
        }

        // Event listeners
        document.getElementById('btnApplyFilters').addEventListener('click', () => loadTickets(1));
        document.getElementById('btnClearFilters').addEventListener('click', () => {
            document.getElementById('filterStatus').value = '';
            document.getElementById('filterPriority').value = '';
            document.getElementById('filterTechnician').value = '';
            document.getElementById('filterDateFrom').value = '';
            document.getElementById('filterDateTo').value = '';
            document.getElementById('filterSearch').value = '';
            loadTickets(1);
        });
        document.getElementById('filterSearch').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') loadTickets(1);
        });

        // Init
        loadTechnicians();
        loadTickets(1);
    </script>
</body>
</html>
```

### 2. Modify: `app/routes/pages.py`

Add route for the all tickets page:

```python
@pages_bp.get("/manager/tickets")
@login_required
def manager_all_tickets():
    """All tickets page for managers."""
    if current_user.role not in [UserRole.SERVICE_MANAGER, UserRole.SYSTEM_ADMIN]:
        return redirect(url_for("pages.home"))
    return render_template("manager/all_tickets.html")
```

## Implementation Steps

1. [ ] Create `all_tickets.html` template
2. [ ] Add page route in `pages.py`
3. [ ] Test page loads correctly
4. [ ] Verify filters work
5. [ ] Verify pagination works
6. [ ] Test SLA indicators display correctly

## Validation

- Open browser to `/manager/tickets`
- Apply various filters and verify results
- Click pagination controls
- Verify SLA colors: green for on-time, red for breached
