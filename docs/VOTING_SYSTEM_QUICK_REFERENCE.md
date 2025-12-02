# Voting System - Quick Reference Guide

## Document Overview

This directory contains comprehensive documentation for the UniVerify Voting System implementation.

### Files in This Documentation

1. **VOTING_SYSTEM_IMPLEMENTATION.md** (Main Document)
   - Complete system specification and design
   - Database models and schemas
   - Detailed API routes for all components
   - User flows and workflows
   - Security and validation rules
   - Testing strategy and deployment checklist
   - **Use this for**: Detailed reference, design decisions, specifications

2. **VOTING_SYSTEM_ROADMAP.md** (This File)
   - 8-phase implementation roadmap
   - Milestone breakdown with effort estimates
   - Dependency diagram and component ordering
   - Risk assessment and mitigation
   - Success criteria
   - **Use this for**: Project planning, progress tracking, milestone management

---

## System Overview

**Purpose**: Enable democratic elections within Faculty of Computing  
**Status**: Documentation Phase (Ready for Implementation)  
**Timeline**: 8 weeks (40-50 hours/week for full-time developer)  
**Total Effort**: ~160 hours

### Key Features
✅ Super admin election management with state transitions  
✅ Candidate application and screening workflow  
✅ Secure one-vote-per-position voting system  
✅ Detailed admin results vs. anonymized student results  
✅ Immutable results after publishing  
✅ Deleted votes prevent re-voting (no audit trail)  
✅ Multiple concurrent elections support  
✅ Scheduled voting windows with manual closure  

---

## Database Models (5 Core Tables)

```
Election
├── Positions (many)
│   ├── Candidates (via approved applications)
│   └── Votes (many)
│
├── CandidateApplications
│   └── Candidate (after approval)
│
└── Votes
    └── Student (unique per position)

DeletedVote (auxiliary table)
└── Track deleted votes to prevent re-voting
```

### Quick Schema Reference

| Model | Purpose | Key Fields |
|-------|---------|-----------|
| **Election** | Election metadata | name, type, state, start/end_datetime |
| **Position** | Office/post to vote for | name, gender_restriction, is_hardcoded |
| **CandidateApplication** | Student applies | student_id, position_id, status, bio |
| **Candidate** | Approved applicant | application_id, photo_path, bio_text |
| **Vote** | Student's vote | student_id, position_id, candidate_id |
| **DeletedVote** | Prevent re-voting | student_id, position_id (no audit trail) |

---

## Election Workflow

### State Machine

```
DRAFT → ACTIVE → VOTING_CLOSED → RESULTS_PUBLISHED
(Create)  (Activate)  (Close)       (Publish)
         ├─ Apply
         └─ Vote
```

### User Workflows

#### 1. Super Admin: Create Election
```
Create Election (draft)
  ↓
Add Positions (select defaults or custom)
  ↓
Activate Election (state: draft → active)
  ↓
ELECTION READY FOR CANDIDATES TO APPLY & VOTE
```

#### 2. Student: Apply as Candidate
```
View Active Elections
  ↓
Click Position to Apply
  ↓
Choose Photo (existing or upload new)
  ↓
Enter Bio (optional)
  ↓
Submit Application (status: pending)
  ↓
Admin Reviews & Approves
  ↓
Student Added to Ballot (Candidate record created)
```

#### 3. Student: Cast Vote
```
View Active Elections
  ↓
Click "Vote Now"
  ↓
See Eligible Positions & Candidates
  ↓
Select Candidate for Each Position
  ↓
Submit Vote (recorded with timestamp)
  ↓
Vote Recorded (student_id + position_id enforced unique)
```

#### 4. Super Admin: Manage Results
```
View Results (pre-publishing)
  ├─ See Voter Names & Vote Details
  ├─ Delete Suspicious Votes (prevents re-voting)
  └─ Close Voting Manually (if past end_time)
  ↓
Click "Publish Results"
  ↓
Results Published (published_at set)
  ↓
All Modifications Locked
```

---

## API Routes (25 Total)

### Election Management (6 routes) — Super Admin Only
```
GET    /admin/elections              List all elections
POST   /admin/elections              Create election (draft)
GET    /admin/elections/{id}         Get election details
POST   /admin/elections/{id}         Update election
POST   /admin/elections/{id}/delete  Delete election (draft only)
POST   /admin/elections/{id}/state   Transition state
```

### Position Management (4 routes) — Super Admin Only
```
POST   /admin/elections/{id}/positions              Add position
GET    /admin/elections/{id}/positions              List positions
POST   /admin/elections/{id}/positions/{pos_id}    Update position
POST   /admin/elections/{id}/positions/{pos_id}/delete Delete position
```

