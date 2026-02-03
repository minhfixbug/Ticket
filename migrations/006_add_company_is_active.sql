-- Add is_active column to companies table
ALTER TABLE companies ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE;

-- Update existing records to be active
UPDATE companies SET is_active = TRUE WHERE is_active IS NULL;
