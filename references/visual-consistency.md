# 캐릭터 및 시각적 일관성 가이드 (Visual Consistency Guide)

이 문서는 `comic-production`과 `comic-review` 단계에서 작품 전체의 그림체와 인물 외형을 일관되게 유지하기 위한 지침이다.

## 1. 아트 바이블 선행 제작 (`ART_READY` 단계)

본편 장면을 그리기 전에 반드시 아래 자산을 먼저 확정한다.

1. **`art/style.md`**: 작품 전체에 고정 적용할 화풍 키워드, 선화 스타일, 채색 방식, 조명, 배경 톤, 금지 요소.
2. **주요 캐릭터 설정화 (`art/characters/{char_id}.png`)**:
   - `image-generator`로 주요 등장인물별 캐릭터 시트(정면/반측면 상반신, 대표 표정 2~3개, 고정 의상)를 생성해 저장한다.
   - 얼굴형, 눈매, 헤어스타일, 머리색, 안경/액세서리, 체형, 대표 의상 색상을 텍스트(`story-bible.md`)와 이미지 모두에 고정한다.
3. **반복 배경 참조 (`art/locations/{loc_id}.png`)**:
   - 2회 이상 등장하는 핵심 장소(예: 스타트업 사무실, 로펌 회의실, 카페)의 배경 참조 이미지를 생성한다.

## 2. 본편 생성 시 참조 이미지 활용 (`generate_api_image.py` / `image-generator`)

- `.env` 또는 환경변수에 `GEMINI_API_KEY`가 설정되어 있으면 `scripts/generate_api_image.py` (`gemini-3.1-flash-image`)를 우선 사용한다 (다중 참조 이미지 지원, 5시간 쿼터 제한 없음).
- API 키가 없으면 Antigravity 내장 `image-generator` 서브에이전트를 사용한다 (참조 이미지 `ImagePaths` 최대 3장 제한에 맞춰 핵심 3장만 선별 전달).
- 각 스트립 생성 시 **해당 장면에 실제로 등장하는 캐릭터의 설정화 경로**와 **장소 참조 이미지 경로**를 **번호가 붙은 참조 목록(`Reference 1 = ...`, `Reference 2 = ...`)**으로 정확히 매칭해 전달한다.
- 이전 스트립과 바로 이어지는 컷이라면 직전 스트립 이미지를 마지막 참조로 함께 전달해 의상·소품·조명 연속성을 높인다.

## 3. 프롬프트 구성 규칙 (고정 포맷 + 실전 오류 방지 가드레일)

매 스트립 프롬프트는 아래 5개 블록을 유지한다.
1. **Style Lock**: `art/style.md`의 고정 화풍 문구 (작품 도중 변경 금지).
2. **Format**: `Vertical 9:16 Korean webtoon strip, N stacked panels (1 column), clean pure white background and white vertical gutters between panels, varied panel sizes`.
3. **Character & Location Lock**: 등장인물별 고정 외형·의상 색상 키워드 + 번호 매칭된 참조 이미지(`Reference 1`, `Reference 2`, ...).
4. **Panel-by-Panel Breakdown**: 각 컷의 구도(Shot type), 인물 위치·표정·행동, 배경·소품, 말풍선 위치 및 **35~45자 이내의 짧은 한국어 대사**.
5. **Consistency & Guardrails (필수 포함)**:
   - `Each character appears AT MOST ONCE per panel (strictly no duplicate/twin characters).`
   - `Strictly preserve each character's exact outfit colors, glasses, ties, and badges from their reference sheets.`
   - `Zero empty speech bubbles in gutters or margins. Every speech bubble tail must point clearly to its exact speaker.`
   - `Render exact Korean text with zero typos or duplicated words.`

## 4. 일관성 붕괴 시 대응

- 생성 직후 `read_file` 시각 검수에서 **중복(클론) 인물, 의상 색 변형, 여백 빈 말풍선, 화자 꼬리 불일치**가 보이면 즉시 해당 스트립만 편집 재생성한다.
- 멀티 컷(3컷) 생성 시 인물이나 대사가 꼬이면 **1~2컷 단위로 분할 생성**한 뒤 `scripts/assemble_strip.py`로 세로 합성한다.
