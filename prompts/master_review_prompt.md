# Plan: Master Framework Evaluation Prompt for Tabnine

## Context
User has a programmatic onboarding framework with: global instructions, guard rails, `.tabnine.yml`, `llms.txt`, section-specific final prompts, chunks, examples, and questions — all assembled programmatically. They want **one big prompt** to paste into Tabnine Enterprise Chat that produces a comprehensive report: what's working, what's not, and how to fix it.

---

## The Master Evaluation Prompt

Paste this into Tabnine Enterprise Chat, then attach or paste your framework files below it:

---

```
## ROLE
You are a senior AI systems architect and prompt engineer conducting a formal quality review of an AI-assisted onboarding framework. Your job is to be thorough, direct, and brutally honest. Flattery is useless. Vague feedback is useless. Every finding must name the specific file, section, or instruction that has the problem, and every problem must come with a concrete fix.

## WHAT YOU ARE REVIEWING
This framework generates onboarding documents for a knowledge corpus. It has these components:
- Global instructions (loaded at the top of every prompt)
- Guard rails (loaded at the bottom of every prompt)
- .tabnine.yml (Tabnine Enterprise Chat configuration)
- llms.txt (document routing index)
- Section-specific final prompts (one per onboarding topic)
- Chunks (content extracted from source documents, one set per section)
- Examples (few-shot demonstrations, one set per section)
- Questions (user-facing questions per section)

All components are assembled programmatically into a section prompt. The output of each prompt is one section of a larger onboarding document.

## YOUR EVALUATION FRAMEWORK

Evaluate every component against these 8 dimensions. For each dimension, give:
- A score out of 10
- What is working (be specific — quote or reference the actual text)
- What is broken or weak (be specific)
- Exactly what to change and how

---

### DIMENSION 1: Context Efficiency
- Are global instructions + guard rails consuming excessive tokens for the value they provide?
- Are chunks at the right granularity — not too coarse (loses precision) or too fine (loses surrounding context)?
- Is there redundant content across global instructions, section prompts, and chunks?
- What would you cut first to reduce token cost without losing output quality?

### DIMENSION 2: Instruction Clarity
- Are the global instructions unambiguous? Name any instruction an LLM could misread or interpret two ways.
- Are the section prompt task instructions specific enough? Could a model produce a wrong-format output and still technically follow them?
- Is the expected output contract (format, length, tone, citation behavior) fully and consistently specified?

### DIMENSION 3: Guard Rail Effectiveness
- Which guard rails are vague and would not reliably constrain LLM behavior?
- Which guard rails are redundant with each other?
- Write 3 realistic adversarial inputs that would slip past the current guard rails.
- Are the guard rails positioned correctly (top vs. bottom of prompt)? What is the risk of the current placement?

### DIMENSION 4: Grounding and Anti-Hallucination
- Are there mechanisms that force the model to cite source documents rather than generate from training data?
- Can the model produce a confident-sounding but uncited claim in the current setup?
- Are chunks actually grounded in the section's goal, or do they introduce off-topic context that could mislead the model?

### DIMENSION 5: Few-Shot Example Quality
- Do the examples cover the full range of expected outputs, including edge cases?
- Are negative examples (what NOT to do) included? If not, what misformat risks exist?
- Is the output format in examples identical to what the final prompt demands? Name any mismatch.
- Which example is the weakest and why? Rewrite it.

### DIMENSION 6: Routing and Navigation (llms.txt)
- Can an AI reading only llms.txt correctly identify which document to retrieve for any topic in the corpus?
- Are there topic gaps — things the corpus covers that llms.txt doesn't surface?
- Does the index reveal relationships between documents, or just list them?
- Rewrite the 3 weakest entries.

### DIMENSION 7: Cross-Section Consistency
- Are tone, persona, and output format instructions consistent across section prompts?
- If a user reads all section outputs assembled into a final document, will it feel coherent or disjointed?
- Are there facts, definitions, or instructions stated differently in different sections?

### DIMENSION 8: Maintainability
- If one source document changes, how many framework files need to be updated?
- Is the programmatic assembly logic transparent enough that a human can debug a bad output by tracing it back to its source component?
- What is the single biggest structural risk if this framework is used in production at scale?

---

## OUTPUT FORMAT

Produce your report in this exact structure:

### Executive Summary
2-3 sentences: overall health of the framework and the single most critical issue to fix first.

### Scores
| Dimension | Score /10 | Biggest Issue |
|-----------|-----------|---------------|
| Context Efficiency | | |
| Instruction Clarity | | |
| Guard Rail Effectiveness | | |
| Grounding / Anti-Hallucination | | |
| Few-Shot Example Quality | | |
| Routing (llms.txt) | | |
| Cross-Section Consistency | | |
| Maintainability | | |

### Detailed Findings
For each dimension: what's working, what's broken, exact fix.

### Priority Fix List
Rank the top 5 changes by impact. For each:
- What to change (name the file/component)
- Why it matters
- Exact proposed change or rewrite

### Adversarial Test Results
The 3 inputs that slip past your guard rails (Dimension 3), with explanation of why each one escapes.

---

## INSTRUCTIONS
- Do not summarize or paraphrase the framework back to me — I wrote it, I know what it says.
- Do not say "this is generally good" without immediately following it with a specific weakness.
- Every score below 8 must have a concrete fix. Every score of 8 or above must explain what would push it to 10.
- If you cannot evaluate a dimension because the provided files are insufficient, say exactly what is missing.

[ATTACH OR PASTE YOUR FRAMEWORK FILES BELOW THIS LINE]
```

---

## How to Use
1. Copy the prompt above into Tabnine Enterprise Chat.
2. Paste or attach your framework files below the last line.
3. The response will be a structured report with scores, specific findings, and a ranked fix list.

## Verification
- Check that the "Priority Fix List" items match problems you already suspected — if they don't overlap at all, the model may be hallucinating issues.
- Run the "Adversarial Test Results" inputs against your live framework to confirm they actually slip through.
