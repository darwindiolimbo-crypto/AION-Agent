# Agent execution: scene_producer

- Task: 39
- Status: SUCCESSFUL
- Timestamp: 2026-12-01T18:51:57+00:00
- Provider: gemini
- Model: gemini-3.5-flash-lite
- Repair attempt: 0
- Reason: Output saved; subsequent specialists receive this as a handoff.

## Agent output

### SCENE PRODUCER REPORT — TASK ID: 39 (KOALATV EPISODE 6)
**DEPARTMENT:** children_animation  
**SPECIALIST:** scene_producer  
**TIMESTAMP:** 2026-12-02  

---

### 1. REVIEW OF PRIOR EVIDENCE & HANDOFFS
- **Task Completion Auditor Report:** Confirms that Task #39 has no story brief or ComfyUI workflow configuration generated yet. Status is marked as *not_started* for the overall generation pipeline, though Episode 5 ("Koala and the Bees") is successfully uploaded and locked.
- **Accepted Findings:** Episode 6 must be an entirely original, child-safe story completely distinct from bees or previous episodes, adhering to strict visual continuity (Koala character design, color palette, eucalyptus tree settings) and structured for a 16:9 1920x1080 video output with accompanying 1280x720 thumbnail and captions.
- **Gaps / Missing Evidence:** A finalized scene-by-scene script, visual prompt breakdown, background/prop definitions, character action timing, and ComfyUI prompt/negative-prompt templates mapped to Episode 6 scenes.

---

### 2. EPISODE 6 CONCEPT & STORY OVERVIEW
*Working Title:* **"Koala and the Missing Eucalyptus Whistle"**  
*Target Audience:* Children aged 3–7  
*Core Theme:* Problem-solving, honesty, sharing, and musical exploration.  
*Plot Outline:*
- **Setup:** Koala finds a hollow eucalyptus twig that makes a funny whistling sound when the wind blows. He loves playing his new "wind whistle" in the canopy.
- **Escalating Action:** Other forest animals (a curious possum, a cheerful wombat) want to try the whistle. Koala tries to hide it playfully, but it accidentally rolls down the tree branch and gets stuck inside a large, hollow log belonging to a sleepy (but friendly) owl.
- **Harmless Payoff:** Koala and his friends work together, gently tickling the log or singing a rhythmic tune until the owl wakes up, laughs, and politely returns the whistle, explaining he thought it was just a musical bug.
- **Lesson / Resolution:** Koala realizes sharing the joy of music with friends is much more fun than keeping things to himself. They form a little canopy band using leaves and twigs.

---

### 3. SCENE-BY-SCENE VISUAL PROMPTS & ANIMATION INSTRUCTIONS

#### **Scene 1: Introduction to the Whistle**
- **Background (BG):** Sunny Australian eucalyptus forest canopy, vibrant green gum leaves, soft golden hour lighting filtering through branches, bright blue sky in the background.
- **Props:** A light-brown hollow eucalyptus twig with small carved holes (the whistle).
- **Character Action:** Koala sits comfortably on a sturdy branch, holding the twig up to his mouth with wide, sparkling eyes and a cheerful open-mouthed smile. He gently blows into it as musical notes/wind swirls float out.
- **Animation Instructions (ComfyUI / Video Gen):** 
  - *Motion:* Gentle swaying of eucalyptus leaves in the breeze; Koala’s head tilting side-to-side; subtle blinking and joyful expression change.
  - *Prompt Template:* `{{PROMPT}} = A cute animated koala sitting on a gum tree branch playing a small wooden whistle, vibrant colors, children's animated series style, smooth 24fps motion, sunny day, eucalyptus leaves swaying, 4k, masterwork.`
  - *Negative Prompt:* `{{NEGATIVE_PROMPT}} = blurry, photorealistic, deformed, scary, dark, static image, motionless.`

