# Context Engineering - Practical Implementation Examples
## Real templates, folder structures, and code samples

---

## 📁 .AGENT FOLDER STRUCTURE (COMPLETE EXAMPLE)

```
project-root/
├── .agent/
│   ├── README.md (INDEX - READ THIS FIRST)
│   ├── /tasks/
│   │   ├── feature-todo-app-PRD.md
│   │   ├── feature-authentication-PRD.md
│   │   ├── feature-todo-app-TASKS.md
│   │   ├── feature-authentication-TASKS.md
│   │   └── completed/ (archive old tasks)
│   │
│   ├── /system/
│   │   ├── DATABASE_SCHEMA.md (full DB design)
│   │   ├── API_ENDPOINTS.md (all endpoints documented)
│   │   ├── ARCHITECTURE.md (system design)
│   │   ├── DEPENDENCIES.md (all packages & versions)
│   │   └── ENVIRONMENT.md (env vars & setup)
│   │
│   └── /sops/
│       ├── AUTHENTICATION_FLOW.md
│       ├── DATABASE_MIGRATIONS.md
│       ├── ERROR_HANDLING_STANDARD.md
│       ├── API_RESPONSE_FORMAT.md
│       ├── COMMON_AI_MISTAKES.md (AI tends to do X, fix with Y)
│       └── GIT_WORKFLOW.md
│
├── src/
├── tests/
├── package.json
└── ...
```

---

## 📋 EXAMPLE: .AGENT/README.md (The Index)

```markdown
# Agent Quick Reference - Todo App

**Project:** Todo Application with Auth  
**Tech Stack:** React, Express, PostgreSQL, JWT  
**Last Updated:** 2026-06-02  

## 🚀 Before Starting

Start HERE for every task:
1. Read the relevant PRD in `/tasks/`
2. Check `/system/` for technical details
3. Review `/sops/` for common patterns
4. Only then write code

## 📚 Quick Navigation

### Database
- **Schema:** See `/system/DATABASE_SCHEMA.md`
- **Main tables:** users, todos, categories
- **Current migrations:** 3 completed, see migrations/ folder

### API
- **Base URL:** http://localhost:3000/api
- **All endpoints:** See `/system/API_ENDPOINTS.md`
- **Authentication:** JWT in Authorization header
- **Response format:** See `/sops/API_RESPONSE_FORMAT.md`

### Authentication
- **Flow:** See `/sops/AUTHENTICATION_FLOW.md`
- **Tokens:** JWT, 1-hour expiry, refresh token rotate
- **Logout:** Invalidates refresh token in DB

### Common Patterns

**If you need to...**
- Add new API endpoint → `/sops/API_RESPONSE_FORMAT.md`
- Create database migration → `/sops/DATABASE_MIGRATIONS.md`
- Implement error handling → `/sops/ERROR_HANDLING_STANDARD.md`
- Handle authentication → `/sops/AUTHENTICATION_FLOW.md`

## ⚠️ Common AI Mistakes (Watch Out!)

See `/sops/COMMON_AI_MISTAKES.md` for things AI tends to get wrong

## 📊 Current Status

- **Active PRDs:** 2 (todos, auth)
- **Completed features:** Auth backend
- **In progress:** Frontend todo list
- **Blockers:** None currently

## 🔗 File Relationships

```
Database Schema → API Endpoints → Frontend Components
     ↓                  ↓               ↓
/system/DB      /system/API      src/components/
     ↓                  ↓               ↓
/sops/Migrations /sops/ErrorHandling /sops/CommonMistakes
```

---

# DETAILED DOCUMENTATION

## Database Schema
[See DATABASE_SCHEMA.md]

## API Endpoints
[See API_ENDPOINTS.md]

## Authentication Flow
[See AUTHENTICATION_FLOW.md]
```

---

## 🗄️ EXAMPLE: /SYSTEM/DATABASE_SCHEMA.md

