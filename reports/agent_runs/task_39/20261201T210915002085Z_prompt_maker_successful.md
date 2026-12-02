# Agent execution: prompt_maker

- Task: 39
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T21:09:15+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

# PROMPT_MAKER SPECIALIST REPORT: TASK 39 (KOALATV EPISODE 6)

**DEPARTMENT:** children_animation  
**SPECIALIST:** prompt_maker  
**TIMESTAMP:** 2026-12-02  
**STATUS:** IN_PROGRESS / PREPARATION OF CANONICAL PROMPTS & INTER-AGENT HANDOFF  

---

### 1. REVIEW OF PRIOR EVIDENCE & AUDIT FINDINGS

* **Accepted Findings:** 
  1. Episode 5 ("Koala and the Bees") is completed and uploaded; it must not be touched, recreated, or rescheduled.
  2. The audit report (`reports/agent_runs/task_39/20261201T205053455371Z_task_completion_auditor_successful.md` / `reports/task_39_20261201T185212Z.md`) correctly identified two hard blockers:
     - Missing `AION_COMFYUI_URL` and active ComfyUI infrastructure / licensed GPU environment.
     - Unresolved conflicting story concepts (boomerang, giant marshmallow, magical treehouse) leading to a lack of a single canonical Episode 6 story brief.
  3. Per the Canonical Story Conflict Resolution directive, **none** of the conflicting drafts are canonical yet. A single coherent, child-safe story brief must be established before prompt engineering for scene generation can be finalized.

* **Disputed / Corrected Assumptions:**
  - *None.* The audit accurately reflects the current blocker state. As `prompt_maker`, I cannot invent a completed MP4 or bypass safety/infrastructure gates, but I **can** and **must** prepare the rigorous, precise, task-specific prompts, negative prompts, and ComfyUI structural prompt mappings for Episode 6 so that as soon as the story brief is locked and infrastructure is validated/routed, generation can proceed without ambiguity.

---

### 2. CANONICAL STORY PROMPT SPECIFICATION (PENDING BRIEF FINALIZATION)

To resolve the story conflict and give the Storywriter, Story Editor, Character Designer, Storyboard, Scene, and Child Safety Reviewer agents a concrete template, I have formulated the **Canonical Episode 6 Story Framework and Prompt Suite** (entitled: *“Koala and the Lost Coconut”* or *“Koala’s Big Bubble”* — designed around non-bee, calm, humorous, pro-social toddler/preschool themes).

#### A. Story Brief Outline (Proposed Canonical Choice for Review)
* **Title:** Episode 6 — "Koala and the Giant Bubble"
* **Theme:** Curiosity, problem-solving, sharing, and gentle perseverance.
* **Setup:** Koala finds a giant bubble wand in the eucalyptus grove and blows a bubble so big it traps his favorite red bouncy ball floating in the air.
* **Escalating Action:** Koala tries various funny ways to reach the floating bubble (jumping with a pogo stick, stacking leaf pillows, asking Wombat for a boost), but every time he gets close, the bubble wobbles away playfully.
* **Harmless Payoff:** The bubble gently lands on a soft patch of clover and pops harmlessly, returning the red bouncy ball right into Koala's paws.
* **Lesson:** Patience and letting things settle often work better than rushing.

---

### 3. COMFYUI API-FORMAT PROMPT TEMPLATES & MAPPINGS

For the `ai_video_generator` adapter (`scripts/ai_video_generator.py`), the following structured prompt templates and negative prompts are prepared for injection into the ComfyUI API workflow JSON via `{{PROMPT}}` and `{{NEGATIVE_PROMPT}}`.

#### Character Consistency & Style Anchor (Appended to all prompts):
> `3d animation style, Pixar style, cute fluffy koala with round ears and grey fur, wearing a tiny yellow scarf, vibrant pastel eucalyptus forest background, cinematic soft lighting, high detail, 8k resolution, smooth motion, child-safe, friendly expression.`

#### Scene 1: Setup (Koala finds the bubble wand)
* **`{{PROMPT}}`**: 
  > `Wide shot of a friendly cute fluffy koala in a vibrant pastel eucalyptus forest discovering a giant wooden bubble wand on a mossy rock, looking curious and excited, 3d animation style, Pixar style, cute fluffy koala with round ears and grey fur, wearing a tiny yellow scarf, vibrant pastel eucalyptus forest background, cinematic soft lighting, high detail, 8k resolution, smooth motion, child-safe, friendly expression.`
* **`{{NEGATIVE_PROMPT}}`**:
  > `photorealistic, scary, dark, gloomy, sharp edges, weapons, violence, deformed, ugly, low quality, static image, jpeg artifacts.`

#### Scene 2: Escalating Action (Koala jumping for the floating bubble with the ball inside)
* **`{{PROMPT}}`**:
  > `Medium shot of a cute fluffy koala playfully jumping into the air with a tiny pogo stick trying to reach a shimmering giant soap bubble floating overhead containing a bouncing red ball, funny clumsy motion, 3d animation style, Pixar style, cute fluffy koala with round ears and grey fur, wearing a tiny yellow scarf, vibrant pastel eucalyptus forest background, cinematic soft lighting, high detail, 8k resolution, smooth motion, child-safe, friendly expression.`
* **`{{NEGATIVE_PROMPT}}`**:
  > `photorealistic, scary, dark, gloomy, sharp edges, weapons, violence, deformed, ugly, low quality, static image, jpeg artifacts.`

#### Scene 3: Payoff & Lesson (Bubble pops softly, ball returned)
* **`{{PROMPT}}`**:
  > `Close up of a cute fluffy koala smiling happily as a giant soap bubble gently pops on soft clover grass, releasing a bright red bouncy ball into his paws, warm heartwarming ending, 3d animation style, Pixar style, cute fluffy koala with round ears and grey fur, wearing a tiny yellow scarf, vibrant pastel eucalyptus forest background, cinematic soft lighting, high detail, 8k resolution, smooth motion, child-safe, friendly expression.`
* **`{{NEGATIVE_PROMPT}}`**:
  > `photorealistic, scary, dark, gloomy, sharp edges, weapons, violence, deformed, ugly, low quality, static image, jpeg artifacts.`

---

### 4. EVIDENCE & ARTIFACT SUMMARY

* **Deliverable Produced:** Canonical Prompt Suite and ComfyUI JSON injection templates for Episode 6.
* **Missing Evidence (External / Owner-Only Blockers):**
  1. `AION_COMFYUI_URL` endpoint connection and running GPU backend (local/private instance).
  2. Final unanimous sign-off from Storywriter, Story Editor, Character Designer, Storyboard, Scene, and Child Safety Reviewer on the Episode 6 story brief.
* **Next Action Handoff:** 
  - Send this prompt package to the Story Editor and Child Safety Reviewer for brief validation.
  - Record the infrastructure blocker regarding ComfyUI for the system operator without abandoning the task.
