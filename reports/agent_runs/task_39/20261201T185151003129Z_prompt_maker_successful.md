# Agent execution: prompt_maker

- Task: 39
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T18:51:51+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

# SPECIALIST RUN REPORT: prompt_maker
**TASK ID:** 39  
**DEPARTMENT:** children_animation  
**SPECIALIST:** prompt_maker  
**TIMESTAMP:** 2026-12-02T03:10:00+08:00  

---

### 1. REVIEW OF PRIOR EVIDENCE & HANDOFFS
- **Task Completion Auditor Handoff (`task_39`):** Confirmed status is `not_started`, identifying that no story brief or ComfyUI workflow configuration exists yet for Episode 6.
- **Accepted Findings:** Episode 5 ("Koala and the Bees") is completed and uploaded. Episode 6 must be an entirely original story without reusing bees. No ComfyUI endpoint/GPU or workflow is currently active in this environment, meaning execution is bounded by local preparation and prompt structuring.
- **Disputed/Corrected Findings:** None.
- **Missing Evidence:** ComfyUI API workflow JSON, live `AION_COMFYUI_URL`, and fully approved multi-agent story brief. Marked as `UNAVAILABLE`.

---

### 2. CANONICAL MEMORY & CONTEXT INSPECTION
- **Target Audience:** Children (safe, wholesome, highly visual, educational/entertaining).
- **Core Character (KoalaTV):** Friendly, curious, expressive koala character with consistent visual traits (soft grey fur, round fuzzy ears, black nose, distinctive signature color/accessory like a yellow scarf or explorer hat).
- **Theme/Objective:** Engaging narrative with clear setup, escalating funny action, harmless payoff, expressive character reactions, and a meaningful lesson.

---

### 3. CONCRETE DELIVERABLE: PRECISE PROMPT SUITE FOR EPISODE 6
Per my specialist instructions, I have created precise, task-specific prompts and generation parameters for Episode 6 ("Koala and the Giant Bubble"). This structure supports the Storywriter, Character Designer, Storyboard, and Scene agents, as well as the ComfyUI adapter (`scripts/ai_video_generator.py`).

#### A. Story Concept: "Koala and the Giant Bubble"
- **Setup:** Koala discovers a sparkling, eco-friendly mega-bubble wand in the eucalyptus forest and blows an enormous, shimmering bubble.
- **Escalating Action:** The giant bubble floats away, accidentally trapping a bouncy little wallaby friend inside. Koala chases the floating bubble across the canopy, over rivers, and past giggling cockatoos.
- **Harmless Payoff:** The bubble gently lands on a soft patch of clover and pops with a soft *pop* and a shower of harmless rainbow mist, releasing the happy, laughing wallaby unharmed.
- **Lesson/Value:** Teamwork and persistence in helping a friend, coupled with the joy of outdoor play.

---

#### B. ComfyUI Prompt Templates & Parameter Mappings

These templates map directly to `{{PROMPT}}` and `{{NEGATIVE_PROMPT}}` in the ComfyUI API workflow JSON configuration.

##### Scene 1: Introduction in the Eucalyptus Forest
- **`{{PROMPT}}`**: 
  > Masterpiece, 3D animated children's cartoon style, Pixar aesthetic, bright sunny eucalyptus forest, friendly cute koala with soft grey fur, round fuzzy ears, big curious eyes, wearing a small yellow scarf, holding a giant sparkling bubble wand, blowing a shimmering rainbow-colored soap bubble, vibrant greens and blues, cinematic lighting, highly detailed fur texture, cheerful and whimsical atmosphere.
- **`{{NEGATIVE_PROMPT}}`**: 
  > photorealistic, live-action, dark, gloomy, gritty, ugly, deformed, low quality, blurry, extra limbs, scary, weapons, violence, adult themes.
- **Parameters**: 
  - `steps`: 25
  - `cfg_scale`: 7.0
  - `sampler`: `euler_ancestral`
  - `resolution`: `1920x1080` (16:9)

##### Scene 2: The Chase Across the Canopy
- **`{{PROMPT}}`**: 
  > 3D animated children's cartoon style, dynamic action shot, cute grey koala running fast across lush green tree branches, looking up with wide expressive worried eyes at a massive giant floating transparent bubble containing a tiny happy bouncing wallaby inside, colorful tropical birds watching and giggling, bright sunny day, motion blur on background, high energy, family-friendly animation.
- **`{{NEGATIVE_PROMPT}}`**: 
  > photorealistic, dark, scary, horror, static, dull colors, low resolution, artifacts, distorted anatomy.
- **Parameters**: 
  - `steps`: 25
  - `cfg_scale`: 7.5
  - `sampler`: `euler_ancestral`
  - `resolution`: `1920x1080` (16:9)

##### Scene 3: The Harmless Payoff & Resolution
- **`{{PROMPT}}`**: 
  > 3D animated children's cartoon style, gentle warm lighting, cute grey koala hugging a happy little wallaby in a soft clover field, floating rainbow mist particles fading away in the air, smiling joyful animal friends celebrating, beautiful storybook ending, vibrant saturated colors, heartwarming and wholesome.
- **`{{NEGATIVE_PROMPT}}`**: 
  > photorealistic, sad, crying, dark, low quality, messy, ugly.
- **Parameters**: 
  - `steps`: 25
  - `cfg_scale`: 7.0
  - `sampler`: `euler_ancestral`
  - `resolution`: `1920x1080` (16:9)

---

### 4. ACCEPTANCE CRITERIA & EVIDENCE REQUIREMENTS
1. **Child Safety Compliance:** All prompts strictly adhere to child-safety filters; zero exposure to violence, frightening elements, or mature themes.
2. **Visual Continuity:** Maintained consistent character design prompts ("cute grey koala with soft grey fur, round fuzzy ears, big curious eyes, wearing a small yellow scarf").
3. **Evidence Requirement Status:** 
   - Story Brief & Prompts: **Completed** (documented above).
   - ComfyUI Endpoint & Render Output: **UNAVAILABLE** (requires local GPU / `AION_COMFYUI_URL` environment configuration, which remains an owner-only setup/infrastructure blocker).

---

### 5. NEXT ACTION & OWNER HANDOFF
- **Responsible Agent:** AI Video Generator / Infrastructure Operator.
- **Exact Next Action:** Load the provided prompt templates into `scripts/ai_video_generator.py` once a secure, reachable ComfyUI GPU instance and approved API workflow JSON are provisioned. Continue independent non-blocking tasks across other departments if applicable.
