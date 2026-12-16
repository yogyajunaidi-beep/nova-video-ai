# HYBRID 3D COMEDY — VISUAL STYLE BIBLE v1.0
Project: Stickman Comedy
Status: **DRAFT — visual direction approved; technical bible awaits user sign-off**
Decision date: 16 December 2026
Authority: User-approved original Stickman character reference and explicit decision to make Hybrid 3D Comedy the permanent visual direction.

## 1. Purpose and authority
This document defines the visual production standard for character design, image generation, video generation, animation, lighting, environments, camera, and final visual QA. It operationalizes the approved style direction; it does not authorize redesigning the character without approval.

Priority order when references conflict:
1. User's original uploaded Stickman character image.
2. Explicit user-approved decisions recorded in `PROJECT_STATE.md`.
3. This Style Bible after user approval.
4. Generated explorations, which are non-canonical until approved.

## 2. Core art direction
**Hybrid 3D Comedy** = a clean, highly readable stylized 3D character with smooth slightly glossy materials, expressive cartoon acting, and cinematic stylized 3D environments/camera/light. The character remains graphically simple; the world may carry richer texture and depth. The hybrid quality comes from the contrast between a simple iconic mascot and cinematic 3D staging—not from mixing unrelated character styles.

Creative principles:
- Readable silhouette and action before surface detail.
- Character identity is invariant; acting, pose, camera, lighting, and environment may vary.
- Comedy is visual-first and internationally legible.
- Exaggeration supports timing and emotion, but must not deform the canonical design beyond recognition.
- Keep compositions uncluttered around the character's face and hands.
- Avoid realism that makes the mascot look like a human, and avoid flat 2D rendering.

## 3. Canonical character identity
The legacy uploaded reference may show a different tuft count. The user-approved canonical decision dated 16 December 2026 supersedes that legacy reference: **exactly TWO curved black hair tufts**. The approved two-tuft design is the authority for all future assets. Earlier three-tuft reference sheets are superseded and must not be used as production conditioning references. The intended canonical design establishes:
- One large round white head with a strong black outer contour.
- Two distinctive curved black hair tufts/swept spikes at the crown.
- Large expressive oval eyes with black pupils and highlights.
- Separate expressive black eyebrows.
- A simple curved mouth, capable of broad expression.
- Slim black tapered torso and long slim black limbs.
- Rounded black hands with five rounded digits.
- Oversized rounded black shoes.
- Monochrome black-and-white identity, smooth 3D finish.

### Non-negotiable invariants
1. Exactly two curved black hair tufts; no third tuft. This user-approved two-tuft design overrides legacy references that show three tufts.
2. White round head, black outline, black body, black limbs, black hands, black shoes.
3. Large oval eyes, black pupils, expressive brows, simple mouth.
4. No clothing, accessories, color changes, facial markings, or added anatomy unless separately approved.
5. Maintain the same head-to-body relationship and hand/foot design across shots.
6. Character must remain recognizable in front, profile, rear, close-up, and action poses.

### Allowed variation
- Eye direction, pupil position, eyelids, eyebrow angle, mouth shape.
- Head tilt, squash/stretch within controlled animation limits.
- Arm/leg pose, hand gesture, body lean, gait and timing.
- Camera perspective and lighting, provided identity remains readable.

## 4. Proportion and geometry policy
The supplied image is the canonical visual source. Do not claim exact numeric measurements have been approved. Establish a measured model sheet from the image before rigging:
- Define head height as unit H.
- Record head width/height, torso length, shoulder width, arm length, leg length, hand size, shoe size, eye spacing, eye-to-mouth spacing, outline thickness, and tuft placement as ratios to H.
- Use the same ratios in front, side, and rear views.
- Record allowed perspective distortion separately from actual model proportions.
- Any numeric ratios generated during model-sheet creation are **proposed measurements** until user approval.

## 5. Materials, surface and color
Visual target: smooth, clean, slightly glossy 3D cartoon surfaces; broad soft highlights; controlled reflections; no noisy texture.

Provisional palette sampled as design intent (not yet color-managed production values):
- Character black: near-black neutral.
- Face white: clean neutral white.
- Eye/pupil black: deep neutral black with small white catchlight.
- Environment: flexible stylized palette; background must preserve clear silhouette contrast.

Avoid:
- Metallic, chrome, wet/plastic excess gloss.
- Strong grain, dirt, fabric, skin pores, or photoreal surface detail on the mascot.
- Colored face/body or gradients that alter the black-and-white identity.
- Pure blown-out white that erases face contours.

Final HEX values, roughness, specular, and shader settings require visual calibration against the uploaded reference and approval.

## 6. Lighting and rendering
Default look:
- Soft key light with readable face and body contours.
- Gentle fill to preserve detail in black surfaces.
- Subtle rim/back light when needed to separate black silhouette from dark backgrounds.
- Soft contact shadows under shoes and at points of interaction.
- Controlled highlights on head, hair, gloves/hands, and shoes.
- Stable exposure and white balance across shots in the same scene.

Cinematic variations are allowed for mood (day, night, dramatic, warm, cool), but must not change canonical character colors. Avoid crushed black shadows, clipped white face, flickering highlights, or inconsistent light direction between connected shots.

## 7. Environment and prop direction
- Use stylized 3D environments with clear spatial depth and strong visual staging.
- Background detail should support the gag, not compete with the character.
- Props should have readable silhouettes, clear scale, stable geometry, and consistent screen position/condition across shots.
- Prefer a small number of meaningful locations and props per story.
- Environmental colors may be vibrant; maintain luminance/contrast separation from the monochrome mascot.
- Keep typography and signage out of generated scenes unless specifically required and verified.

