# Context Engineering & Large File System Best Practices
## Extracted from AI_CODING Workspace Analysis

**Last Updated:** 2026-06-02  
**Based on:** 63 YouTube video summaries covering AI agents, Claude Code, LLMs, and prompt engineering

---

## 🎯 CORE PRINCIPLES FOR CONTEXT SUCCESS

### 1. **Shift from Stateless to Stateful Intelligence**
- Move away from treating each prompt as independent
- Build context preservation as a core architectural component
- Maintain conversation history strategically to preserve critical project details
- **Why:** Stateless services lose context quickly; stateful systems remember what matters

### 2. **Bound Uncertainty with Deterministic Bridges**
- Set temperature to zero for consistent, reproducible outputs
- Use precise inputs rather than vague descriptions
- Create structured workflows instead of freeform prompting
- **Why:** LLMs operate on probabilistic cores, so deterministic bridges prevent hallucinations

### 3. **Embrace Progressive Disclosure**
- Don't dump everything into the context at once
- Load full documentation only when specific features are triggered
- Use metadata initially, expand only as needed
- **Why:** Massive file systems become token-inefficient when fully loaded

---

## 💾 CONTEXT WINDOW OPTIMIZATION STRATEGIES

### Strategy #1: Use MCPs (Model Context Protocol) Servers
**Best Tool:** ref.tools + exa.ai combo saves ~97% of context

**How it works:**
- **ref.tools:** Indexes public and private documentation for precise retrieval
- **exa.ai:** High-quality, coding-specific web searches
- **Result:** Agents access current information without bloating token window

**Implementation:**
```
- Install MCP servers (ref.tools, exa.ai)
- Configure in Claude Code, Cursor, or Codex
- Call via Plan Mode to research with minimal tokens
- Return only relevant summaries to main conversation
```

### Strategy #2: Sub-Agents Architecture
**Key Benefit:** Protects main context window from compacting

**How to implement:**
- Use specialized sub-agents (Bash, Explore, Planning agents)
- Run complex tasks in background (Ctrl+B in Claude Code)
- Each agent maintains its own context window
- Only summary returns to main thread
- **Critical:** Prevents "compacting" where LLM forgets early project details

**Workflow:**
```
Main Agent (clean, focused)
├── Research Sub-Agent (isolated token usage)
├── Code Review Sub-Agent (specialized focus)
└── Debug Sub-Agent (deep analysis)
```

### Strategy #3: The .agent Folder System
**Structure:**
```
.agent/
├── README.md (index and quick reference)
├── /tasks/ (PRDs, implementation plans)
├── /system/ (database schemas, API structures, architecture)
└── /sops/ (Standard Operating Procedures, recurring processes)
```

**How it works:**
1. Stores codebase snapshot in organized markdown
2. Agent consults this before planning
3. Eliminates need to read entire codebase
4. Enables "one-shot" feature implementation
5. Regular updates via `/update doc` commands

**Result:** One-shot implementations with minimal errors

### Strategy #4: Smart MCP Usage
**Don't:** Load all available MCPs (creates noise)
**Do:** Use only essential, specialized MCPs

**Recommended MCPs:**
- **Documentation:** ref.tools (live API docs)
- **Version Control:** GitHub MCP (issue management, PRs)
- **Cloud:** AWS/Vercel MCPs (infrastructure context)
- **Testing:** Sentry MCP (runtime errors, debugging)
- **UI:** Figma, Svelte MCPs (accurate design references)

**Golden Rule:** Each unused MCP consumes tokens; remove liberally

---

## 📋 SPEC-DRIVEN DEVELOPMENT (Replaces Vibe Coding)

### The 4-Phase Pipeline

#### Phase 1: Project Constitution
**Purpose:** Establish governance principles
**Output:** Core values and constraints document
- Code quality standards
- UX/Design standards
- Performance requirements
- Security guidelines

#### Phase 2: Functional Specification (PRD)
**Purpose:** Define WHAT and WHY
**Technique:** EARS (Easy Approach to Requirement Syntax)
**Structure:**
```
User Story Format:
- As a [user type]
- I want to [action]
- So that [outcome]
```
**Critical Requirement:** PRD must include clarifying questions
- Forces AI to ask before assuming
- Ensures full context before coding
- Prevents misalignment errors

#### Phase 3: Technical Specification
**Purpose:** Define HOW and architecture
**Contains:**
- Tech stack decisions
- Database schemas
- API structures
- Integration points
- Dependencies

#### Phase 4: Task Decomposition
**Purpose:** Break into atomic, verifiable steps
**Key Principle:** Make tasks so small they're obviously completable

**Example:**
```
Instead of: "Build user authentication"
Create:
  - Phase 1: Database schema (users table)
  - Phase 2: Registration endpoint
  - Phase 3: Login validation
  - Phase 4: JWT token generation
  - Phase 5: Auth middleware
  - Phase 6: Logout functionality
  - Phase 7: Password reset flow
  - Phase 8: Session management
```

**Result of granularity:** Complex apps break into 150-200 tiny tasks
- Agent can't skip steps
- Each task is testable
- Human can audit plan before execution
- Massive reduction in debugging later

