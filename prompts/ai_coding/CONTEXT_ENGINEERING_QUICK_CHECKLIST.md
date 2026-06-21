# Context Engineering - Quick Reference Checklist
## One-Page Action Guide for Large File Systems

---

## ✅ PRE-PROJECT SETUP (Do Once)

- [ ] Create `.agent/` folder structure:
  ```
  .agent/
  ├── README.md (index & quick ref)
  ├── /tasks/ (PRDs, plans)
  ├── /system/ (schemas, APIs)
  └── /sops/ (procedures, fixes)
  ```

- [ ] Configure MCPs:
  ```
  Keep: ref.tools, exa.ai, GitHub, framework-specific
  Remove: Unused tools taking up tokens
  ```

- [ ] Create templates:
  ```
  - PRD_TEMPLATE.md
  - TASK_DECOMPOSITION.md
  - EXECUTION_CHECKLIST.md
  ```

- [ ] Set up .gitignore for agent folder updates

---

## 🎯 FOR EACH NEW FEATURE/TASK

### PHASE 1: SPECIFICATION (Temperature 1.0 - Creative)
**Time: 30-60 min | Effort: Detailed writing**

- [ ] Write Project Constitution (governance, standards)
- [ ] Draft PRD with:
  - [ ] Problem statement
  - [ ] User stories (As a... I want... So that...)
  - [ ] Acceptance criteria
  - [ ] **Clarifying questions for AI to answer**
  - [ ] Constraints & assumptions

- [ ] Have AI elaborate on PRD:
  ```prompt
  Review this PRD, ask clarifying questions, 
  identify gaps, suggest improvements
  ```

- [ ] Refine based on feedback
- [ ] Get stakeholder approval before proceeding

### PHASE 2: PLANNING (Temperature 1.0, then 0.0)
**Time: 45-90 min | Effort: High structure**

- [ ] Create Technical Spec:
  - [ ] Tech stack
  - [ ] Database schema
  - [ ] API endpoints
  - [ ] Integration points

- [ ] Decompose into atomic tasks:
  - [ ] Break feature into 50+ micro-tasks
  - [ ] Order sequentially
  - [ ] Make each obviously completable in 15-30 min
  - [ ] Include test for each task

- [ ] Review task list:
  ```prompt
  Review these 150 tasks, identify dependencies,
  suggest reordering, catch anything impossible
  ```

- [ ] Approval gate: **Human reviews task list before coding**

### PHASE 3: EXECUTION (Temperature 0.0 - Deterministic)
**Time: Varies | Effort: Structured, gated**

For each atomic task:
- [ ] Task context ready
- [ ] AI codes + tests locally
- [ ] All tests pass
- [ ] Code committed
- [ ] **Human approval before next task** (optional for simple ones)

Monitoring during execution:
- [ ] Check for hallucinations
- [ ] Verify reasoning makes sense
- [ ] Watch token consumption
- [ ] Monitor quality degradation

---

## 🔧 CONTEXT OPTIMIZATION TACTICS

### Emergency Context Save (Losing tokens fast?)

**Option 1: Sub-Agent Research**
```
@explore "Find all [topic] details"
# Returns summary, not full docs
```

**Option 2: Compact History**
```
/compact "Summarize discussion, keep decisions"
# Loses detail but frees tokens
```

**Option 3: External Reference**
```
Store in .agent/
Agent consults when needed
Not loaded by default
```

**Option 4: MCP Instead of Manual**
```
Use ref.tools instead of pasting docs
Use exa.ai instead of manual search
Use GitHub MCP instead of pasting issues
```

### Long-Running Projects

- [ ] Update .agent/system/ weekly with changes
- [ ] Review .agent/sops/ for patterns to automate
- [ ] Move frequently-used info to .agent/README
- [ ] Run `/compact` when context gets 70%+ full
- [ ] Archive completed .agent/tasks/ to separate file

---

## 🚨 QUALITY GATES (Where to Require Human Approval)

```
Critical (Always require):
├─ Spec approval (before coding)
├─ Architecture approval (before large builds)
├─ Security-related code
├─ Database migrations
└─ Production deployments

Important (Usually require):
├─ New features start
├─ Bug fixes to core logic
├─ API changes
└─ Third-party integrations

Nice-to-have (Optional):
├─ UI tweaks
├─ Code formatting
├─ Comment improvements
└─ Documentation updates
```

---

## 📊 BEFORE/AFTER COMPARISON

### Vibe Coding (Before)
```
❌ "Build me a todo app"
❌ Agent guesses what you want
❌ Builds for 10 minutes, breaks
❌ Takes 4-5 iterations to get right
❌ You don't understand the code
❌ Context window fills in 1 hour
❌ 50% hallucination rate
```

### Spec-Driven Development (After)
```
✅ Detailed PRD with requirements
✅ AI asks clarifying questions
✅ Builds in 25 tiny verified tasks
✅ Gets it right in 1-2 iterations
✅ You understand every decision
✅ Context window lasts 3+ hours
✅ 2% hallucination rate
```