```markdown
# Database Schema - Todo App

## Overview
PostgreSQL database for Todo application with user authentication.

## Tables

### users
```sql
CREATE TABLE users (
  id SERIAL PRIMARY KEY,
  email VARCHAR(255) UNIQUE NOT NULL,
  username VARCHAR(100) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_email (email),
  INDEX idx_username (username)
);
```

**Purpose:** Store user account information  
**Key constraints:** email unique, username unique  
**Relationships:** users.id → todos.user_id, users.id → refresh_tokens.user_id

### todos
```sql
CREATE TABLE todos (
  id SERIAL PRIMARY KEY,
  user_id INTEGER NOT NULL,
  title VARCHAR(255) NOT NULL,
  description TEXT,
  completed BOOLEAN DEFAULT FALSE,
  category_id INTEGER,
  priority ENUM('low', 'medium', 'high') DEFAULT 'medium',
  due_date DATE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (category_id) REFERENCES categories(id),
  INDEX idx_user_id (user_id),
  INDEX idx_completed (completed),
  INDEX idx_due_date (due_date)
);
```

**Purpose:** Store individual todo items  
**Key constraints:** Must have user_id (no orphaned todos)  
**Cascade:** Delete todos if user deleted  
**Relationships:** todos.category_id → categories.id

### categories
```sql
CREATE TABLE categories (
  id SERIAL PRIMARY KEY,
  user_id INTEGER NOT NULL,
  name VARCHAR(100) NOT NULL,
  color VARCHAR(7) DEFAULT '#000000',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_user_id (user_id),
  UNIQUE KEY unique_user_category (user_id, name)
);
```

**Purpose:** User-defined todo categories  
**Key constraints:** Name unique per user  
**Cascade:** Delete categories if user deleted

### refresh_tokens
```sql
CREATE TABLE refresh_tokens (
  id SERIAL PRIMARY KEY,
  user_id INTEGER NOT NULL,
  token_hash VARCHAR(255) NOT NULL,
  expires_at TIMESTAMP NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_user_id (user_id),
  INDEX idx_expires_at (expires_at)
);
```

**Purpose:** Track valid refresh tokens for extended sessions  
**Key constraints:** Prevent token reuse  
**Lifecycle:** Expire after 7 days

## Relationships Diagram

```
users
├── 1:N → todos (user_id)
├── 1:N → categories (user_id)
└── 1:N → refresh_tokens (user_id)

todos
└── N:1 → categories (category_id)
```

## Important Notes for AI

- **Timestamps:** Always include `created_at` and `updated_at` for audit trail
- **Cascade deletes:** Deleting user removes all associated data
- **Indexes:** Already on hot paths (email, user_id, completed, due_date)
- **No N:M yet:** Not needed for current features
```

---

## 📡 EXAMPLE: /SYSTEM/API_ENDPOINTS.md

```markdown
# API Endpoints Documentation

**Base URL:** `http://localhost:3000/api`

## Authentication Endpoints

### Register User
```
POST /auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "username": "john_doe",
  "password": "securePassword123"
}

Response 201:
{
  "success": true,
  "message": "User created",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "username": "john_doe"
  },
  "tokens": {
    "accessToken": "eyJhbG...",
    "refreshToken": "eyJhbG..."
  }
}
```

**Status codes:**
- 201: User created successfully
- 400: Email already exists / Invalid input
- 500: Server error

---

### Login
```
POST /auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securePassword123"
}

Response 200:
{
  "success": true,
  "tokens": {
    "accessToken": "eyJhbG...",
    "refreshToken": "eyJhbG..."
  }
}
```

**Status codes:**
- 200: Login successful
- 401: Invalid credentials
- 404: User not found

---

### Refresh Token
```
POST /auth/refresh
Content-Type: application/json

{
  "refreshToken": "eyJhbG..."
}

Response 200:
{
  "accessToken": "eyJhbG...",
  "refreshToken": "eyJhbG..."
}
```

---

## Todo Endpoints

### Create Todo
```
POST /todos
Authorization: Bearer {accessToken}
Content-Type: application/json

{
  "title": "Complete project",
  "description": "Finish the context engineering guide",
  "categoryId": 1,
  "priority": "high",
  "dueDate": "2026-06-15"
}

Response 201:
{
  "success": true,
  "todo": {
    "id": 42,
    "userId": 1,
    "title": "Complete project",
    "completed": false,
    "categoryId": 1,
    "priority": "high",
    "dueDate": "2026-06-15",
    "createdAt": "2026-06-02T10:00:00Z"
  }
}
```

