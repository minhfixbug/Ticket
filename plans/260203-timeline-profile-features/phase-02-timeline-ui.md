---
phase: 2
title: "Ticket Timeline UI Component"
status: pending
effort: 1h
---

# Phase 2: Ticket Timeline UI Component

## Context Links
- Template: `app/templates/technician/ticket_detail.html`
- Existing patterns: holdModal, completeModal, messages section

## Overview
Add visual timeline section showing ticket history in technician portal.

## Requirements

### Functional
- Display timeline below Actions section
- Show: status changes, assignments, comments, attachments
- Each event shows: icon, action description, actor, timestamp, notes
- Chronological order (oldest first)

### Non-functional
- Reuse existing CSS variables
- Use escapeHtml() for XSS prevention
- Match existing card styling

## Architecture

```
Timeline Section
├── section-card container
├── section-title "Activity Timeline"
└── timeline-list
    └── timeline-item (per event)
        ├── timeline-icon (color-coded by action type)
        ├── timeline-content
        │   ├── action description
        │   ├── actor name
        │   └── note (if present)
        └── timeline-time
```

## Implementation Steps

### 1. Add CSS for timeline (in extra_css block)

```css
/* Timeline */
.timeline-list {
    position: relative;
    padding-left: 2rem;
}

.timeline-list::before {
    content: '';
    position: absolute;
    left: 0.5rem;
    top: 0;
    bottom: 0;
    width: 2px;
    background: var(--border-color);
}

.timeline-item {
    position: relative;
    padding-bottom: 1.5rem;
}

.timeline-item:last-child {
    padding-bottom: 0;
}

.timeline-icon {
    position: absolute;
    left: -1.5rem;
    width: 1.25rem;
    height: 1.25rem;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    background: var(--bg-card);
    border: 2px solid var(--border-color);
}

.timeline-icon svg {
    width: 0.75rem;
    height: 0.75rem;
}

.timeline-icon.status { border-color: #10b981; color: #10b981; }
.timeline-icon.assign { border-color: #0dcaf0; color: #0dcaf0; }
.timeline-icon.comment { border-color: #6366f1; color: #6366f1; }
.timeline-icon.attachment { border-color: #f59e0b; color: #f59e0b; }
.timeline-icon.create { border-color: #8b5cf6; color: #8b5cf6; }

.timeline-content {
    background: var(--bg-body);
    padding: 0.75rem 1rem;
    border-radius: 8px;
}

.timeline-action {
    font-weight: 500;
    margin-bottom: 0.25rem;
}

.timeline-actor {
    font-size: 0.8125rem;
    color: var(--text-secondary);
}

.timeline-note {
    font-size: 0.875rem;
    color: var(--text-secondary);
    margin-top: 0.5rem;
    font-style: italic;
}

.timeline-time {
    font-size: 0.75rem;
    color: var(--text-muted);
    margin-top: 0.25rem;
}
```

### 2. Add timeline section in renderTicket() function

Add after the Description section:

```javascript
<!-- Timeline -->
<div class="section-card">
    <h3 class="section-title">Activity Timeline</h3>
    <div id="timelineContainer">
        <div class="text-muted">Loading timeline...</div>
    </div>
</div>
```

### 3. Add loadTimeline() function

```javascript
async function loadTimeline() {
    const container = document.getElementById('timelineContainer');
    try {
        const response = await fetch(`/api/tickets/${ticketId}/timeline`, { credentials: 'include' });
        if (!response.ok) {
            container.innerHTML = '<div class="text-muted">Could not load timeline</div>';
            return;
        }
        const data = await response.json();
        renderTimeline(data.data || []);
    } catch (error) {
        console.error('Error loading timeline:', error);
        container.innerHTML = '<div class="text-muted">Could not load timeline</div>';
    }
}

function getTimelineIcon(action) {
    const iconMap = {
        'ticket.created': { class: 'create', icon: '<path d="M12 5v14M5 12h14"/>' },
        'ticket.claimed': { class: 'assign', icon: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="m16 11 2 2 4-4"/>' },
        'ticket.assigned': { class: 'assign', icon: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>' },
        'ticket.started': { class: 'status', icon: '<path d="m5 12 5 5L20 7"/>' },
        'ticket.on_hold': { class: 'status', icon: '<rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/>' },
        'ticket.completed': { class: 'status', icon: '<path d="m5 12 5 5L20 7"/>' },
        'ticket.closed': { class: 'status', icon: '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>' },
        'message.created': { class: 'comment', icon: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>' },
        'attachment.uploaded': { class: 'attachment', icon: '<path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/>' }
    };
    return iconMap[action] || { class: 'status', icon: '<circle cx="12" cy="12" r="10"/>' };
}

function formatAction(action) {
    const actionMap = {
        'ticket.created': 'Ticket created',
        'ticket.claimed': 'Ticket claimed',
        'ticket.assigned': 'Ticket assigned',
        'ticket.started': 'Work started',
        'ticket.on_hold': 'Put on hold',
        'ticket.completed': 'Work completed',
        'ticket.closed': 'Ticket closed',
        'message.created': 'Message sent',
        'attachment.uploaded': 'Attachment added'
    };
    return actionMap[action] || action.replace('.', ' ').replace('_', ' ');
}

function renderTimeline(events) {
    const container = document.getElementById('timelineContainer');
    if (!container) return;

    if (events.length === 0) {
        container.innerHTML = '<div class="text-muted">No activity yet</div>';
        return;
    }

    container.innerHTML = `
        <div class="timeline-list">
            ${events.map(event => {
                const icon = getTimelineIcon(event.action);
                return `
                    <div class="timeline-item">
                        <div class="timeline-icon ${icon.class}">
                            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">${icon.icon}</svg>
                        </div>
                        <div class="timeline-content">
                            <div class="timeline-action">${escapeHtml(formatAction(event.action))}</div>
                            <div class="timeline-actor">by ${escapeHtml(event.actor_name)}</div>
                            ${event.note ? `<div class="timeline-note">${escapeHtml(event.note)}</div>` : ''}
                            <div class="timeline-time">${formatDate(event.created_at)}</div>
                        </div>
                    </div>
                `;
            }).join('')}
        </div>
    `;
}
```

### 4. Call loadTimeline() in loadTicket()

Add after `loadAttachments()`:
```javascript
loadTimeline();
```

## Related Code Files
- Modify: `app/templates/technician/ticket_detail.html`

## Todo List
- [ ] Add timeline CSS styles
- [ ] Add timeline section in renderTicket()
- [ ] Add loadTimeline() and renderTimeline() functions
- [ ] Add icon and action formatting helpers
- [ ] Call loadTimeline() after ticket loads

## Success Criteria
- Timeline displays all audit events for ticket
- Icons are color-coded by event type
- Actor names and timestamps display correctly
- Notes show when present