#### **Scene 2: Friends Arrive & The Accidental Drop**
- **Background (BG):** Same eucalyptus canopy, slightly wider angle showing neighboring branches.
- **Props:** The eucalyptus whistle, a friendly grey possum peeking from behind a leaf.
- **Character Action:** Possum reaches out a paw asking to see the whistle. Koala giggles, pulls it back playfully, wobbles on the branch, and drops the whistle. The whistle tumbles downward through the leaves with a zig-zag motion.
- **Animation Instructions:**
  - *Motion:* Dynamic vertical drop of the wooden whistle; Koala's arms flailing in comedic surprise with wide oval eyes; Possum blinking in shock.
  - *Prompt Template:* `{{PROMPT}} = Animated koala looking shocked as a small wooden whistle falls from a tree branch, dynamic action, children's cartoon style, expressive reactions, bright colors.`
  - *Negative Prompt:* `{{NEGATIVE_PROMPT}} = photorealistic, dark shadows, muted colors, static.`

#### **Scene 3: The Hollow Log & The Sleepy Owl**
- **Background (BG):** Lower down the tree trunk where a large, cozy hollow log sits. Soft moss on the bark.
- **Props:** The hollow log, a big fluffy brown owl with sleepy half-closed eyes.
- **Character Action:** Koala and Possum cautiously approach the log. The whistle is visible inside. The owl blinks sleepily, feathers puffing out in a gentle yawn.
- **Animation Instructions:**
  - *Motion:* Owl slowly blinking and puffing feathers; Koala peeking in timidly with hands clasped together; gentle, warm lighting.
  - *Prompt Template:* `{{PROMPT}} = Cute animated koala and possum looking into a hollow tree log at a sleepy fluffy owl, warm forest lighting, children's animation style, charming and friendly.`
  - *Negative Prompt:* `{{NEGATIVE_PROMPT}} = scary owl, dark horror theme, low resolution, static.`

#### **Scene 4: Musical Resolution & Canopy Band**
- **Background (BG):** Wide shot of the eucalyptus forest canopy at golden hour, multiple animals gathered.
- **Props:** Eucalyptus whistle, leaf-drums, twig-shakers.
- **Character Action:** The owl smiling and wings-up, returning the whistle. Koala shares it with the possum. All animals sway and play musical instruments together happily.
- **Animation Instructions:**
  - *Motion:* Rhythmic swaying of all characters; musical notes floating in the air; fade to soft warm lighting as the scene closes.
  - *Prompt Template:* `{{PROMPT}} = Animated koala and forest animals playing music together in a sunny tree canopy, cheerful ending, vibrant children's cartoon style, smooth motion.`
  - *Negative Prompt:* `{{NEGATIVE_PROMPT}} = static, sad, dark, realistic.`

---

### 4. TECHNICAL & PIPELINE ADAPTER NOTES FOR COMFYUI
- **Workflow Requirement:** The ComfyUI adapter (`scripts/ai_video_generator.py`) must ingest these structured JSON-compatible scene prompts, mapping `{{PROMPT}}` and `{{NEGATIVE_PROMPT}}` to the selected video sampling nodes (e.g., AnimateDiff / SVD nodes).
- **Continuity Strategy:** Maintain identical seed conditioning and character LoRA/reference image paths across all 4 scenes to preserve Koala's exact ear shape, fur color, and facial proportions.
- **Blocker Status:** Per owner directive and system state, execution of actual GPU rendering and cloud/local ComfyUI execution requires an active, secure local or reachable endpoint (`AION_COMFYUI_URL`) with sufficient local VRAM. As a free-tier reasoning agent without direct live GPU daemon access in this sandbox, prompt definitions and scene layouts are fully prepared, pending infrastructure execution or handoff to the AI Video Generator specialist.

---

### 5. NEXT ACTION & HANDOFF
- **Responsible Agent:** AI Video Generator specialist / Infrastructure lead.
- **Exact Next Action:** Audit `scripts/ai_video_generator.py` against the generated Episode 6 scene prompts, verify ComfyUI endpoint accessibility, and prepare workflow payload generation.
