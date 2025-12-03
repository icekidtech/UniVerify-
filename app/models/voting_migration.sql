-- Create Election table
CREATE TABLE IF NOT EXISTS election (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    type VARCHAR(50) NOT NULL CHECK (type IN ('series', 'departmental')),
    state VARCHAR(50) NOT NULL DEFAULT 'draft' CHECK (state IN ('draft', 'active', 'voting_closed', 'results_published')),
    start_datetime TIMESTAMP NOT NULL,
    end_datetime TIMESTAMP NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER NOT NULL REFERENCES admin(id),
    published_at TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    CONSTRAINT check_datetime CHECK (start_datetime < end_datetime)
);

CREATE INDEX idx_election_state ON election(state);
CREATE INDEX idx_election_created_at ON election(created_at);
CREATE INDEX idx_election_created_by ON election(created_by);

-- Create Position table
CREATE TABLE IF NOT EXISTS position (
    id SERIAL PRIMARY KEY,
    election_id INTEGER NOT NULL REFERENCES election(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    gender_restriction VARCHAR(50) NOT NULL DEFAULT 'All',
    series_id INTEGER REFERENCES series(id),
    department VARCHAR(255),
    is_hardcoded BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE INDEX idx_position_election_id ON position(election_id);
CREATE INDEX idx_position_series_id ON position(series_id);

-- Create CandidateApplication table
CREATE TABLE IF NOT EXISTS candidateapplication (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES student(id),
    position_id INTEGER NOT NULL REFERENCES position(id) ON DELETE CASCADE,
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    bio_text TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    reviewed_at TIMESTAMP,
    reviewed_by INTEGER REFERENCES admin(id),
    is_active BOOLEAN DEFAULT TRUE,
    CONSTRAINT check_bio_length CHECK (LENGTH(COALESCE(bio_text, '')) <= 500)
);

CREATE INDEX idx_candidateapplication_position_id ON candidateapplication(position_id);
CREATE INDEX idx_candidateapplication_student_id ON candidateapplication(student_id);
CREATE INDEX idx_candidateapplication_status ON candidateapplication(status);

-- Create Candidate table (approved applicant)
CREATE TABLE IF NOT EXISTS candidate (
    id SERIAL PRIMARY KEY,
    application_id INTEGER NOT NULL UNIQUE REFERENCES candidateapplication(id),
    position_id INTEGER NOT NULL REFERENCES position(id),
    photo_path VARCHAR(500),
    bio_text TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE INDEX idx_candidate_position_id ON candidate(position_id);
CREATE INDEX idx_candidate_application_id ON candidate(application_id);

-- Create Vote table
CREATE TABLE IF NOT EXISTS vote (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES student(id),
    position_id INTEGER NOT NULL REFERENCES position(id),
    candidate_id INTEGER NOT NULL REFERENCES candidate(id),
    election_id INTEGER NOT NULL REFERENCES election(id),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    UNIQUE (student_id, position_id)
);

CREATE INDEX idx_vote_student_id ON vote(student_id);
CREATE INDEX idx_vote_position_id ON vote(position_id);
CREATE INDEX idx_vote_candidate_id ON vote(candidate_id);
CREATE INDEX idx_vote_election_id ON vote(election_id);
CREATE INDEX idx_vote_created_at ON vote(created_at);

-- Create DeletedVote table (track deleted votes to prevent re-voting)
CREATE TABLE IF NOT EXISTS deleted_vote (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL,
    position_id INTEGER NOT NULL,
    deleted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (student_id, position_id)
);

CREATE INDEX idx_deleted_vote_student_position ON deleted_vote(student_id, position_id);

-- Add voting relationships to existing Student table (if not already exists)
ALTER TABLE student ADD COLUMN IF NOT EXISTS candidate_applications_id INTEGER;
ALTER TABLE student ADD COLUMN IF NOT EXISTS votes_id INTEGER;