---

### Get All Todos
```
GET /todos?completed=false&categoryId=1&sort=dueDate
Authorization: Bearer {accessToken}

Response 200:
{
  "success": true,
  "todos": [
    { id: 42, title: "...", completed: false, ... },
    { id: 43, title: "...", completed: false, ... }
  ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 2
  }
}
```

**Query parameters:**
- `completed`: true/false (optional)
- `categoryId`: number (optional)
- `sort`: dueDate/priority/createdAt (optional)
- `page`: number, default 1
- `limit`: number, default 20, max 100

---

[Continue with more endpoints...]
```

---

## ⚡ EXAMPLE: /SOPS/COMMON_AI_MISTAKES.md

```markdown
# Common AI Mistakes & Fixes

Things Claude tends to do wrong in this project. Reference when issues arise.

## Mistake #1: Forgetting to Hash Passwords

❌ **Wrong:**
```javascript
const user = await User.create({
  email,
  username,
  password: password // Stored in plain text!
});
```

✅ **Correct:**
```javascript
const hashedPassword = await bcrypt.hash(password, 10);
const user = await User.create({
  email,
  username,
  password_hash: hashedPassword
});
```

**Why:** Passwords MUST be hashed. Use bcrypt with rounds ≥ 10.

---

## Mistake #2: Creating Orphaned Todos

❌ **Wrong:**
```javascript
// Deleting user without handling todos
await User.destroy({ where: { id: userId } });
```

✅ **Correct:**
```javascript
// CASCADE DELETE handles this, but you can also do:
await Todo.destroy({ where: { user_id: userId } });
await User.destroy({ where: { id: userId } });
```

**Why:** Database has CASCADE but should be explicit in code too.

---

## Mistake #3: Not Validating Authorization

❌ **Wrong:**
```javascript
app.delete('/todos/:id', async (req, res) => {
  // No check that todo belongs to logged-in user!
  await Todo.destroy({ where: { id: req.params.id } });
});
```

✅ **Correct:**
```javascript
app.delete('/todos/:id', async (req, res) => {
  const todo = await Todo.findByPk(req.params.id);
  
  // MUST check user owns this todo
  if (todo.user_id !== req.user.id) {
    return res.status(403).json({ error: 'Unauthorized' });
  }
  
  await todo.destroy();
});
```

**Why:** User could delete other users' todos without this check.

---

## Mistake #4: Hardcoding Dates

❌ **Wrong:**
```javascript
const dueDate = new Date('2026-06-15'); // Hardcoded!
```

✅ **Correct:**
```javascript
const dueDate = req.body.dueDate || null;
// Validate format with date library
```

**Why:** Date should come from user input, not hardcoded.

---

## Mistake #5: No Input Validation

❌ **Wrong:**
```javascript
const todo = await Todo.create({
  title: req.body.title,
  description: req.body.description
});
```

✅ **Correct:**
```javascript
// Use middleware for validation
if (!req.body.title || req.body.title.trim() === '') {
  return res.status(400).json({ error: 'Title required' });
}
if (req.body.title.length > 255) {
  return res.status(400).json({ error: 'Title too long' });
}

const todo = await Todo.create({
  title: req.body.title.trim(),
  description: req.body.description || null
});
```

**Why:** Never trust user input. Validate everything at boundaries.

---

## Mistake #6: Wrong Token Expiry Check

❌ **Wrong:**
```javascript
if (token.createdAt > Date.now()) {
  // Token is valid
}
```

✅ **Correct:**
```javascript
if (token.expiresAt > Date.now()) {
  // Token is still valid
}
```

**Why:** Check expires_at, not created_at.

---

## Mistake #7: Missing Error Handling

❌ **Wrong:**
```javascript
app.get('/todos', async (req, res) => {
  const todos = await Todo.findAll();
  res.json(todos);
});
```

✅ **Correct:**
```javascript
app.get('/todos', async (req, res) => {
  try {
    const todos = await Todo.findAll({
      where: { user_id: req.user.id }
    });
    res.json({ success: true, todos });
  } catch (error) {
    console.error('Error fetching todos:', error);
    res.status(500).json({ 
      success: false, 
      error: 'Failed to fetch todos' 
    });
  }
});
```

