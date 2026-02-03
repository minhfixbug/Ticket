---
phase: 3
title: "View Profile Modal"
status: pending
effort: 1h
---

# Phase 3: View Profile Modal

## Context Links
- Template: `app/templates/manager/dashboard.html`
- User model: `app/models/user.py`
- Manager routes: `app/routes/manager.py`

## Overview
Add "View Profile" button on team member cards that opens a modal with user details.

## Requirements

### Functional
- "View Profile" button on each team member card
- Modal shows: avatar, full_name, email, phone, role, status, member since
- Close button and click-outside-to-close

### Non-functional
- Match existing modal styling (holdModal, completeModal patterns)
- Use CSS variables for theming
- XSS prevention via escapeHtml()

## Architecture

```
Profile Modal
├── Bootstrap 5 modal structure
├── Modal header with close button
├── Modal body
│   ├── Avatar (large, centered)
│   ├── Name and role
│   ├── Contact info (email, phone)
│   └── Account info (status, created_at)
└── Modal footer (Close button)
```

## Implementation Steps

### 1. Check if user API exists or create one

If `/api/users/<id>` doesn't exist, use inline data from team member rendering (simpler approach).

### 2. Add modal HTML (after existing modals)

```html
<!-- View Profile Modal -->
<div class="modal fade" id="profileModal" tabindex="-1">
    <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title">Team Member Profile</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body text-center" id="profileModalBody">
                <!-- Content populated by JS -->
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
            </div>
        </div>
    </div>
</div>
```

### 3. Add CSS for profile modal content

```css
/* Profile Modal */
.profile-avatar-large {
    width: 80px;
    height: 80px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    font-weight: 600;
    font-size: 1.75rem;
    margin: 0 auto 1rem;
    overflow: hidden;
}

.profile-avatar-large img {
    width: 100%;
    height: 100%;
    object-fit: cover;
}

.profile-name {
    font-size: 1.25rem;
    font-weight: 600;
    margin-bottom: 0.25rem;
}

.profile-role {
    color: var(--text-secondary);
    margin-bottom: 1rem;
}

.profile-info-list {
    text-align: left;
    margin-top: 1rem;
}

.profile-info-item {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.75rem 0;
    border-bottom: 1px solid var(--border-color);
}

.profile-info-item:last-child {
    border-bottom: none;
}

.profile-info-item svg {
    width: 18px;
    height: 18px;
    color: var(--text-muted);
    flex-shrink: 0;
}

.profile-info-label {
    font-size: 0.75rem;
    color: var(--text-muted);
    text-transform: uppercase;
}

.profile-info-value {
    font-weight: 500;
}

.profile-status-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.375rem;
    padding: 0.25rem 0.75rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 500;
}

.profile-status-badge.active {
    background: #d1fae5;
    color: #065f46;
}

.profile-status-badge.inactive {
    background: #fee2e2;
    color: #991b1b;
}
```

### 4. Add "View Profile" button to team cards

In the team card rendering function, modify team-actions div:

```javascript
<div class="team-actions">
    <button class="btn btn-outline-custom" onclick="showProfileModal(${member.id})">
        <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
            <circle cx="12" cy="7" r="4"/>
        </svg>
        View Profile
    </button>
    <!-- existing assign button -->
</div>
```

### 5. Add showProfileModal() function

```javascript
// Store team members data for modal lookup
let teamMembersData = [];

function showProfileModal(userId) {
    const member = teamMembersData.find(m => m.id === userId);
    if (!member) return;

    const avatarColors = ['#6366f1', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#0ea5e9'];
    const colorIndex = member.id % avatarColors.length;
    const avatarColor = avatarColors[colorIndex];
    const initials = member.full_name ? member.full_name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2) : '??';

    const avatarContent = member.avatar_url
        ? `<img src="${escapeHtml(member.avatar_url)}" alt="${escapeHtml(member.full_name)}">`
        : initials;

    const roleDisplay = {
        'technician': 'Technician',
        'service_manager': 'Service Manager',
        'customer': 'Customer',
        'system_admin': 'System Admin'
    };

    document.getElementById('profileModalBody').innerHTML = `
        <div class="profile-avatar-large" style="background: ${avatarColor};">
            ${avatarContent}
        </div>
        <div class="profile-name">${escapeHtml(member.full_name)}</div>
        <div class="profile-role">${escapeHtml(roleDisplay[member.role] || member.role)}</div>
        <span class="profile-status-badge ${member.is_active ? 'active' : 'inactive'}">
            <span style="width: 6px; height: 6px; border-radius: 50%; background: currentColor;"></span>
            ${member.is_active ? 'Active' : 'Inactive'}
        </span>

        <div class="profile-info-list">
            <div class="profile-info-item">
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <rect width="20" height="16" x="2" y="4" rx="2"/>
                    <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>
                </svg>
                <div>
                    <div class="profile-info-label">Email</div>
                    <div class="profile-info-value">${escapeHtml(member.email)}</div>
                </div>
            </div>
            <div class="profile-info-item">
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>
                </svg>
                <div>
                    <div class="profile-info-label">Phone</div>
                    <div class="profile-info-value">${escapeHtml(member.phone || 'Not provided')}</div>
                </div>
            </div>
            <div class="profile-info-item">
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <rect width="18" height="18" x="3" y="4" rx="2" ry="2"/>
                    <line x1="16" x2="16" y1="2" y2="6"/>
                    <line x1="8" x2="8" y1="2" y2="6"/>
                    <line x1="3" x2="21" y1="10" y2="10"/>
                </svg>
                <div>
                    <div class="profile-info-label">Member Since</div>
                    <div class="profile-info-value">${formatDate(member.created_at)}</div>
                </div>
            </div>
        </div>
    `;

    const modal = new bootstrap.Modal(document.getElementById('profileModal'));
    modal.show();
}
```

### 6. Update team data storage

When rendering team members, store the data:
```javascript
function renderTeamMembers(members) {
    teamMembersData = members; // Store for modal lookup
    // ... existing render code
}
```

## Related Code Files
- Modify: `app/templates/manager/dashboard.html`

## Todo List
- [ ] Add profile modal HTML structure
- [ ] Add CSS for profile modal styling
- [ ] Add "View Profile" button to team cards
- [ ] Add showProfileModal() function
- [ ] Store team members data for modal lookup
- [ ] Add formatDate() if not exists

## Success Criteria
- "View Profile" button visible on each team card
- Modal opens with correct member data
- Avatar displays (image or initials)
- All profile info displays correctly
- Modal closes on button click or outside click
