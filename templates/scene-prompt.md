# 장면 {scene_id} 이미지 생성 프롬프트

## 스트립 01 (`raw/strip_01.jpg`)
- **Aspect Ratio**: `9:16`
- **Reference Images (순서 엄수)**:
  - Reference 1: `art/characters/{char_id_1}.jpg`
  - Reference 2: `art/characters/{char_id_2}.jpg`
  - Reference 3: `art/locations/{loc_id}.jpg`
- **Prompt**:
  > Vertical 9:16 Korean webtoon strip with 2 stacked panels in 1 column, clean pure white background and wide white vertical gutter spacing between panels. {Style Lock}.
  > - Top panel ({shot_type}): {visual details matching Reference 1, 2, 3}. Clean white speech bubble pointing to {speaker} with crisp Korean text (max 35-45 chars): "{exact short Korean text}".
  > - Bottom panel ({shot_type}): {visual details}. Clean white speech bubble pointing to {speaker} with crisp Korean text: "{exact short Korean text}".
  > Guardrails: Each character appears AT MOST ONCE per panel (strictly no duplicate/twin characters). Strictly match each character's exact outfit colors and accessories from references. Zero empty speech bubbles in gutters. Render exact Korean text with zero typos and clear speaker tails.