---

## 🎯 WHEN TO USE WHICH MODEL

| Situation | Model | Why |
|-----------|-------|-----|
| "Change button color" | Haiku | Cheap, fast, good enough |
| "Add form validation" | Sonnet | Balanced quality/cost |
| "Redesign auth system" | Opus | Complex logic needs best |
| "Fix obscure bug" | Opus | Deep reasoning needed |
| "Debug full day" | o3 | The Oracle for hard problems |

---

## 💡 SEVEN SIMPLE RULES

1. **Specify before coding** — Vague specs = vague code
2. **Decompose ruthlessly** — 100+ tasks beats 10 huge ones
3. **Validate continuously** — Test after EACH task
4. **Use MCPs for facts** — Not for guessing
5. **Sub-agents for research** — Protects main context
6. **Document in .agent/** — Single source of truth
7. **Gate crucial decisions** — Humans approve spec + arch

---

## 🔴 RED FLAGS (Stop & Reassess)

- [ ] Context window at 70%+ (use `/compact`)
- [ ] Same error repeating 3+ times (context degradation)
- [ ] Agent says "done" but you're skeptical (validate output)
- [ ] Hallucinations appearing (add more MCPs, reduce temp)
- [ ] Tasks taking 10x expected time (spec wasn't clear)
- [ ] .agent/ folder not updated in a week (getting stale)
- [ ] Using 20+ MCPs (remove unused ones)

---

## 🟢 GREEN FLAGS (You're doing it right)

- ✅ Task list created before coding
- ✅ Human approval gates in place
- ✅ .agent/ folder current and organized
- ✅ Context window at 40% utilization
- ✅ Most features work first try
- ✅ Agent can explain its reasoning
- ✅ Tests pass consistently
- ✅ Hallucinations are rare (< 5%)

---

## ⏱️ TIME ESTIMATES

| Activity | First Time | Routine |
|----------|-----------|---------|
| PRD writing | 60 min | 30 min |
| Task decomposition | 90 min | 45 min |
| Spec review | 45 min | 20 min |
| Execution (per feature) | Varies | Varies |
| .agent/ updates | 30 min/week | 15 min/week |

---

## 📝 TEMPLATE: MINIMAL VIABLE PRD

```markdown
# [Feature Name] - PRD

## Problem
[What user problem does this solve?]

## Solution
[How does this solve it?]

## User Stories
- As a [user], I want to [action] so that [outcome]
- As a [user], I want to [action] so that [outcome]

## Acceptance Criteria
- Criterion 1
- Criterion 2
- Criterion 3

## Technical Constraints
- Must use [tech]
- Must not [constraint]
- Performance: [metric]

## Questions for AI
- Should we use [option A] or [option B]?
- What about [edge case]?
- Any security concerns with [approach]?

## Approved By
[ ] Product Lead
[ ] Tech Lead
```

---

## 📱 ONE-MINUTE SPEED RUN

**First feature ever?**
1. Write 20-line PRD ✍️
2. Have AI create 50-task list 🤖
3. Review + approve ✅
4. Execute tasks 1-by-1 with `/verify` 🔍
5. Celebrate 🎉

**Experienced with workflow?**
1. PRD template in .agent/ 📋
2. AI decomposes automatically 🚀
3. Gate critical phases only 🚪
4. Execute with sub-agents 👥
5. Update .agent/ docs 📚

---

## 🆘 TROUBLESHOOTING

**"Token window filling too fast"**
- Remove unused MCPs
- Use sub-agents for research
- Compact history
- Store in .agent/ instead of chat

**"AI keeps making same mistake"**
- Add to .agent/sops/ with fix
- Reference in prompt explicitly
- Set temperature to 0
- Use explicit validation gates

**"Features take 5+ iterations"**
- Specification wasn't clear enough
- Task decomposition was too coarse
- Add acceptance tests to each task
- Include examples in spec

**"Context degrading over time"**
- Context window > 70% = danger zone
- Compact immediately
- Archive old conversation parts
- Update .agent/system/ with current state

**"AI says it's done but it's not"**
- Don't trust "done" without tests passing
- Add mandatory test gate
- Use property-based testing
- Implement health monitoring

---

## 🎓 YOUR FIRST PROJECT CHECKLIST

- [ ] Day 1: Set up .agent/ folder
- [ ] Day 2: Write PRD template
- [ ] Day 3: Start feature with new process
- [ ] Day 4-7: Execute tasks, refine workflow
- [ ] Week 2: Apply to second feature
- [ ] Week 3: Optimize MCPs, update docs
- [ ] Week 4: Train team on process

---

**GOLDEN RULE:** Better to over-specify and under-execute than to under-specify and waste iterations.

**Remember:** The system should feel like *working with a smart junior engineer*, not gambling on AI output.