### Candidate Application (5 routes) — Students/Super Admin
```
GET    /elections/{id}/positions/{pos_id}/apply          Application form
POST   /elections/{id}/positions/{pos_id}/apply          Submit application
GET    /admin/elections/{id}/applications                List applications
POST   /admin/elections/{id}/applications/{app_id}/approve Approve
POST   /admin/elections/{id}/applications/{app_id}/reject Reject
```

### Voting (3 routes) — Students
```
GET    /elections/{id}/vote         Voting interface
POST   /elections/{id}/vote         Cast vote
GET    /elections/{id}/results      Student results (anonymized)
```

### Vote Management (2 routes) — Super Admin Only (Pre-Publishing)
```
GET    /admin/elections/{id}/votes            List all votes
POST   /admin/elections/{id}/votes/{id}/delete Delete vote
```

### Results Management (3 routes) — Super Admin Only
```
GET    /admin/elections/{id}/results  Admin results (detailed with voter info)
POST   /admin/elections/{id}/publish  Publish results (lock all modifications)
[Manual: Close Voting Now button in results page]
```

### Dashboard (2 routes)
```
GET    /elections                    Student election dashboard (filtered by eligibility)
GET    /admin/elections              (Already exists, show election management)
```

---

## Validation Rules

### Candidate Eligibility (Can Apply)
✓ Student gender matches position gender_restriction  
✓ Student series/department matches position scope  
✓ Student is approved status  
✓ Election in active state  
✓ Student hasn't already applied for position  

### Voter Eligibility (Can Vote)
✓ Student gender matches position gender_restriction  
✓ Student series/department matches position scope  
✓ Student is approved status  
✓ Election in active state  
✓ Current time within voting window (start ≤ now < end)  
✓ Student hasn't already voted for position  
✓ Student not in DeletedVote table for position  

### Vote Uniqueness
✓ Database unique constraint: `(student_id, position_id)`  
✓ Hard constraint at DB level prevents duplicates  
✓ Application error handling for constraint violation  

### Results Immutability (After Publishing)
✓ `published_at` timestamp set  
✓ All routes check: `if election.published_at is not None: raise 403`  
✓ Prevents: vote deletion, new votes, application changes, state changes  

---

## Key Implementation Details

### Photo Handling
- **Student Registration**: Stored in `Student.photo_path` (Cloudinary URL)
- **Candidate Application**: Student chooses:
  - Option 1: Use existing `Student.photo_path`
  - Option 2: Upload new photo to Cloudinary → stored in `Candidate.photo_path`
- **Display**: Voting page shows `Candidate.photo_path` (or `Student.photo_path` if not provided)

### Vote Deletion & Re-voting Prevention
```
Super Admin Deletes Vote:
  1. Delete Vote record
  2. Insert (student_id, position_id) into DeletedVote table
  3. No audit trail of deletion itself (per requirement)

Student Tries to Vote Again:
  1. Check Vote table for (student_id, position_id) → Not found ✓
  2. Check DeletedVote table for (student_id, position_id) → Found ✗
  3. Reject with: "You cannot vote again after a previous vote was removed"
```

### State Transition Warnings
```
Close Voting Manually (Active → Voting Closed):
  - If current_time > election.end_datetime:
    - Show warning: "Voting period already ended. Are you sure?"
    - Require super admin confirmation
  - If current_time < election.end_datetime:
    - Show info: "Voting will close immediately"
```

### Results Publishing Lock
```
After election.published_at is set:
  - All vote deletions: 403 Forbidden
  - All vote submissions: 403 Forbidden
  - All application approvals: 403 Forbidden
  - All state changes: 403 Forbidden
  - Students can view: anonymized results only
  - Admins can view: results but no modifications allowed
```

---

## Hardcoded Default Positions

Pre-populated in position creation form (super admin selects which to include):

1. **President** — Overall leader
2. **Vice President** — Assists President
3. **Secretary** — Documentation & communication
4. **Treasurer** — Finances & budgets
5. **Welfare Officer** — Student welfare & concerns

Plus unlimited custom positions super admin can add.

---

## Permission Model

### Super Admin
✅ Create/edit/delete elections (draft only)  
✅ Create/manage positions  
✅ Transition election states  
✅ Review/approve/reject candidate applications  
✅ View all votes with voter details  
✅ Delete votes (pre-publishing)  
✅ Publish results and lock data  
✅ Close voting manually  

### Admin (Regular)
❌ No voting system access (not applicable)  