**Why:** Always wrap DB calls in try/catch.

---

## Mistake #8: Case Sensitivity

❌ **Wrong:**
```javascript
User.findOne({ where: { email: req.body.email } })
// Fails if user registered with Email@Example.com
```

✅ **Correct:**
```javascript
User.findOne({ 
  where: sequelize.where(
    sequelize.fn('LOWER', sequelize.col('email')),
    sequelize.fn('LOWER', req.body.email.toLowerCase())
  )
})
```

**Why:** Emails should be case-insensitive.

---

## Mistake #9: No Pagination

❌ **Wrong:**
```javascript
const todos = await Todo.findAll({ 
  where: { user_id: userId } 
});
// Returns 10,000 todos, kills browser
```

✅ **Correct:**
```javascript
const page = Math.max(1, req.query.page || 1);
const limit = Math.min(100, req.query.limit || 20);
const offset = (page - 1) * limit;

const todos = await Todo.findAll({
  where: { user_id: userId },
  limit,
  offset,
  order: [['dueDate', 'ASC']]
});
```

**Why:** Large result sets cause performance issues.

---

## How to Use This File

When you see an error like:
- "User can see other users' todos" → Check Mistake #3
- "Password stored in plain text" → Check Mistake #1
- "API hangs with 50k todos" → Check Mistake #9
- "Token validation broken" → Check Mistake #6

Reference the section and use the ✅ **Correct** version.
```

---

## 📝 EXAMPLE: TASK DECOMPOSITION (ACTUAL EXAMPLE)

```markdown
# Feature: Todo List MVP - Task Decomposition

**PRD Approved:** 2026-06-02  
**Estimated Effort:** 40 tasks across 5 phases  
**Timeline:** 3-4 hours (if spec-driven)  

## Phase 1: Database Setup (5 tasks)

- [ ] **1.1** Create users table with schema
  - Input: Database running
  - Output: users table created
  - Verify: `SELECT COUNT(*) FROM users;` works
  - Est time: 5 min

- [ ] **1.2** Create todos table with foreign keys
  - Input: users table exists
  - Output: todos table with proper constraints
  - Verify: Can insert todo linked to user
  - Est time: 5 min

- [ ] **1.3** Create categories table
  - Input: users table exists
  - Output: categories table, one-to-many to todos
  - Verify: Can link todo to category
  - Est time: 5 min

- [ ] **1.4** Create indexes on hot columns (user_id, completed, due_date)
  - Input: All tables created
  - Output: Indexes created
  - Verify: EXPLAIN shows index usage
  - Est time: 5 min

- [ ] **1.5** Test database schema end-to-end
  - Input: All tables and indexes
  - Output: Sample data inserted, queries work
  - Verify: Can create user, todo, category and query relationships
  - Est time: 10 min

**Phase 1 Complete:** Database ready for API

---

## Phase 2: Authentication Backend (8 tasks)

- [ ] **2.1** Create User model with bcrypt hashing
  - Input: users table exists
  - Output: User model with password hashing
  - Test: Hash and verify password works
  - Est time: 10 min

- [ ] **2.2** Create POST /auth/register endpoint
  - Input: User model ready
  - Output: /register endpoint with validation
  - Test: Can register new user, email duplicate rejected
  - Est time: 15 min

- [ ] **2.3** Create POST /auth/login endpoint
  - Input: User model ready
  - Output: /login endpoint returns JWT
  - Test: Valid credentials return token, invalid rejected
  - Est time: 15 min

- [ ] **2.4** Create JWT middleware
  - Input: Login endpoint ready
  - Output: Middleware that validates Authorization header
  - Test: Protected routes accessible with token, denied without
  - Est time: 10 min

- [ ] **2.5** Create POST /auth/refresh endpoint
  - Input: JWT middleware ready
  - Output: Refresh token endpoint returns new access token
  - Test: Can use refresh token to get new access token
  - Est time: 15 min

- [ ] **2.6** Create refresh_tokens table
  - Input: users table exists
  - Output: Table to track valid refresh tokens
  - Test: Can store and validate refresh tokens
  - Est time: 5 min