## 8. Camera and composition
Use shot size to support the comedy:
- Wide: establish geography, goal, and physical gag.
- Medium: action and interaction.
- Close-up: reaction and emotional turn.
- Extreme close-up: selective punchline emphasis.
- Low/high angle: motivated by character attitude or story beat, not arbitrary variety.

Composition rules:
- Keep eyes, hands, and relevant prop visible when they carry story information.
- Preserve screen direction and eyelines across cuts.
- Do not crop the head tufts, hands, or feet when they are essential to the gag.
- Use camera movement only when it improves clarity, energy, or punchline timing.
- Maintain consistent lens/perspective language within a scene; avoid random focal-length jumps.

## 9. Animation and comedy acting
Prioritize readable poses, clear anticipation, decisive action, and a reaction beat.
Approved animation principles to use when appropriate:
- anticipation, staging, squash and stretch, follow-through, overlap, overshoot, exaggeration, timing, spacing, and controlled holds.
- Physical comedy: slips, falls, failed plans, reactions, recoveries, and prop interaction must have clear cause and effect.
- Preserve body mass and contact: feet should plant, hands should grip/touch props, and collisions should read.
- Break complex motion into shorter shots if the tool cannot preserve continuity.
- Keep facial acting synchronized with body action and sound timing.

No random limb duplication, uncontrolled elastic deformation, body melting, teleporting props, or motion that obscures the punchline.

## 10. Continuity rules
Track per shot:
- Character pose, facing direction, eye-line, expression, and screen position.
- Prop identity, hand holding it, orientation, damage/state, and position.
- Environment layout, time of day, lighting direction, camera axis, and screen direction.
- Entry/exit direction and action state at cut points.
- Character scale relative to props and environment.

Use a continuity sheet and reference frames for multi-shot sequences.

## 11. Master prompt scaffold
Use as a structured prompt template; replace bracketed fields with shot-specific instructions.

**Subject/identity:** The exact canonical Stickman character from the approved reference: large round white head with bold black outline, exactly two curved black hair tufts, large expressive oval eyes with black pupils and highlights, black eyebrows, simple expressive mouth, slim black body and limbs, rounded five-digit black hands, oversized rounded black shoes. Preserve exact identity and proportions.

**Action/acting:** [single clearly staged action], [emotion/expression], [anticipation], [reaction], [timing].

**Environment:** [stylized 3D location], [essential props], [spatial layout], [continuity state].

**Camera:** [shot size], [angle], [lens/perspective intention], [camera movement if motivated], [screen direction].

**Lighting/render:** Hybrid 3D Comedy, smooth slightly glossy cartoon materials, soft cinematic lighting, controlled highlights, readable black silhouette, clean white face, stylized 3D environment, polished animation-film finish.

**Composition:** clear silhouette, readable face/hands, uncluttered staging, visual comedy legibility.

**Continuity:** match approved character reference, previous shot pose/prop/light/camera continuity.

### Negative constraints
No third hair tuft; no hair color change; no colored body; no clothes or accessories unless approved; no realistic human skin; no flat 2D/vector look; no extra fingers/arms/legs; no missing digits; no asymmetrical unintended eyes; no head-shape drift; no shoe redesign; no morphing; no flicker; no random text/logos/watermarks; no duplicate character; no props appearing/disappearing; no inconsistent character scale.

## 12. AI production and artifact control
For every generated asset:
1. Attach/use the approved character reference image whenever the tool supports reference conditioning.
2. Generate a clean neutral reference/model sheet before complex scenes.
3. Test one variable at a time (pose, angle, lighting, expression) to identify drift.
4. Inspect frame-by-frame for head/tuft/eye/hand/foot changes.
5. Compare adjacent shots for model, lighting, prop and screen-direction continuity.
6. Reject or revise assets with identity drift, extra/missing anatomy, flicker, morphing, broken contact, or unreadable action.
7. Keep source prompts, reference IDs/files, tool/model/version, settings, output version, and approval status in the asset log.

## 13. Visual QA checklist
- [ ] Exactly two hair tufts.
- [ ] White round head and black outline preserved.
- [ ] Eye shape, pupils, eyebrows and mouth belong to canonical design.
- [ ] Black slim body and limbs preserved.
- [ ] Hands have five rounded digits where visible.
- [ ] Oversized rounded black shoes preserved.
- [ ] Character proportions match approved model sheet.
- [ ] Material is smooth, slightly glossy, not photoreal.
- [ ] Face and silhouette remain readable under lighting.
- [ ] Environment supports rather than competes with the gag.
- [ ] Pose/action and prop interaction are legible.
- [ ] No flicker, morphing, extra/missing anatomy, random text, or continuity breaks.
- [ ] Human review completed and result status recorded.

## 14. Approval and version control
Current status: **DRAFT v1.0**. The user has approved the Hybrid 3D Comedy direction, not yet every technical parameter in this document. After review, record either APPROVED or REVISE and capture requested changes. Never silently change the canonical design. Future changes require version increment, date, rationale, impact, and user approval.

## 15. Next dependencies
1. User review/approval of this Style Bible.
2. Create Character Bible and measured turnaround using the original reference.
3. Create expression/action libraries against the same model.
4. Validate image-generation consistency with controlled tests.
5. Validate video/animation toolchain, budget, and commercial-use terms.
6. Only after these foundations pass, proceed through story/production gates. Video production remains on HOLD until project audit blockers are resolved.
