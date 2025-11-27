-- Add gender_restriction column to whatsappgroup table in Supabase
ALTER TABLE whatsappgroup 
ADD COLUMN IF NOT EXISTS gender_restriction VARCHAR DEFAULT 'All';

-- Create index for faster queries
CREATE INDEX IF NOT EXISTS idx_whatsappgroup_gender_restriction 
ON whatsappgroup(gender_restriction);