- [ ] **2.7** Add token invalidation on logout
  - Input: refresh_tokens table exists
  - Output: Logout endpoint that invalidates refresh token
  - Test: Refresh token doesn't work after logout
  - Est time: 10 min

- [ ] **2.8** Write integration test for full auth flow
  - Input: All auth endpoints ready
  - Output: Test that registers, logs in, refreshes, logs out
  - Test: Full flow succeeds, invalid tokens fail
  - Est time: 15 min

**Phase 2 Complete:** Authentication backend ready

---

## Phase 3: Todo CRUD Backend (10 tasks)

- [ ] **3.1** Create Todo model
  - Input: todos table exists
  - Output: Todo model with associations
  - Test: Can create, read, update todo instances
  - Est time: 10 min

- [ ] **3.2** Create POST /todos endpoint
  - Input: Todo model ready, JWT middleware ready
  - Output: Create todo endpoint with validation
  - Test: Can create todo, title required, max length enforced
  - Est time: 15 min

- [ ] **3.3** Create GET /todos endpoint (all user's todos)
  - Input: Todo model ready, JWT middleware
  - Output: Get all todos for authenticated user
  - Test: User sees only their todos, pagination works
  - Est time: 15 min

- [ ] **3.4** Create GET /todos/:id endpoint
  - Input: Todo model ready
  - Output: Get single todo with authorization check
  - Test: Can get own todo, cannot get other user's todo
  - Est time: 10 min

- [ ] **3.5** Create PUT /todos/:id endpoint
  - Input: Todo model ready
  - Output: Update todo endpoint with auth check
  - Test: Can update own todo, cannot update other's
  - Est time: 15 min

- [ ] **3.6** Create DELETE /todos/:id endpoint
  - Input: Todo model ready
  - Output: Delete endpoint with auth check
  - Test: Can delete own, cannot delete other's
  - Est time: 10 min

- [ ] **3.7** Add todo completion toggle (PATCH /todos/:id/toggle)
  - Input: PUT endpoint exists
  - Output: Toggle completed status endpoint
  - Test: Toggling works, updates timestamp
  - Est time: 10 min

- [ ] **3.8** Add filtering by category
  - Input: GET /todos endpoint exists
  - Output: Query parameter support for categoryId
  - Test: Can filter todos by category
  - Est time: 10 min

- [ ] **3.9** Add filtering by completion status
  - Input: GET /todos endpoint exists
  - Output: Query parameter support for completed
  - Test: Can filter by completed/incomplete
  - Est time: 10 min

- [ ] **3.10** Write integration test for todo CRUD
  - Input: All todo endpoints ready
  - Output: Test create, read, update, delete flows
  - Test: All CRUD operations work, auth enforced
  - Est time: 20 min

**Phase 3 Complete:** Todo backend fully functional

---

## Phase 4: Category Management (5 tasks)

- [ ] **4.1** Create Category model
  - Input: categories table exists
  - Output: Category model with associations
  - Test: Can create, read, update category instances
  - Est time: 10 min

- [ ] **4.2** Create POST /categories endpoint
  - Input: Category model, JWT middleware
  - Output: Create category endpoint
  - Test: Can create category, name required
  - Est time: 10 min

- [ ] **4.3** Create GET /categories endpoint
  - Input: Category model ready
  - Output: Get all categories for user
  - Test: User sees only their categories
  - Est time: 10 min

- [ ] **4.4** Create PUT /categories/:id endpoint
  - Input: Category model ready
  - Output: Update category endpoint with auth
  - Test: Can update own category, cannot update other's
  - Est time: 10 min

- [ ] **4.5** Create DELETE /categories/:id endpoint
  - Input: Category model ready
  - Output: Delete endpoint with auth, cascade to todos
  - Test: Can delete category, todos updated/null'd appropriately
  - Est time: 10 min

**Phase 4 Complete:** Category management ready

---

## Phase 5: Testing & Documentation (4 tasks)

- [ ] **5.1** Write full integration test suite
  - Input: All endpoints done
  - Output: Jest test file covering all flows
  - Test: All tests pass
  - Est time: 30 min

- [ ] **5.2** Create API documentation (Swagger/OpenAPI)
  - Input: All endpoints finalized
  - Output: Swagger doc with all endpoints
  - Test: Documentation accurate and complete
  - Est time: 20 min

- [ ] **5.3** Performance testing (load test with 1k todos)
  - Input: All endpoints, indexes created
  - Output: Load test confirms acceptable performance
  - Test: Queries complete in <100ms
  - Est time: 15 min

- [ ] **5.4** Security audit (auth, input validation, SQL injection)
  - Input: All code complete
  - Output: Security checklist passed
  - Test: Cannot exploit with common attacks
  - Est time: 20 min

**Phase 5 Complete:** Production ready!

---

## Summary

- **Total Tasks:** 32 atomic tasks
- **Estimated Duration:** 4-5 hours with spec-driven approach
- **Key Checkpoints:** End of each phase requires review
- **Quality Gate:** All tests must pass before next phase
```

---

## 🎯 TEMPLATE: EXECUTION CHECKLIST (Per Task)

```markdown
# Task Execution Checklist

**Current Task:** 3.2 Create POST /todos endpoint  
**Started:** 2026-06-02 10:15 AM  

## ✅ Pre-Execution Checklist

- [ ] PRD read and understood
- [ ] Previous tasks completed and verified
- [ ] Relevant /system/ docs reviewed
- [ ] Relevant /sops/ docs reviewed
- [ ] Database schema understood
- [ ] API response format reviewed (/sops/)
- [ ] Authorization rules understood

## 🔨 Implementation Checklist

- [ ] Code written
- [ ] Follows /sops/API_RESPONSE_FORMAT.md
- [ ] Input validation implemented
- [ ] Authorization check included
- [ ] Error handling added
- [ ] Comments added for non-obvious logic
- [ ] Code formatted and linted

## ✔️ Testing Checklist

- [ ] Unit tests written and passing
- [ ] Test covers success case
- [ ] Test covers validation failure
- [ ] Test covers authorization failure
- [ ] Test covers database error

## 📝 Commit Checklist

- [ ] Code committed with clear message
- [ ] Commit message references task (3.2)
- [ ] No console.logs left in code
- [ ] No commented-out code
- [ ] One logical commit (not multiple)

## 📚 Documentation Checklist

- [ ] Update /system/API_ENDPOINTS.md with endpoint
- [ ] Update /tasks/ with task status
- [ ] If pattern found, add to /sops/

## ✓ Final Verification

- [ ] Run full test suite: `npm test`
- [ ] All tests passing
- [ ] Manual test: Create todo via curl/Postman
- [ ] Verify response matches API_ENDPOINTS.md format
- [ ] Check /system/API_ENDPOINTS.md matches actual behavior

## ✅ APPROVED & READY FOR 3.3

- [ ] Human review complete
- [ ] Approved to proceed
- [ ] Task marked complete
- [ ] Ready to start task 3.3

**Completed:** 2026-06-02 10:45 AM (30 min total)
```

---

## 💡 QUICK START SCRIPT (Bash)

```bash
#!/bin/bash
# setup-agent-folder.sh - Initialize .agent structure

mkdir -p .agent/tasks
mkdir -p .agent/system
mkdir -p .agent/sops

# Create README
cat > .agent/README.md << 'EOF'
# Agent Quick Reference

[Copy from examples above]
EOF

# Create system files (empty templates)
touch .agent/system/DATABASE_SCHEMA.md
touch .agent/system/API_ENDPOINTS.md
touch .agent/system/ARCHITECTURE.md

# Create sops files
touch .agent/sops/COMMON_AI_MISTAKES.md
touch .agent/sops/API_RESPONSE_FORMAT.md
touch .agent/sops/ERROR_HANDLING_STANDARD.md

# Create initial PRD template
cat > .agent/tasks/TEMPLATE_PRD.md << 'EOF'
# [Feature Name] - PRD

## Problem
[What problem does this solve?]

## Solution
[How does it solve it?]

## User Stories
- As a..., I want..., so that...

## Acceptance Criteria
- Criterion 1
- Criterion 2

## Approved By
[ ] Product
[ ] Tech
EOF

echo "✅ .agent folder structure created!"
echo "📋 Next: Fill in README.md, DATABASE_SCHEMA.md, and first PRD"
```

---

**Key Takeaway:** These are templates. Adapt to YOUR project—the structure matters more than exact file names.
