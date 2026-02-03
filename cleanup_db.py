"""
Clean up test data from the database.

Keeps:
- technician@test.com
- admin@test.com  
- manager@test.com

Deletes:
- All tickets and related data (messages, attachments, logs)
- All other users
- All companies except "Test Company"
- All notifications
"""

from app import create_app, db
from app.models.user import User
from app.models.company import Company
from app.models.ticket import Ticket
from app.models.message import Message
from app.models.attachment import Attachment
from app.models.audit_log import AuditLog
from app.models.notification import Notification
from sqlalchemy import text

# Accounts to keep
KEEP_EMAILS = [
    'technician@test.com',
    'admin@test.com',
    'manager@test.com'
]

def cleanup_database():
    app = create_app()
    
    with app.app_context():
        print("=" * 50)
        print("DATABASE CLEANUP SCRIPT")
        print("=" * 50)
        
        # Get users to keep
        users_to_keep = User.query.filter(User.email.in_(KEEP_EMAILS)).all()
        keep_user_ids = [u.id for u in users_to_keep]
        
        print(f"\nUsers to KEEP: {[u.email for u in users_to_keep]}")
        print(f"User IDs to keep: {keep_user_ids}")
        
        # Get company ID for Test Company
        test_company = Company.query.filter_by(name="Test Company").first()
        keep_company_id = test_company.id if test_company else None
        print(f"Test Company ID to keep: {keep_company_id}")
        
        # Count what will be deleted
        tickets_count = Ticket.query.count()
        messages_count = Message.query.count()
        attachments_count = Attachment.query.count()
        notifications_count = Notification.query.count()
        users_to_delete = User.query.filter(~User.email.in_(KEEP_EMAILS)).count()
        companies_to_delete = Company.query.filter(Company.name != "Test Company").count()
        audit_logs_count = AuditLog.query.count()
        
        print(f"\n--- Will DELETE ---")
        print(f"Tickets: {tickets_count}")
        print(f"Messages: {messages_count}")
        print(f"Attachments: {attachments_count}")
        print(f"Notifications: {notifications_count}")
        print(f"Audit Logs: {audit_logs_count}")
        print(f"Users (except 3 keepers): {users_to_delete}")
        print(f"Companies (except Test Company): {companies_to_delete}")
        
        confirm = input("\nType 'YES' to confirm deletion: ")
        if confirm != 'YES':
            print("Aborted.")
            return
        
        print("\nDeleting data...")
        
        # 1. Delete attachments (no FK dependencies)
        deleted = Attachment.query.delete()
        print(f"  Deleted {deleted} attachments")
        
        # 2. Delete messages (depends on tickets, users)
        deleted = Message.query.delete()
        print(f"  Deleted {deleted} messages")
        
        # 3. Delete notifications
        deleted = Notification.query.delete()
        print(f"  Deleted {deleted} notifications")
        
        # 4. Delete audit logs
        deleted = AuditLog.query.delete()
        print(f"  Deleted {deleted} audit logs")
        
        # 5. Delete tickets
        deleted = Ticket.query.delete()
        print(f"  Deleted {deleted} tickets")
        
        # 6. Delete users (except keepers)
        deleted = User.query.filter(~User.email.in_(KEEP_EMAILS)).delete()
        print(f"  Deleted {deleted} users")
        
        # 7. Delete companies (except Test Company)
        deleted = Company.query.filter(Company.name != "Test Company").delete()
        print(f"  Deleted {deleted} companies")
        
        db.session.commit()
        
        print("\n--- Remaining Data ---")
        print(f"Users: {User.query.count()}")
        print(f"Companies: {Company.query.count()}")
        print(f"Tickets: {Ticket.query.count()}")
        print(f"Categories: {db.session.execute(text('SELECT COUNT(*) FROM categories')).scalar()}")
        
        # Show remaining users
        print("\nRemaining users:")
        for u in User.query.all():
            print(f"  - {u.email} ({u.role.value})")
        
        print("\n✅ Cleanup complete!")


if __name__ == "__main__":
    cleanup_database()