### Student
✅ Apply for positions (if eligible)  
✅ Vote for positions (if eligible, once per position)  
✅ View election dashboard (filtered by eligibility)  
✅ View published results (anonymized only)  
❌ Cannot view other voters  
❌ Cannot delete votes  
❌ Cannot re-vote after deletion  

---

## Implementation Phases (8 Weeks)

| Week | Phase | Focus | Key Deliverables |
|------|-------|-------|------------------|
| 1 | Foundation | Database models, migration, helpers | 5 models, SQL, utils |
| 2 | Admin Elections | CRUD, positions, state transitions | 9 routes, 3 templates |
| 3 | Applications | Candidate apply/screening | 5 routes, 2 templates |
| 4 | Voting | Vote casting, management | 5 routes, 1 template |
| 5 | Results | Results display, publishing | 3 routes, 2 templates |
| 6 | Dashboard | Election listing, filtering | 2 routes, 1 template |
| 7 | Testing | Unit, integration, manual tests | Tests + QA report |
| 8 | Documentation | API docs, user guides, deployment | Docs + deployment |

---

## Testing Coverage

### Unit Tests (~20 tests)
- Helper functions (eligibility, state validation)
- Model constraints (unique votes, cascade deletes)
- Vote deletion prevention

### Integration Tests (~15 tests)
- End-to-end workflows
- State transitions
- Concurrent voting

### Manual Tests (~30+ scenarios)
- UI responsiveness
- Error handling
- Security validation
- Performance (1000+ elections, 10k+ votes)

### Coverage Target: 80%+

---

## Common Issues & Solutions

### Issue: Student Can Vote Multiple Times for Same Position
**Cause**: Unique constraint not enforced or duplicate vote check missing  
**Solution**: 
- Database: `UNIQUE(student_id, position_id)` on Vote table
- Application: Catch unique constraint violation, display error

### Issue: Student Can Re-vote After Deletion
**Cause**: DeletedVote table not checked before accepting new vote  
**Solution**: 
- Before accepting vote, check DeletedVote table
- If found, reject with clear message

### Issue: Results Still Editable After Publishing
**Cause**: `published_at` check missing on routes  
**Solution**: 
- Add check at route entry: `if election.published_at is not None: raise 403`
- Prevent all vote modifications

### Issue: Student Sees Another Student's Name in Results
**Cause**: Voter details shown to students instead of anonymized  
**Solution**: 
- `/elections/{id}/results` → anonymized (vote counts only)
- `/admin/elections/{id}/results` → detailed (voter names)

---

## Performance Targets

| Operation | Target | Implementation |
|-----------|--------|-----------------|
| List elections | < 1s (1000+ elections) | Index on (state, created_at) |
| Cast vote | < 500ms | Unique constraint at DB level |
| View results (admin) | < 2s (10k+ votes) | Index on (position_id, candidate_id) |
| View results (student) | < 1s | Aggregation query optimization |
| Filter elections (student) | < 500ms | Series/dept/gender index |

---

## Deployment Steps

1. **Database Migration**: Run `voting_migration.sql`
2. **Code Deployment**: Merge & deploy to Render
3. **Verification**: Test all routes in production
4. **Monitoring**: Set up error logging & alerts
5. **Announcement**: Notify users of new feature

---

## Quick Links

📄 **Full Specification**: [VOTING_SYSTEM_IMPLEMENTATION.md](./VOTING_SYSTEM_IMPLEMENTATION.md)  
📊 **Roadmap & Milestones**: [VOTING_SYSTEM_ROADMAP.md](./VOTING_SYSTEM_ROADMAP.md)  
🗺️ **This Quick Reference**: VOTING_SYSTEM_QUICK_REFERENCE.md  

---

## Getting Started

### For Developers
1. Read full specification: `VOTING_SYSTEM_IMPLEMENTATION.md`
2. Review roadmap: `VOTING_SYSTEM_ROADMAP.md`
3. Start Phase 1: Database schema design
4. Reference models: `/app/models/models.py`
5. Create helpers: `/app/utils/voting_utils.py`

### For Project Managers
1. Review roadmap and timeline
2. Break down milestones into tasks
3. Assign tasks to team
4. Track progress weekly
5. Monitor risks and mitigations

### For QA/Testing
1. Review testing strategy section
2. Create test cases from workflows
3. Test each phase as it's completed
4. Validate security and performance
5. Document issues and resolutions

---

## Contact & Support

For questions about this documentation:
- Review the full specification first
- Check FAQ section in main document
- Consult roadmap for timeline questions
- Escalate design questions to team lead

---

**Document Version**: 1.0  
**Last Updated**: December 2, 2025  
**Status**: Ready for Implementation  
**Audience**: Development Team, Project Managers, QA Team
