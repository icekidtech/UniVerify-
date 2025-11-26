-- Add all missing columns to the admin table
ALTER TABLE admin ADD COLUMN IF NOT EXISTS passcode VARCHAR DEFAULT '';
ALTER TABLE admin ADD COLUMN IF NOT EXISTS passcode_hash VARCHAR;
ALTER TABLE admin ADD COLUMN IF NOT EXISTS phone VARCHAR;
ALTER TABLE admin ADD COLUMN IF NOT EXISTS student_id INTEGER;
ALTER TABLE admin ADD COLUMN IF NOT EXISTS created_by INTEGER;

-- Add foreign key constraint if it doesn't exist
ALTER TABLE admin ADD CONSTRAINT fk_admin_student 
  FOREIGN KEY (student_id) REFERENCES student(id) 
  ON DELETE SET NULL;