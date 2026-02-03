import pandas as pd

# Read existing data
bug_df = pd.read_excel('D:/ticket/plans/bug-tracker.xlsx', sheet_name='Bug Tracker')
todo_df = pd.read_excel('D:/ticket/plans/bug-tracker.xlsx', sheet_name='To-Do')

# Get next bug ID
last_bug_id = int(bug_df['ID'].iloc[-1].replace('BUG-', ''))
next_bug_id = last_bug_id + 1

# New bugs to add
new_bugs = [
    {
        'ID': f'BUG-{next_bug_id:03d}',
        'Title': 'No notification when customer sends an attachment',
        'Severity': 'MEDIUM',
        'Status': 'Open',
        'Found Date': '2026-02-03',
        'Module': 'Notifications',
        'Description': 'Customer sends attachment in conversation but technician does not receive notification',
        'Steps to Reproduce': '1. Customer opens ticket conversation\n2. Customer sends attachment\n3. Technician checks notifications',
        'Expected Result': 'Technician should receive notification about new attachment',
        'Actual Result': 'No notification received for attachment',
        'Root Cause': 'Notification trigger missing for attachment events',
        'Solution': 'Add notification trigger when attachment is uploaded in conversation',
        'Priority': 'P2 - Notification gap'
    },
    {
        'ID': f'BUG-{next_bug_id+1:03d}',
        'Title': 'Attachment in conversation chat not appearing after send',
        'Severity': 'HIGH',
        'Status': 'Open',
        'Found Date': '2026-02-03',
        'Module': 'Conversation',
        'Description': 'After clicking send for an attachment in conversation chat, attachment does not appear until page reload',
        'Steps to Reproduce': '1. Open ticket conversation\n2. Click attach and select file\n3. Click send\n4. Observe conversation',
        'Expected Result': 'Attachment should appear immediately in conversation',
        'Actual Result': 'Attachment only appears after page reload',
        'Root Cause': 'UI state not updated after attachment upload',
        'Solution': 'Add immediate state refresh after attachment upload completes',
        'Priority': 'P1 - Core feature broken'
    },
    {
        'ID': f'BUG-{next_bug_id+2:03d}',
        'Title': 'Already assigned ticket can be re-assigned by Service Manager',
        'Severity': 'MEDIUM',
        'Status': 'Open',
        'Found Date': '2026-02-03',
        'Module': 'Service Manager',
        'Description': 'Ticket that is already assigned to a technician can be re-assigned again by Service Manager',
        'Steps to Reproduce': '1. Assign ticket to Technician A\n2. Open ticket in Service Manager dashboard\n3. Try to assign same ticket again',
        'Expected Result': 'Should show already assigned status or confirmation dialog',
        'Actual Result': 'Can re-assign without warning',
        'Root Cause': 'Missing validation for already assigned tickets',
        'Solution': 'Add check for existing assignment and show confirmation dialog if re-assigning',
        'Priority': 'P2 - Business logic issue'
    },
    {
        'ID': f'BUG-{next_bug_id+3:03d}',
        'Title': 'Active technician count shows 0 when 1 technician is active',
        'Severity': 'HIGH',
        'Status': 'Open',
        'Found Date': '2026-02-03',
        'Module': 'Service Manager',
        'Description': 'Status card in Service Manager dashboard displays 0 active technicians when there is 1 technician active',
        'Steps to Reproduce': '1. Ensure 1 technician is online/active\n2. Open Service Manager dashboard\n3. Check Active Technicians stat card',
        'Expected Result': 'Should display 1 active technician',
        'Actual Result': 'Displays 0 active technicians',
        'Root Cause': 'Query or count logic for active technicians incorrect',
        'Solution': 'Fix active technician count query in dashboard API',
        'Priority': 'P1 - Incorrect data display'
    },
    {
        'ID': f'BUG-{next_bug_id+4:03d}',
        'Title': 'Column chart vertical axis not fixed to total tickets',
        'Severity': 'LOW',
        'Status': 'Open',
        'Found Date': '2026-02-03',
        'Module': 'Service Manager',
        'Description': 'The vertical axis of column chart in Service Manager dashboard should be fixed with total tickets in system for consistency',
        'Steps to Reproduce': '1. Open Service Manager dashboard\n2. View column chart\n3. Observe Y-axis scale',
        'Expected Result': 'Y-axis should be fixed based on total tickets in system',
        'Actual Result': 'Y-axis scale changes dynamically',
        'Root Cause': 'Chart config not using fixed max value',
        'Solution': 'Set chart Y-axis max value to total ticket count',
        'Priority': 'P3 - UI improvement'
    },
    {
        'ID': f'BUG-{next_bug_id+5:03d}',
        'Title': 'Audit log in Service Manager dashboard not working',
        'Severity': 'HIGH',
        'Status': 'Open',
        'Found Date': '2026-02-03',
        'Module': 'Service Manager',
        'Description': 'Audit log feature in Service Manager dashboard is not functioning',
        'Steps to Reproduce': '1. Open Service Manager dashboard\n2. Navigate to Audit Log section\n3. Try to view logs',
        'Expected Result': 'Should display audit log entries',
        'Actual Result': 'Audit log not working or empty',
        'Root Cause': 'Audit log API not connected or not implemented for Service Manager',
        'Solution': 'Implement audit log API endpoint and connect to Service Manager dashboard',
        'Priority': 'P1 - Missing functionality'
    }
]

