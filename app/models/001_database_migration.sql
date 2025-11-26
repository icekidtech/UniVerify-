-- Add new columns to student table
ALTER TABLE student ADD COLUMN IF NOT EXISTS gender VARCHAR DEFAULT 'Other';
ALTER TABLE student ADD COLUMN IF NOT EXISTS proof_of_admission_path VARCHAR;

-- Create indexes for faster queries
CREATE INDEX IF NOT EXISTS idx_student_gender ON student(gender);
