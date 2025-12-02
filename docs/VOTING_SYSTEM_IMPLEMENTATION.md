# UniVerify Voting System Implementation Guide

**Document Version**: 1.0  
**Date Created**: December 2, 2025  
**Status**: Planning & Documentation Phase  
**Target Completion**: TBD

---

## Table of Contents

1. [Overview](#overview)
2. [System Requirements & Specifications](#system-requirements--specifications)
3. [Architecture & Design](#architecture--design)
4. [Database Models](#database-models)
5. [Implementation Milestones](#implementation-milestones)
6. [Detailed Components](#detailed-components)
7. [User Flows](#user-flows)
8. [Security & Validation](#security--validation)
9. [Testing Strategy](#testing-strategy)
10. [Deployment Checklist](#deployment-checklist)

---

## Overview

### Purpose

UniVerify Voting System enables democratic elections within the Faculty of Computing by allowing students to vote for leadership positions. The system provides a complete workflow from election setup through results publishing, with comprehensive audit trails and role-based access control.

### Key Features

- **Super Admin Election Management**: Create, configure, and manage elections with state transitions
- **Candidate Application & Screening**: Students apply for positions; super admin reviews and approves
- **Secure Voting**: One vote per position per student with automatic eligibility validation
- **Results Management**: Detailed results for admins (with voter data) and anonymized results for students
- **Vote Integrity**: Deleted votes prevent re-voting; immutable results after publishing
- **Multiple Concurrent Elections**: Support multiple active elections simultaneously
- **Scheduled Voting Windows**: Elections have defined start/end times with manual closure option

### System Constraints

- **Vote Deletion**: Once deleted, user cannot vote again for that position (no audit trail)
- **One Vote Per Position**: Database unique constraint enforces one vote per student per position
- **Results Publishing**: After publishing, all data becomes immutable
- **Eligibility**: Students can only vote/apply if they meet position criteria (series, department, gender)
- **Candidate Approval**: Only approved candidates appear on ballot

---

## System Requirements & Specifications

### Functional Requirements

#### FR1: Election Management (Super Admin Only)
- Create elections with name, type (series/departmental), start datetime, end datetime
- Select positions (hardcoded defaults + custom options)
- Define position eligibility (gender restriction, applicable series/department)
- Transition elections through states: draft → active → voting_closed → results_published
- View all elections with state indicators
- **State Transitions**:
  - `draft → active`: Publishing election for applications to begin
  - `active → voting_closed`: Manual button to close voting window (with warning if past end_time)
  - `voting_closed → results_published`: Publishing results to make them visible to students

#### FR2: Candidate Management
- Students apply for positions they're eligible for
- Application includes: optional profile photo (existing or new upload), optional bio
- Super admin reviews and approves/rejects applications
- Approved applications become candidates visible to voters
- Applications stored separately from voting records

#### FR3: Voting System
- Students view eligible elections (filtered by series/department/gender)
- For each eligible position, see all approved candidates with photos and bios
- Cast one vote per position (can vote across multiple positions in same election)
- Display "You are eligible to vote" during voting
- Prevent duplicate votes via database unique constraint
- Votes recorded with voter ID (for admin audit) and timestamp

#### FR4: Vote Management (Pre-Publishing)
- Super admin views all votes with voter details (ID, name)
- Super admin can delete suspicious votes before publishing
- Deleted votes prevent student re-voting (no audit trail of deletion)
- Vote management only available before results published

#### FR5: Results Display
- **For Super Admin (Pre-Publishing)**: 
  - Voter names/IDs with vote choices
  - Vote count breakdown by candidate
  - Vote timestamp details
- **For Students (Post-Publishing)**:
  - Anonymized vote counts per candidate
  - Total votes cast
  - No voter identification
- **Publishing**: Lock all modifications once published; set `published_at` timestamp

#### FR6: Election Dashboard
- Students see active + upcoming elections
- Filter by eligibility (series/department/gender)
- Status badges: draft/active/voting_closed/results_published
- "Vote Now" button for active elections
- "Already Voted" badge if student voted for position
- "View Results" link if results published
- Message: "Results will be released after voting closes" if not published

### Non-Functional Requirements

#### NFR1: Performance
- Election list loads in < 1s for 1000+ elections
- Vote casting completes in < 500ms
- Results view displays voter data in < 2s for 10k+ votes
- Database indexes optimize election/position/vote queries

#### NFR2: Security
- Super admin-only routes validated on every request
- Eligibility checks prevent unauthorized voting
- Deleted votes immutable (no audit trail prevents tampering evidence)
- Published results immutable (no modifications allowed)
- JWT token validation on all endpoints

#### NFR3: Data Integrity
- Unique constraint on (student_id, position_id) prevents duplicate votes at DB level
- Foreign key constraints maintain referential integrity
- Cascade deletes clean up related data (e.g., delete election → delete positions/votes)
- Timestamps record all state transitions

#### NFR4: Auditability
- All state transitions logged to AuditLog table
- Vote creation logged
- Vote deletion logged (if not deleting audit trail as per requirement)
- Admin actions on applications logged

#### NFR5: Usability
- Responsive card-based UI for election listings
- Clear eligibility display (who can vote/apply)
- Inline status indicators (voted/not voted/results available)
- Modal forms for applications and position creation

---

## Architecture & Design

### System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     FastAPI Backend                     │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │         Election Management Routes               │  │
│  │  (Create, Edit, State Transitions)              │  │
│  └──────────────────────────────────────────────────┘  │
│                           ▲                             │
│                           │                             │
│  ┌──────────────────────────────────────────────────┐  │
│  │    Candidate Application & Screening Routes      │  │
│  │  (Apply, Review, Approve/Reject)                │  │
│  └──────────────────────────────────────────────────┘  │
│                           ▲                             │
│                           │                             │
│  ┌──────────────────────────────────────────────────┐  │
│  │         Voting & Results Routes                  │  │
│  │  (Vote, View Results, Publish Results)          │  │
│  └──────────────────────────────────────────────────┘  │
│                           ▲                             │
│                           │                             │
│  ┌──────────────────────────────────────────────────┐  │
│  │      Permission & Validation Helpers            │  │
│  │  (Eligibility Checks, State Validation)         │  │
│  └──────────────────────────────────────────────────┘  │
│                           ▲                             │
│                           │                             │
└────────────────────────────┼──────────────────────────┘
                             │
                    ┌────────▼────────┐
                    │   PostgreSQL    │
                    │   / SQLite      │
                    │   (Local Dev)   │
                    └─────────────────┘
```

### Data Flow

#### Election Creation Flow
```
Super Admin → Create Election (Draft) → Add Positions → Activate → 
Active Election → Students Apply/Vote → Vote Closes → 
View Results → Publish Results → Students See Anonymized Results
```

#### Voting Flow
```
Student Views Elections → Filter by Eligibility → 
Select Active Election → View Candidates → Cast Vote → 
Vote Recorded (with voter ID) → Vote Counted → 
Results Available (after publishing)
```

#### Vote Deletion Flow
```
Super Admin Views Votes (Pre-Publishing) → Delete Suspicious Vote → 
Vote Removed (No Audit) → Student Marked as Cannot Re-vote → 
Cannot Vote Again for Position
```

---

## Database Models

### Model: Election

```python
class Election(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str  # e.g., "2024/2025 Leadership Elections"
    type: str  # "series" or "departmental"
    state: str  # "draft", "active", "voting_closed", "results_published"
    start_datetime: datetime  # When voting begins
    end_datetime: datetime  # When voting ends (manual or auto-close)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: int  # Super admin ID (FK -> Admin.id)
    published_at: Optional[datetime] = None  # When results were published
    is_active: bool = True
```

**Relationships**:
- `positions`: One-to-Many with Position (cascade delete)
- `applications`: One-to-Many with CandidateApplication (cascade delete)
- `votes`: One-to-Many with Vote (cascade delete)

---

### Model: Position

```python
class Position(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    election_id: int = Field(foreign_key="election.id")
    name: str  # e.g., "President", "Secretary", or custom name
    gender_restriction: str  # "All", "Male", "Female", "Other", "Male-Female"
    series_id: Optional[int] = Field(default=None, foreign_key="series.id")
    department: Optional[str] = None  # For departmental restrictions
    is_hardcoded: bool = False  # True if President/VP/Secretary/Treasurer/Welfare Officer
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True
```

**Hardcoded Defaults**:
- President
- Vice President
- Secretary
- Treasurer
- Welfare Officer

**Relationships**:
- `election`: Many-to-One with Election
- `applications`: One-to-Many with CandidateApplication (cascade delete)
- `votes`: One-to-Many with Vote (cascade delete)
- `candidates`: One-to-Many with Candidate

---

### Model: CandidateApplication

```python
class CandidateApplication(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="student.id")
    position_id: int = Field(foreign_key="position.id")
    status: str  # "pending", "approved", "rejected"
    bio_text: Optional[str] = None  # Optional bio (max 500 chars)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reviewed_at: Optional[datetime] = None
    reviewed_by: Optional[int] = None  # Super admin ID
    is_active: bool = True
```

**Relationships**:
- `student`: Many-to-One with Student
- `position`: Many-to-One with Position
- `candidate`: One-to-One with Candidate (if approved)

---

### Model: Candidate

```python
class Candidate(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    application_id: int = Field(foreign_key="candidateapplication.id")
    photo_path: Optional[str] = None  # Cloudinary URL (separate from Student.photo_path)
    bio_text: Optional[str] = None  # Copied from application
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
```

**Relationships**:
- `application`: One-to-One with CandidateApplication
- `votes`: One-to-Many with Vote (cascade delete)

---

### Model: Vote

```python
class Vote(SQLModel, table=True):
    __table_args__ = (UniqueConstraint('student_id', 'position_id', name='uq_student_position'),)
    
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="student.id")
    position_id: int = Field(foreign_key="position.id")
    candidate_id: int = Field(foreign_key="candidate.id")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
```

**Constraints**:
- Unique constraint on (student_id, position_id) prevents duplicate votes
- Foreign keys ensure referential integrity

**Relationships**:
- `student`: Many-to-One with Student
- `position`: Many-to-One with Position
- `candidate`: Many-to-One with Candidate

---

### Model: DeletedVote (Optional, for preventing re-voting)

```python
class DeletedVote(SQLModel, table=True):
    """Track deleted votes to prevent re-voting (no audit trail of deletion itself)"""
    id: Optional[int] = Field(default=None, primary_key=True)
    student_id: int
    position_id: int
    deleted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    __table_args__ = (UniqueConstraint('student_id', 'position_id'),)
```

**Purpose**: Stores (student_id, position_id) pairs for deleted votes. When super admin deletes a vote, entry added here. When student tries to vote, check both Vote and DeletedVote tables to prevent re-voting.

---

## Implementation Milestones

### Phase 1: Foundation & Database (Week 1)

#### Milestone 1.1: Database Schema Design
- [ ] Define all 5 database models in `models/models.py`
- [ ] Document model relationships and constraints
- [ ] Add unique constraint on Vote(student_id, position_id)
- [ ] Add cascade delete rules for Election → Positions/Votes
- **Status**: Not Started
- **Effort**: 2-3 hours
- **Acceptance Criteria**:
  - All 5 models defined with correct fields
  - Foreign key relationships established
  - Unique constraints validated in SQLModel
  - Documentation updated with ER diagram

#### Milestone 1.2: Database Migration
- [ ] Create `/app/models/voting_migration.sql` with CREATE TABLE statements
- [ ] Add indexes: `(student_id, position_id)`, `(election_id)`, `(position_id)`
- [ ] Document migration steps (manual SQL or Alembic)
- [ ] Test migration on both PostgreSQL (production) and SQLite (local dev)
- **Status**: Not Started
- **Effort**: 1-2 hours
- **Acceptance Criteria**:
  - Migration file created and validated
  - All indexes present and performing
  - Tested on both DB engines
  - Rollback procedure documented

#### Milestone 1.3: Utility Functions & Helpers
- [ ] Create `app/utils/voting_utils.py` with permission/validation helpers:
  - `is_super_admin(admin: Admin) -> bool`
  - `can_apply_for_position(student: Student, position: Position) -> bool`
  - `can_vote_for_position(student: Student, position: Position) -> bool`
  - `is_election_active(election: Election) -> bool`
  - `has_already_voted_for_position(student: Student, position: Position) -> bool`
  - `has_already_applied_for_position(student: Student, position: Position) -> bool`
- [ ] Add docstrings and test cases
- **Status**: Not Started
- **Effort**: 2 hours
- **Acceptance Criteria**:
  - All helpers implemented and tested
  - Clear docstrings with examples
  - Consistent error handling

---

### Phase 2: Super Admin Election Management (Week 2)

#### Milestone 2.1: Election CRUD Routes
- [ ] `@app.get("/admin/elections")` — List all elections with pagination
- [ ] `@app.get("/admin/elections/{id}")` — View election details
- [ ] `@app.post("/admin/elections")` — Create new election (draft state)
- [ ] `@app.post("/admin/elections/{id}")` — Update election details (draft only)
- [ ] `@app.post("/admin/elections/{id}/delete")` — Delete election (draft only)
- [ ] Validate `is_super_admin()` on all routes
- **Status**: Not Started
- **Effort**: 3-4 hours
- **Acceptance Criteria**:
  - All CRUD operations work
  - Only super admin can access
  - Validation prevents editing non-draft elections
  - Error messages clear and helpful

#### Milestone 2.2: Position Management Routes
- [ ] `@app.post("/admin/elections/{id}/positions")` — Add position to election
- [ ] `@app.get("/admin/elections/{id}/positions")` — List positions for election
- [ ] `@app.post("/admin/elections/{id}/positions/{pos_id}/update")` — Update position (draft election only)
- [ ] `@app.post("/admin/elections/{id}/positions/{pos_id}/delete")` — Delete position (draft only)
- [ ] Pre-populate form with 5 hardcoded defaults (President, VP, Secretary, Treasurer, Welfare Officer)
- [ ] Allow custom position names
- [ ] Validate gender_restriction and series/department
- **Status**: Not Started
- **Effort**: 3-4 hours
- **Acceptance Criteria**:
  - CRUD operations for positions work
  - Hardcoded defaults available in form
  - Custom positions allowed
  - Validation prevents position edits in active elections

#### Milestone 2.3: Election State Transitions
- [ ] `@app.post("/admin/elections/{id}/state")` — Transition election state
- [ ] Implement state machine: draft → active → voting_closed → results_published
- [ ] Validate state transitions (prevent invalid transitions)
- [ ] Log state changes to AuditLog
- [ ] Add warning if transitioning to voting_closed past end_datetime
- [ ] Validate all positions have candidates before activating
- **Status**: Not Started
- **Effort**: 2-3 hours
- **Acceptance Criteria**:
  - State transitions enforce valid flow
  - Audit log records all transitions
  - Validation prevents invalid state changes
  - Warning shown for late closures

#### Milestone 2.4: Admin Election UI Templates
- [ ] Create `/templates/admin/manage_elections.html` — Election list with cards/table
- [ ] Create `/templates/admin/election_detail.html` — Election edit form
- [ ] Create `/templates/admin/manage_positions.html` — Position CRUD modal form
- [ ] Add status badges (draft/active/voting_closed/results_published)
- [ ] Add action buttons (edit, delete, activate, close voting, publish results)
- [ ] Use Bootstrap cards for responsive layout
- [ ] Follow existing patterns from `manage_groups.html`
- **Status**: Not Started
- **Effort**: 4-5 hours
- **Acceptance Criteria**:
  - All templates render correctly
  - CRUD operations work via forms
  - Responsive design on mobile/desktop
  - Consistent styling with existing UI

---

### Phase 3: Candidate Application & Screening (Week 3)

#### Milestone 3.1: Candidate Application Routes
- [ ] `@app.get("/elections/{id}/positions/{pos_id}/apply")` — Application form page
- [ ] `@app.post("/elections/{id}/positions/{pos_id}/apply")` — Submit application
- [ ] Allow student to use existing photo or upload new to Cloudinary
- [ ] Optional bio field (max 500 chars)
- [ ] Validate student eligibility (gender, series/department)
- [ ] Prevent duplicate applications for same position
- [ ] Validate election is in `active` state
- **Status**: Not Started
- **Effort**: 3-4 hours
- **Acceptance Criteria**:
  - Application form renders correctly
  - Photo upload works (Cloudinary integration)
  - Eligibility validation works
  - Duplicate application prevention works
  - Existing photo option works

#### Milestone 3.2: Candidate Screening Routes (Super Admin)
- [ ] `@app.get("/admin/elections/{id}/applications")` — List pending applications
- [ ] `@app.post("/admin/elections/{id}/applications/{app_id}/approve")` — Approve application (create Candidate)
- [ ] `@app.post("/admin/elections/{id}/applications/{app_id}/reject")` — Reject application (delete application)
- [ ] View applicant details (name, photo, bio, series, department)
- [ ] Validate super admin only
- [ ] Log approval/rejection to AuditLog
- **Status**: Not Started
- **Effort**: 2-3 hours
- **Acceptance Criteria**:
  - Application review interface works
  - Approval creates Candidate record correctly
  - Rejection deletes application
  - Audit logging works
  - Only super admin can access

#### Milestone 3.3: Candidate Application UI
- [ ] Create `/templates/elections/apply.html` — Application form (photo choice, bio)
- [ ] Create `/templates/admin/manage_applications.html` — Application review interface
- [ ] Add applicant details card (photo, bio, eligibility info)
- [ ] Add approve/reject buttons
- [ ] Show application status after submit (pending/approved/rejected)
- **Status**: Not Started
- **Effort**: 3-4 hours
- **Acceptance Criteria**:
  - All templates render correctly
  - Forms submit successfully
  - Status feedback provided to users
  - Responsive design

---

### Phase 4: Voting System (Week 4)

#### Milestone 4.1: Voting Routes
- [ ] `@app.get("/elections/{id}/vote")` — Display voting interface
- [ ] `@app.post("/elections/{id}/vote")` — Cast vote
- [ ] Show all eligible positions and candidates
- [ ] Display candidate info (name, photo, bio)
- [ ] Validate student eligibility (election state, position eligibility, time window)
- [ ] Check for existing vote (prevent duplicate via DB unique constraint)
- [ ] Record vote with student_id, position_id, candidate_id, timestamp
- [ ] Show "You are eligible to vote" message
- **Status**: Not Started
- **Effort**: 3-4 hours
- **Acceptance Criteria**:
  - Voting form displays correctly
  - Vote recording works
  - Duplicate votes prevented at DB level
  - Eligibility validation works
  - Vote timestamp recorded

#### Milestone 4.2: Vote Management Routes (Pre-Publishing)
- [ ] `@app.get("/admin/elections/{id}/votes")` — List all votes with voter details
- [ ] `@app.post("/admin/elections/{id}/votes/{vote_id}/delete")` — Delete suspicious vote
- [ ] Show voter ID, name, candidate choice, timestamp
- [ ] Add deleted vote to DeletedVote table (prevent re-voting)
- [ ] Only allow deletion before results_published state
- [ ] No audit trail of deletion (as per requirement)
- [ ] Validate super admin only
- **Status**: Not Started
- **Effort**: 2-3 hours
- **Acceptance Criteria**:
  - Vote list displays with voter details
  - Vote deletion works
  - Re-voting prevention works
  - Only pre-publishing deletions allowed
  - Super admin validation works

#### Milestone 4.3: Voting UI Templates
- [ ] Create `/templates/elections/vote.html` — Voting interface
- [ ] Display all eligible positions
- [ ] Show candidate cards (photo, name, bio)
- [ ] Vote form with confirmation
- [ ] Show "You are eligible to vote" message
- [ ] Show eligibility criteria (gender/series/department)
- [ ] Display "Already voted" status if applicable
- **Status**: Not Started
- **Effort**: 4-5 hours
- **Acceptance Criteria**:
  - Voting interface renders correctly
  - Candidate info displays with photos
  - Vote submission works
  - Status messages display correctly
  - Responsive design

---

### Phase 5: Results & Publishing (Week 5)

#### Milestone 5.1: Results Routes
- [ ] `@app.get("/admin/elections/{id}/results")` — Super admin detailed results
- [ ] `@app.get("/elections/{id}/results")` — Student anonymized results
- [ ] `@app.post("/admin/elections/{id}/publish")` — Publish results
- [ ] Show vote breakdown by candidate (admin: with voter names; students: anonymized)
- [ ] Show total votes cast per position
- [ ] Show eligibility criteria
- [ ] Lock all modifications after publishing (set published_at timestamp)
- [ ] Add "Close Voting Now" button (transition active → voting_closed with warning)
- **Status**: Not Started
- **Effort**: 3-4 hours
- **Acceptance Criteria**:
  - Admin results show voter details
  - Student results show anonymized counts
  - Publishing locks all modifications
  - Close voting button works with warning
  - Results immutable after publishing

#### Milestone 5.2: Results UI Templates
- [ ] Create `/templates/admin/election_results.html` — Admin results view
- [ ] Create `/templates/elections/vote_results.html` — Student results view
- [ ] Show vote breakdown tables/charts
- [ ] Admin: voter names with vote choices
- [ ] Students: anonymized vote counts
- [ ] Add "Close Voting Now" button (admin)
- [ ] Add "Publish Results" button (admin)
- [ ] Add "Results will be released after voting closes" message (students, pre-publishing)
- [ ] Show publication date/time (results_published)
- **Status**: Not Started
- **Effort**: 4-5 hours
- **Acceptance Criteria**:
  - All templates render correctly
  - Results display correctly (with/without voter data)
  - Action buttons work
  - Messages display appropriately
  - Responsive design

---

### Phase 6: Election Dashboard & Filtering (Week 6)

#### Milestone 6.1: Election Dashboard Routes
- [ ] `@app.get("/elections")` — Student election dashboard
- [ ] `@app.get("/admin/elections")` — Super admin election dashboard (already exists)
- [ ] Filter elections by eligibility (series, department, gender)
- [ ] Show only active + upcoming elections (students)
- [ ] Show status badges and voting window info
- [ ] Show "Vote Now", "Already Voted", "View Results" buttons contextually
- [ ] Show "Results will be released after voting closes" message appropriately
- **Status**: Not Started
- **Effort**: 2-3 hours
- **Acceptance Criteria**:
  - Dashboard loads with correct elections
  - Eligibility filtering works
  - Status badges display correctly
  - Action buttons contextually appropriate

#### Milestone 6.2: Election Dashboard UI
- [ ] Create `/templates/elections/elections_list.html` — Student dashboard
- [ ] Display elections as cards (Bootstrap grid)
- [ ] Show: title, type, status badge, voting window, eligibility, action button
- [ ] Status badges color-coded (blue=draft, green=active, yellow=voting_closed, gray=results_published)
- [ ] Action buttons: "Vote Now" (active), "Already Voted" (voted), "View Results" (published)
- [ ] Responsive grid (auto-layout on mobile/tablet/desktop)
- [ ] Empty state message if no elections
- **Status**: Not Started
- **Effort**: 3-4 hours
- **Acceptance Criteria**:
  - Dashboard renders correctly
  - Cards display all info clearly
  - Buttons work correctly
  - Responsive on all device sizes

---

### Phase 7: Testing & Validation (Week 7)

#### Milestone 7.1: Unit Tests
- [ ] Test all voting_utils.py functions
- [ ] Test eligibility validation
- [ ] Test state transitions
- [ ] Test vote uniqueness constraint
- [ ] Test vote deletion and re-voting prevention
- [ ] Target: 80%+ code coverage
- **Status**: Not Started
- **Effort**: 4-5 hours
- **Acceptance Criteria**:
  - All core functions tested
  - Edge cases covered
  - Tests pass consistently
  - Coverage report generated

#### Milestone 7.2: Integration Tests
- [ ] Test election CRUD workflow
- [ ] Test candidate application workflow
- [ ] Test voting workflow
- [ ] Test results publishing workflow
- [ ] Test vote deletion workflow
- [ ] Test eligibility filtering
- **Status**: Not Started
- **Effort**: 5-6 hours
- **Acceptance Criteria**:
  - All workflows tested end-to-end
  - Data persistence verified
  - Error handling tested
  - Tests pass consistently

#### Milestone 7.3: Manual Testing & QA
- [ ] Test all routes manually (GET/POST)
- [ ] Test UI on mobile/tablet/desktop
- [ ] Test error scenarios (invalid input, unauthorized access, etc.)
- [ ] Test concurrent voting (multiple students voting simultaneously)
- [ ] Test vote deletion + re-voting prevention
- [ ] Test results publishing immutability
- [ ] Performance testing (load test with 1000+ elections)
- **Status**: Not Started
- **Effort**: 8-10 hours
- **Acceptance Criteria**:
  - All features work as expected
  - UI responsive and user-friendly
  - No security vulnerabilities
  - Performance meets NFR targets
  - Error handling graceful

---

### Phase 8: Documentation & Deployment (Week 8)

#### Milestone 8.1: API Documentation
- [ ] Document all voting endpoints (OpenAPI/Swagger)
- [ ] Include request/response examples
- [ ] Document error codes and messages
- [ ] Document authentication requirements
- [ ] Update Postman collection (if applicable)
- **Status**: Not Started
- **Effort**: 2-3 hours
- **Acceptance Criteria**:
  - All endpoints documented
  - Examples provided
  - Clear descriptions

#### Milestone 8.2: User Documentation
- [ ] Create student guide (how to vote, view results)
- [ ] Create admin guide (create elections, manage candidates, review results)
- [ ] Add screenshots and step-by-step instructions
- [ ] Create FAQ section
- **Status**: Not Started
- **Effort**: 2-3 hours
- **Acceptance Criteria**:
  - Comprehensive guides created
  - Screenshots included
  - Step-by-step instructions clear

#### Milestone 8.3: Deployment & Go-Live
- [ ] Run all tests on staging environment
- [ ] Execute database migration on production
- [ ] Deploy updated code to production
- [ ] Monitor for errors/issues
- [ ] Announce feature to users
- [ ] Gather feedback and iterate
- **Status**: Not Started
- **Effort**: 3-4 hours
- **Acceptance Criteria**:
  - Deployment successful
  - All features working in production
  - No critical issues
  - Monitoring in place

---

## Detailed Components

### Component 1: Election Management API

**Routes**:
```
GET    /admin/elections              List all elections
POST   /admin/elections              Create new election
GET    /admin/elections/{id}         Get election details
POST   /admin/elections/{id}         Update election (draft only)
POST   /admin/elections/{id}/delete  Delete election (draft only)
```

**Database Operations**:
- Select elections by state, type, created_by
- Create election with initial state=draft
- Update election (name, type, start/end datetime)
- Delete election cascade (positions, applications, votes)

**Validations**:
- Only super admin can access
- Can only edit elections in draft state
- start_datetime must be before end_datetime
- Election name must be unique (optional, depends on requirement)

---

### Component 2: Position Management API

**Routes**:
```
POST   /admin/elections/{id}/positions              Add position
GET    /admin/elections/{id}/positions              List positions
POST   /admin/elections/{id}/positions/{pos_id}    Update position (draft election only)
POST   /admin/elections/{id}/positions/{pos_id}/delete Delete position (draft only)
```

**Database Operations**:
- Insert position with election_id
- Select positions by election_id
- Update position details
- Delete position cascade (applications, votes, candidates)

**Validations**:
- Only super admin can access
- Can only edit positions in draft elections
- gender_restriction must be valid value
- series_id must exist (if provided)
- department must be valid (if provided)
- Hardcoded positions pre-populated in form

---

### Component 3: Candidate Application API

**Routes**:
```
GET    /elections/{id}/positions/{pos_id}/apply   Application form
POST   /elections/{id}/positions/{pos_id}/apply   Submit application
GET    /admin/elections/{id}/applications          Review applications
POST   /admin/elections/{id}/applications/{app_id}/approve  Approve
POST   /admin/elections/{id}/applications/{app_id}/reject   Reject
```

**Database Operations**:
- Insert CandidateApplication (student_id, position_id, status=pending, bio)
- Insert to Cloudinary (if new photo selected)
- Select applications by election_id, status
- Update application status
- Delete application (on rejection)
- Insert Candidate record (on approval)

**Validations**:
- Student is authenticated
- Student eligible for position (gender, series, department)
- Election in active state
- Student hasn't already applied for position
- Bio <= 500 characters
- Photo upload < 5MB

---

### Component 4: Voting API

**Routes**:
```
GET    /elections/{id}/vote         Voting form
POST   /elections/{id}/vote         Cast vote
```

**Database Operations**:
- Select election, positions, candidates by election_id
- Check existing vote for (student_id, position_id)
- Check deleted vote in DeletedVote table
- Insert vote record
- Select votes for eligibility check

**Validations**:
- Student is authenticated and approved
- Election in active state
- Current time within voting window
- Student eligible for position (gender, series, department)
- Student hasn't already voted for position
- Candidate exists and approved
- Unique constraint on (student_id, position_id)

---

### Component 5: Vote Management API

**Routes**:
```
GET    /admin/elections/{id}/votes           List votes
POST   /admin/elections/{id}/votes/{id}/delete Delete vote
```

**Database Operations**:
- Select votes with student, candidate, position details
- Delete vote record
- Insert into DeletedVote table (prevent re-voting)

**Validations**:
- Only super admin can access
- Only before results published
- Vote must exist
- Election must not be in results_published state

---

### Component 6: Results API

**Routes**:
```
GET    /admin/elections/{id}/results        Admin results (detailed)
POST   /admin/elections/{id}/state (voting_closed)  Close voting manually
POST   /admin/elections/{id}/publish        Publish results
GET    /elections/{id}/results              Student results (anonymized)
```

**Database Operations**:
- Select votes with student details (admin)
- Select vote counts by candidate (students)
- Select election by id
- Update election state
- Update election published_at timestamp

**Validations**:
- Admin: only super admin can access detailed results
- Admin: can close voting only if election active
- Admin: can publish only if voting_closed
- Students: can view only if results published
- All modifications locked after publishing

---

## User Flows

### Flow 1: Create and Activate an Election

```
Super Admin:
1. Navigate to /admin/elections
2. Click "Create New Election"
3. Enter election details (name, type, start/end datetime)
4. Click "Create" → Election created in draft state
5. Click "Manage Positions"
6. Add positions (select from defaults or add custom)
7. Set gender/series restrictions for each position
8. Click "Activate Election" → State: draft → active
   - Warning shown if no candidates yet
9. Students can now view election and apply for positions
```

### Flow 2: Student Applies as Candidate

```
Student:
1. Navigate to /elections
2. See active elections filtered by eligibility
3. Click on election → see positions available to apply for
4. Click "Apply for [Position]"
5. Choose profile photo (existing or new upload)
6. Enter optional bio (max 500 chars)
7. Click "Submit Application"
8. Application created in pending status
9. Super admin reviews and approves/rejects

Super Admin:
1. Navigate to /admin/elections/{id}/applications
2. See all pending applications
3. Review applicant (name, photo, bio, eligibility)
4. Click "Approve" → Creates Candidate record, student added to ballot
   OR "Reject" → Deletes application
```

### Flow 3: Student Casts Vote

```
Student:
1. Navigate to /elections
2. See active elections and upcoming elections
3. Click "Vote Now" for active election
4. See all eligible positions and candidates
5. For each position, see candidate cards (photo, name, bio)
6. Select candidate for each eligible position
7. Submit vote form
8. Vote recorded with timestamp
9. See "Already Voted" badge next time on election card
```

### Flow 4: Super Admin Manages Results

```
Super Admin (Pre-Publishing):
1. Navigate to /admin/elections
2. Click on active election
3. Click "View Results" (before voting closed)
4. See all votes with voter names/IDs
5. Can delete suspicious votes
   - Deleted vote added to DeletedVote table
   - Student cannot re-vote for position
6. See vote count breakdown
7. When ready, click "Close Voting Now"
   - Transition: active → voting_closed
   - Warning shown if past end_datetime

Super Admin (Post-Voting Closed):
1. Review final results
2. Click "Publish Results"
   - Transition: voting_closed → results_published
   - Set published_at timestamp
   - All vote data becomes immutable

Student (Post-Publishing):
1. Navigate to /elections
2. See election marked as "results_published"
3. Click "View Results"
4. See anonymized vote counts (no voter names)
5. See "Results were published on [date]"
```

---

## Security & Validation

### Authentication & Authorization

#### Election Management
- **Super Admin Only**: All election CRUD routes require `current_admin.role == "super_admin"`
- Validate on every route entry
- Return 403 Forbidden if not super admin

#### Candidate Application
- **Authenticated Students**: Require valid student JWT token
- Check student status = "approved" before allowing application
- Prevent duplicate applications via database check

#### Voting
- **Authenticated Students**: Require valid student JWT token
- Check student status = "approved"
- Verify student hasn't already voted for position (DB unique constraint)
- Check student not in DeletedVote table for position

#### Results
- **Admin**: Super admin only for detailed results (voter names)
- **Student**: Can view anonymized results only if published
- No voter names visible to students under any circumstance

### Eligibility Validation

#### Candidate Eligibility (Can Apply)
- Student gender matches position gender_restriction
- Student series/department matches position scope
- Student is approved status
- Election in active state
- Student hasn't already applied for position

#### Voter Eligibility (Can Vote)
- Student gender matches position gender_restriction
- Student series/department matches position scope
- Student is approved status
- Election in active state
- Current time >= start_datetime AND < end_datetime
- Student hasn't already voted for position (Vote unique constraint + DeletedVote check)

### Data Validation

#### Election Fields
- name: non-empty string, max 255 chars
- type: must be "series" or "departmental"
- start_datetime: valid datetime, must be before end_datetime
- end_datetime: valid datetime, must be after start_datetime

#### Position Fields
- name: non-empty string, max 255 chars
- gender_restriction: one of "All", "Male", "Female", "Other", "Male-Female"
- series_id: optional, must exist in Series table
- department: optional, must be valid department

#### Application Fields
- bio_text: optional, max 500 characters
- photo_path: optional, must be valid Cloudinary URL (if uploaded)

#### Vote Fields
- student_id: must exist in Student table
- position_id: must exist in Position table
- candidate_id: must exist in Candidate table
- Unique constraint on (student_id, position_id)

### State Validation

#### Election State Machine
```
draft ──activate──> active ──close──> voting_closed ──publish──> results_published
                        ▲                    ▲                           │
                        └────────────────────┴───────────────────────────┘
                                   (cannot go back)
```

**Transition Rules**:
- draft → active: Only super admin, only if at least one position exists
- active → voting_closed: Only super admin, manual button
- voting_closed → results_published: Only super admin
- No reverse transitions allowed
- Cannot skip states

### Vote Integrity

#### Duplicate Vote Prevention (Database Level)
- Unique constraint: `UNIQUE(student_id, position_id)` on Vote table
- Application tries to insert duplicate → Database rejects with unique constraint violation
- Application catches error and returns "You have already voted for this position"

#### Deleted Vote Tracking
- When super admin deletes vote, record added to DeletedVote table
- DeletedVote stores: student_id, position_id, deleted_at
- Before accepting new vote, check if (student_id, position_id) exists in DeletedVote
- If found, reject vote with message: "You cannot vote again after a previous vote was removed for irregularities"

#### Results Immutability
- After election published_at is set, all vote modifications prevented
- Routes check: `if election.published_at is not None: raise HTTPException(403, "Election results published")`
- Prevents:
  - Vote deletion
  - New votes
  - Application approvals
  - State changes

---

## Testing Strategy

### Unit Tests

#### Test Helper Functions
```python
def test_is_super_admin():
    # Test with super admin → True
    # Test with regular admin → False
    # Test with student → False

def test_can_apply_for_position():
    # Test eligible student → True
    # Test wrong gender → False
    # Test wrong series → False
    # Test already applied → False

def test_can_vote_for_position():
    # Test eligible student → True
    # Test already voted → False
    # Test deleted vote → False
    # Test wrong gender → False
    # Test election not active → False
    # Test outside voting window → False

def test_is_election_active():
    # Test draft election → False
    # Test active election before end_time → True
    # Test active election after end_time → False
    # Test voting_closed → False
    # Test results_published → False
```

#### Test Database Models
```python
def test_vote_unique_constraint():
    # Insert vote for (student_id=1, position_id=1)
    # Try to insert duplicate → Should fail with unique constraint error

def test_election_cascade_delete():
    # Create election with positions and votes
    # Delete election → Should cascade delete all related data
```

### Integration Tests

#### Election Creation Workflow
```python
def test_election_creation_workflow():
    # Create election (draft)
    # Add positions
    # Activate election
    # Verify state transitions work
```

#### Candidate Application Workflow
```python
def test_candidate_application_workflow():
    # Student applies for position
    # Admin reviews application
    # Admin approves → Candidate created
    # Verify candidate appears in voting options
```

#### Voting Workflow
```python
def test_voting_workflow():
    # Student casts vote
    # Verify vote recorded
    # Try to vote again → Should fail (unique constraint)
    # Try to vote from deleted vote → Should fail (DeletedVote check)
```

#### Vote Deletion & Re-voting Prevention
```python
def test_vote_deletion_and_reVote_prevention():
    # Student votes
    # Admin deletes vote
    # Student tries to vote again → Should fail
    # Verify DeletedVote record created
```

#### Results Publishing
```python
def test_results_publishing():
    # Election in voting_closed
    # Publish results → published_at set
    # Try to delete vote → Should fail (403)
    # Try to approve application → Should fail (403)
    # Verify results immutable
```

### Manual Testing Checklist

#### Super Admin
- [ ] Create election (draft)
- [ ] Edit election details
- [ ] Add/edit/delete positions
- [ ] Activate election
- [ ] View pending applications
- [ ] Approve/reject applications
- [ ] View votes (with voter details)
- [ ] Delete suspicious votes
- [ ] Close voting manually
- [ ] Publish results
- [ ] View published results
- [ ] Verify results immutable (no more edits possible)

#### Student
- [ ] View available elections (filtered by eligibility)
- [ ] Apply for position (with photo/bio)
- [ ] View eligibility criteria
- [ ] Cast votes (one per position, multiple across positions)
- [ ] See "Already Voted" status
- [ ] View published results (anonymized)
- [ ] Cannot vote after deleted vote (re-voting prevention)

#### Concurrent Voting
- [ ] 100+ students vote simultaneously
- [ ] Verify no duplicate votes recorded
- [ ] Verify vote counts accurate
- [ ] Verify database performance acceptable

---

## Deployment Checklist

### Pre-Deployment

- [ ] All tests pass (unit, integration, manual)
- [ ] Code reviewed and approved
- [ ] Database migration tested on staging
- [ ] Performance benchmarks met (< 2s for results, < 500ms for votes)
- [ ] Security audit completed (no SQL injection, XSS, etc.)
- [ ] Documentation complete and reviewed
- [ ] API documentation up-to-date
- [ ] User guides created and reviewed

### Deployment Steps

1. **Database Migration**
   - [ ] Backup production database
   - [ ] Run migration script: `/app/models/voting_migration.sql`
   - [ ] Verify tables created with correct schema
   - [ ] Verify indexes exist and perform

2. **Code Deployment**
   - [ ] Merge to production branch
   - [ ] Deploy to Render (or hosting platform)
   - [ ] Verify deployment successful
   - [ ] Check logs for errors

3. **Post-Deployment Verification**
   - [ ] All routes accessible
   - [ ] Database queries working
   - [ ] Cloudinary integration working
   - [ ] Email notifications working (if applicable)
   - [ ] UI rendering correctly
   - [ ] No 500 errors in logs

4. **Monitoring & Support**
   - [ ] Set up error logging/alerting
   - [ ] Monitor database performance
   - [ ] Gather user feedback
   - [ ] Document any issues
   - [ ] Prepare rollback plan (if needed)

### Post-Deployment

- [ ] Announce feature to users
- [ ] Provide user support documentation
- [ ] Monitor for issues for 1 week
- [ ] Gather feedback and document improvements
- [ ] Plan Phase 2 enhancements (if any)

---

## Timeline Overview

| Phase | Component | Duration | Start | End |
|-------|-----------|----------|-------|-----|
| 1 | Database & Models | 1 week | Week 1 | Week 1 |
| 2 | Election Management | 1 week | Week 2 | Week 2 |
| 3 | Candidate Application | 1 week | Week 3 | Week 3 |
| 4 | Voting System | 1 week | Week 4 | Week 4 |
| 5 | Results & Publishing | 1 week | Week 5 | Week 5 |
| 6 | Dashboard & UI | 1 week | Week 6 | Week 6 |
| 7 | Testing & QA | 1 week | Week 7 | Week 7 |
| 8 | Documentation & Deploy | 1 week | Week 8 | Week 8 |
| **Total** | | **8 weeks** | | |

**Total Effort**: ~200-250 hours (40-50 hours/week for full-time developer)

---

## Appendix: Hardcoded Default Positions

```python
DEFAULT_POSITIONS = [
    {
        "name": "President",
        "description": "Overall leader of the organization"
    },
    {
        "name": "Vice President",
        "description": "Assists the President"
    },
    {
        "name": "Secretary",
        "description": "Handles documentation and communication"
    },
    {
        "name": "Treasurer",
        "description": "Manages finances and budgets"
    },
    {
        "name": "Welfare Officer",
        "description": "Addresses student welfare and concerns"
    }
]
```

These defaults are pre-populated in the position creation form, with options to:
- Select any subset of defaults
- Add custom positions
- Modify selected positions (name, gender/series restrictions)

---

## Appendix: Database Schema SQL

See `/app/models/voting_migration.sql` for complete schema definition.

---

## Appendix: API Documentation Template

```markdown
## Election Management API

### Create Election
**POST** `/admin/elections`

**Request**:
```json
{
    "name": "2024/2025 Leadership Elections",
    "type": "series",
    "start_datetime": "2025-02-15T09:00:00Z",
    "end_datetime": "2025-02-15T17:00:00Z"
}
```

**Response** (201 Created):
```json
{
    "id": 1,
    "name": "2024/2025 Leadership Elections",
    "type": "series",
    "state": "draft",
    "start_datetime": "2025-02-15T09:00:00Z",
    "end_datetime": "2025-02-15T17:00:00Z",
    "created_at": "2025-02-01T10:00:00Z",
    "created_by": 1,
    "published_at": null,
    "is_active": true
}
```

[Continue for all endpoints...]
```

---

## Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | Dec 2, 2025 | Documentation Team | Initial voting system specification |

---

**Next Steps**:
1. Review and approve this document
2. Clarify any ambiguities with stakeholders
3. Begin Phase 1: Database Schema Design
4. Create detailed task breakdowns for development team