# Get next todo ID
last_todo_id = int(todo_df['ID'].iloc[-1].replace('TODO-', ''))
next_todo_id = last_todo_id + 1

# New to-do items
new_todos = [
    {
        'ID': f'TODO-{next_todo_id:03d}',
        'Title': 'Service Manager can preview ticket before assign',
        'Type': 'Feature',
        'Status': 'Todo',
        'Found Date': '2026-02-03',
        'Module': 'Service Manager Portal',
        'Description': 'Service Manager needs to preview ticket details before assigning to technician',
        'Steps': '1. View unassigned tickets\n2. Click preview button\n3. View ticket details\n4. Decide to assign or not',
        'Expected': 'Service Manager can view full ticket details before assigning',
        'Actual': 'No preview - must assign to see details',
        'Root Cause': '',
        'Solution': 'Add preview modal/page with read-only ticket view',
        'Priority': 'P1 - Improves assignment workflow',
        'Assigned To': 'Frontend Developer'
    },
    {
        'ID': f'TODO-{next_todo_id+1:03d}',
        'Title': 'Companies table (Service Manager Portal)',
        'Type': 'Feature',
        'Status': 'Todo',
        'Found Date': '2026-02-03',
        'Module': 'Service Manager Portal',
        'Description': 'Add Companies management table in Service Manager Portal',
        'Steps': '1. Navigate to Companies section\n2. View list of companies\n3. Filter/search companies',
        'Expected': 'Service Manager can view and manage companies',
        'Actual': 'Companies table not available',
        'Root Cause': '',
        'Solution': 'Implement Companies table with CRUD operations',
        'Priority': 'MEDIUM',
        'Assigned To': 'Frontend Developer'
    },
    {
        'ID': f'TODO-{next_todo_id+2:03d}',
        'Title': 'Users table (Service Manager Portal)',
        'Type': 'Feature',
        'Status': 'Todo',
        'Found Date': '2026-02-03',
        'Module': 'Service Manager Portal',
        'Description': 'Add Users management table in Service Manager Portal',
        'Steps': '1. Navigate to Users section\n2. View list of users\n3. Filter/search users',
        'Expected': 'Service Manager can view and manage users',
        'Actual': 'Users table not available',
        'Root Cause': '',
        'Solution': 'Implement Users table with view and filter capabilities',
        'Priority': 'MEDIUM',
        'Assigned To': 'Frontend Developer'
    },
    {
        'ID': f'TODO-{next_todo_id+3:03d}',
        'Title': 'Categories table (Service Manager Portal)',
        'Type': 'Feature',
        'Status': 'Todo',
        'Found Date': '2026-02-03',
        'Module': 'Service Manager Portal',
        'Description': 'Add Categories management table in Service Manager Portal',
        'Steps': '1. Navigate to Categories section\n2. View list of categories\n3. Filter/search categories',
        'Expected': 'Service Manager can view and manage ticket categories',
        'Actual': 'Categories table not available',
        'Root Cause': '',
        'Solution': 'Implement Categories table with CRUD operations',
        'Priority': 'MEDIUM',
        'Assigned To': 'Frontend Developer'
    }
]

# Append new data
new_bugs_df = pd.DataFrame(new_bugs)
new_todos_df = pd.DataFrame(new_todos)

updated_bug_df = pd.concat([bug_df, new_bugs_df], ignore_index=True)
updated_todo_df = pd.concat([todo_df, new_todos_df], ignore_index=True)

# Write back to Excel
with pd.ExcelWriter('D:/ticket/plans/bug-tracker.xlsx', engine='openpyxl') as writer:
    updated_bug_df.to_excel(writer, sheet_name='Bug Tracker', index=False)
    updated_todo_df.to_excel(writer, sheet_name='To-Do', index=False)

print('Successfully updated bug-tracker.xlsx!')
print(f'Added {len(new_bugs)} new bugs: BUG-{next_bug_id:03d} to BUG-{next_bug_id+5:03d}')
print(f'Added {len(new_todos)} new to-do items: TODO-{next_todo_id:03d} to TODO-{next_todo_id+3:03d}')
