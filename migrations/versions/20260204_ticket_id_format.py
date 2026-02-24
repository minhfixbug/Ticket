"""Add ticket_id format TKT-[COMPANY]-[NUM]

Revision ID: ticket_id_format
Revises:
Create Date: 2026-02-04

This migration:
1. Adds 'code' column to companies table
2. Adds 'ticket_id' column to tickets table
3. Generates codes for existing companies
4. Migrates existing tickets to new format
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.orm import Session


def upgrade():
    # Add code column to companies
    op.add_column('companies', sa.Column('code', sa.String(50), nullable=True))
    op.create_index('ix_companies_code', 'companies', ['code'], unique=True)

    # Add ticket_id column to tickets
    op.add_column('tickets', sa.Column('ticket_id', sa.String(50), nullable=True))
    op.create_index('ix_tickets_ticket_id', 'tickets', ['ticket_id'], unique=True)

    # Migrate existing data
    bind = op.get_bind()
    session = Session(bind=bind)

    # Generate codes for existing companies
    companies = session.execute(sa.text("SELECT id, name FROM companies")).fetchall()
    for company_id, name in companies:
        # Get first word, uppercase
        code = name.split()[0].upper() if name else "COMPANY"
        # Remove non-alphanumeric
        code = ''.join(c for c in code if c.isalnum())
        if not code:
            code = f"COMP{company_id}"

        # Handle duplicates by adding number suffix
        base_code = code
        suffix = 1
        while True:
            existing = session.execute(
                sa.text("SELECT id FROM companies WHERE code = :code AND id != :id"),
                {"code": code, "id": company_id}
            ).fetchone()
            if not existing:
                break
            code = f"{base_code}{suffix}"
            suffix += 1

        session.execute(
            sa.text("UPDATE companies SET code = :code WHERE id = :id"),
            {"code": code, "id": company_id}
        )

    # Generate ticket_ids for existing tickets
    # Group by company and assign sequence numbers
    for company_id, code in session.execute(sa.text("SELECT id, code FROM companies")).fetchall():
        tickets = session.execute(
            sa.text("SELECT id FROM tickets WHERE company_id = :company_id ORDER BY created_at, id"),
            {"company_id": company_id}
        ).fetchall()

        for seq, (ticket_id,) in enumerate(tickets, start=1):
            formatted_id = f"TKT-{code}-{seq:03d}"
            session.execute(
                sa.text("UPDATE tickets SET ticket_id = :ticket_id WHERE id = :id"),
                {"ticket_id": formatted_id, "id": ticket_id}
            )

    session.commit()


def downgrade():
    op.drop_index('ix_tickets_ticket_id', table_name='tickets')
    op.drop_column('tickets', 'ticket_id')
    op.drop_index('ix_companies_code', table_name='companies')
    op.drop_column('companies', 'code')
