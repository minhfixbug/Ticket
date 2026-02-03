---
phase: 4
title: "Testing & Polish"
status: pending
effort: 30min
---

# Phase 4: Testing & Polish

## Overview
Test both features and ensure they work correctly in light/dark themes.

## Test Cases

### Timeline Feature

| Test | Expected Result |
|------|-----------------|
| Load ticket with history | Timeline shows all events |
| Load new ticket (no events) | "No activity yet" message |
| Ticket created event | Shows "Ticket created" with icon |
| Status change event | Shows status change with note |
| Assignment event | Shows "Ticket assigned" |
| Message sent event | Shows "Message sent" |
| Timeline order | Events in chronological order |
| Dark theme | Colors and styling correct |
| XSS test | Special chars escaped |

### Profile Modal Feature

| Test | Expected Result |
|------|-----------------|
| Click "View Profile" | Modal opens |
| User with avatar | Shows avatar image |
| User without avatar | Shows initials |
| Active user | Shows "Active" badge |
| Inactive user | Shows "Inactive" badge |
| Close modal | Modal closes |
| Click outside | Modal closes |
| Dark theme | Styling correct |
| XSS test | Special chars escaped |

## Manual Testing Steps

### Timeline
1. Login as technician
2. Navigate to assigned ticket
3. Verify timeline section appears
4. Verify events display correctly
5. Toggle dark mode, verify styling

### Profile Modal
1. Login as service manager
2. Navigate to dashboard
3. Scroll to team section
4. Click "View Profile" on team member
5. Verify modal content
6. Close modal
7. Toggle dark mode, verify styling

## Polish Items

- [ ] Ensure loading states show spinner/message
- [ ] Ensure error states show user-friendly message
- [ ] Verify responsive layout on mobile
- [ ] Check accessibility (focus management, aria labels)

## Success Criteria
- All test cases pass
- No console errors
- Dark/light theme both work
- No XSS vulnerabilities