---

## 🔄 EXECUTION PATTERNS FOR LARGE FILE SYSTEMS

### Pattern #1: The 3-File PRD System

**File 1: PRD.md**
```markdown
# Product Requirements Document
## Overview
## User Stories
## Acceptance Criteria
## Questions & Clarifications
```

**File 2: Task_Generation.md**
```markdown
# Implementation Tasks (Hierarchical)
## Phase 1
  ### Subtask 1.1
  ### Subtask 1.2
## Phase 2
  ### Subtask 2.1
  ...
```

**File 3: Process_Execution.md**
```markdown
# Code > Test > Commit Loop
## Current Subtask: 1.1
- [ ] Code implementation
- [ ] Unit tests written
- [ ] All tests passing
- [ ] Code committed
- [ ] Ready for 1.2
```

**Workflow:**
1. PRD → Ask clarifying questions
2. Task generation → Create hierarchical breakdown
3. Execution → Code/test/commit for each atomic task
4. **Human approval required between phases**

### Pattern #2: Capability-Based Routing
**Principle:** Different tasks need different models

**Routing Strategy:**
```
Simple tasks (UI tweaks, formatting)      → Haiku (fastest, cheap)
Standard implementation (features)         → Sonnet (balanced)
Complex logic (algorithms, architecture)   → Opus (slowest, smartest)
Deep reasoning (major refactors)          → o3 (The Oracle)
```

**Benefit:** Significant cost savings + appropriate performance for each task

### Pattern #3: Continuous Context Validation
**Don't:** Validate only at the start
**Do:** Validate throughout the conversation

**Where to validate:**
1. After specification phase
2. Before implementation begins
3. After each atomic task
4. Before major architectural decisions
5. When state changes significantly

**What to validate:**
- Requirements still being met
- No hallucinations introduced
- Context hasn't degraded
- Quality is consistent

---

## 🛠️ PRACTICAL CONTEXT ENGINEERING TECHNIQUES

### Technique #1: The Skill-Based Architecture
**Instead of:** Building domain-specific agents for each domain
**Do:** Build one agent with reusable "skills"

**What are skills?**
- Organized collections of files/folders
- Package procedural knowledge as tools
- Self-documenting (markdown + scripts)
- Can be modified by the agent itself

**Structure:**
```
skills/
├── finance_processing/
│   ├── README.md (how to use)
│   ├── templates/ (standard forms)
│   └── scripts/ (automation)
├── api_integration/
│   ├── README.md
│   ├── endpoints/ (documented endpoints)
│   └── examples/ (usage examples)
└── debugging/
    ├── README.md
    ├── procedures/ (debugging steps)
    └── tools/ (diagnostic scripts)
```

**Advantage:** Much smaller per-agent context than duplicating logic

### Technique #2: Health Monitoring & Failure Detection
**In Traditional Software:** Servers are "up" or "down"
**In AI:** Health exists in shades of gray

**What to monitor:**
- Hallucinations (detecting wrong information)
- Reasoning drift (logic degrading over time)
- Degraded intelligence (answers becoming worse)
- Subtle failures (agent thinks it succeeded but didn't)

**Implementation:**
- Monitor reasoning traces, not just outputs
- Log LLM reasoning for audit trails
- Flag anomalies in token consumption
- Track output quality metrics

### Technique #3: Gated Workflow Enforcement
**Concept:** Agent cannot proceed until current phase is verified

**Implementation:**
```
Phase 1: Planning
├─ Agent creates plan
├─ Human reviews
└─ Approval REQUIRED before Phase 2

Phase 2: Implementation
├─ Agent implements
├─ Tests run
├─ Human approves
└─ Approval REQUIRED before Phase 3

Phase 3: Review & Polish
├─ QA checks
├─ Code review
└─ Final approval
```

**Trade-off:** Slower execution, but higher quality code

---

## 🚀 QUICK WINS FOR IMMEDIATE IMPROVEMENT

### Quick Win #1: Clean Your MCP Ecosystem
**Time:** 5 minutes  
**Impact:** 10-15% context savings

```bash
# Audit current MCPs
# Remove any unused tools
# Keep only: ref.tools, exa.ai, GitHub, relevant framework MCPs
```

### Quick Win #2: Create .agent/README.md
**Time:** 30 minutes  
**Impact:** 20% fewer errors on subsequent tasks

```markdown
# Agent Quick Reference

## System Architecture
[Brief overview with links to /system docs]

## Key Database Tables
[Table names and primary purposes]

## API Endpoints
[Most used endpoints]

## Common Tasks
[SOPs for recurring work]
```

### Quick Win #3: Break One Large Feature into 20+ Tasks
**Time:** 1 hour  
**Impact:** 50% fewer iterations needed

- Don't create "Add auth" task
- Create: Users table → Registration → Login → JWT → Middleware → etc.

### Quick Win #4: Set Temperature to Zero for Implementation
**Time:** 1 minute  
**Impact:** 30% less hallucination

```
Prompting phase: temperature 1.0 (creative)
Implementation phase: temperature 0.0 (deterministic)
Review phase: temperature 0.0 (strict)
```

### Quick Win #5: Use Sub-Agents for Research
**Time:** 5 minutes setup  
**Impact:** 40% context window protection

```
@explore "Find all Tailwind v4 breaking changes"
# Returns concise summary, not 50KB of docs
```

---

## ⚠️ COMMON MISTAKES TO AVOID

### Mistake #1: Dumping Entire Codebase
❌ "Here's my entire codebase, build X"
✅ "Here's the relevant schema and one example file, build X"

### Mistake #2: Vague Specifications
❌ "Add authentication"
✅ "Add JWT-based auth with: registration, login, refresh, logout, session expiry at 1 hour"

### Mistake #3: Not Using .agent Folder
❌ Agent re-reads codebase for every task
✅ Agent consults .agent/README for context, reads specific files only

### Mistake #4: Loading All MCPs
❌ 20 MCPs loaded, 15 unused
✅ 3-5 essential MCPs configured

### Mistake #5: Skipping Task Decomposition
❌ "Build entire feature in one go"
✅ "Build feature in 25 atomic tasks"

### Mistake #6: No Context Validation
❌ "Agent said it's done, assume it is"
✅ "Verify each task with tests/manual review"

### Mistake #7: Treating All Tasks Equally
❌ Using Opus for "change button color"
✅ Route to Haiku for simple, Opus for complex

---

## 📊 CONTEXT EFFICIENCY METRICS

**Measure your success with:**

| Metric | Current | Target | Impact |
|--------|---------|--------|--------|
| Avg tokens per task | 150k | 50k | Context window lasts 3x longer |
| Task success rate | 60% | 90%+ | Fewer iterations needed |
| Avg iterations per feature | 4-5 | 1-2 | 50% faster delivery |
| Time to produce code | 30 min | 10 min | 3x productivity |
| Hallucination rate | 20% | 2% | Much higher reliability |
| Context window used | 85% | 40% | Room for larger projects |

---

## 🎓 IMPLEMENTATION ROADMAP

### Week 1: Foundation
- [ ] Set up .agent folder with README
- [ ] Document your system architecture
- [ ] Configure essential MCPs (ref.tools, GitHub)
- [ ] Write one detailed spec as example

### Week 2: Workflow Integration
- [ ] Create PRD template
- [ ] Create task decomposition template
- [ ] Train on one small feature with new process
- [ ] Document learnings in .agent/sops

### Week 3: Scaling
- [ ] Apply to medium feature
- [ ] Refine .agent documentation based on feedback
- [ ] Set up quality gates
- [ ] Implement temperature-based routing

### Week 4: Optimization
- [ ] Audit MCP usage, remove unused
- [ ] Measure context efficiency gains
- [ ] Create reusable skills for common patterns
- [ ] Document your custom workflow

---

## 🔗 KEY RELATIONSHIPS BETWEEN PRACTICES

```
Context Efficiency = 
  (Task Decomposition × Spec Quality × MCP Optimization) / 
  (Context Bloat × Hallucinations × Iterations)
```

**To maximize:**
1. **Decompose ruthlessly** (100+ tasks for large features)
2. **Specify thoroughly** (EARS format, clarifying questions)
3. **Use MCPs strategically** (ref.tools + specialized ones only)
4. **Validate continuously** (tests + human review gates)
5. **Document systemically** (.agent folder as single source of truth)
6. **Monitor health** (catch degradation early)
7. **Route smartly** (right model for right task)

---

## 📚 RESOURCES FOR DEEPER LEARNING

From the workspace, recommended videos to watch:

1. **Context Optimization:**
   - "Two MCPs That Save 97% of Your Context Window"
   - ".agent folder is making claude code 10x better"

2. **Specification & Planning:**
   - "Full Tutorial: A Proven 3-File System to Vibe Code"
   - "Spec-Driven Development: Agentic Coding at FAANG Scale"
   - "Kilo Code + Spec-Kit: This NEW Github Tool"

3. **Agent Architecture:**
   - "Stop Using Claude Code Like This (Use Sub-Agents)"
   - "Don't Build Agents, Build Skills Instead – Anthropic"
   - "I've Built Over 100 AI Agents: 6 Core Principles"

4. **Practical Implementation:**
   - "Claude Code Masterclass: From Beginner to Expert"
   - "This Just Fixed 90% of AI Coding Errors"
   - "How to make vibe coding not suck"

---

## 🎯 THE ESSENCE IN ONE PARAGRAPH

**Context engineering success** comes from three things: (1) **strategic specification** using the PRD→Tasks→Execution pipeline so AI never guesses, (2) **efficient context distribution** through .agent folders, sub-agents, and MCPs so you never waste tokens on information already processed, and (3) **continuous validation** with tests, gates, and monitoring so you catch degradation early. The combination prevents both the chaos of vibe coding and the overhead of over-specified systems.

---

**Remember:** The goal isn't a perfect system—it's a system that fails *informatively and catches it early* rather than shipping broken code silently.
