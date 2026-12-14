---
name: comic-production
description: >-
  확정된 스토리와 캐릭터 설정을 바탕으로 아트 바이블, 캐릭터 설정화, 배경 참조,
  장면 대본, 콘티, 이미지 생성 프롬프트, 실제 웹툰 이미지 생성, 한국어 식자,
  세로 원고 조립을 수행할 때 사용한다.
---

# Comic Production — 아트 바이블 및 장면 단위 제작

## 필수 참조 문서 (필요 시점에 읽기)
- 아트/작화 시: `references/visual-consistency.md`, `references/webtoon-language.md`
- 대사/식자 시: `references/lettering-guide.md`
- 템플릿: `templates/style.md`, `templates/scene-script.md`, `templates/scene-prompt.md`

## Phase A: 아트 바이블 및 참조 자산 제작 (`ART_READY`)

본편 장면을 그리기 전에 단 한 번 수행한다.
- **이미지 생성 백엔드 자동 선택**:
  - 프로젝트 루트 `.env` 또는 환경변수에 `GEMINI_API_KEY`가 설정되어 있으면 **`scripts/generate_api_image.py`** (`gemini-3.1-flash-image`, 다중 참조 지원, 5시간 쿼터 제한 없음)를 우선 사용한다. *(절대 `.env` 파일 내용을 읽거나 키를 출력하지 않는다.)*
  - `GEMINI_API_KEY`가 없으면 Antigravity 내장 **`image-generator`** 서브에이전트를 사용한다 (참조 이미지 `ImagePaths` 최대 3장 제한 준수).
1. `library/{project-id}/art/style.md` 작성 (작품 전체 고정 화풍 확정).
2. 주요 등장인물별 캐릭터 설정화를 생성해 `library/{project-id}/art/characters/{char_id}.jpg` (또는 `.png`)로 저장한다.
3. 반복 등장 장소(16:9)의 참조 이미지를 생성해 `library/{project-id}/art/locations/{loc_id}.jpg`로 저장한다.
4. 작품 표지 이미지(3:4)를 `library/{project-id}/art/cover.jpg`로 생성한다.
5. 자산 존재 확인 후 상태 갱신:
   ```powershell
   python scripts/state_manager.py set-stage --project <project-id> --stage ART_READY --next-scene 0001 --next-action "장면 0001 제작 시작"
   ```

## Phase B: 장면 1개 단위 제작 루프 (`PRODUCING`)

**절대 전체 장면을 한 번에 생성하지 않는다.** 장면 ID 하나(`0001`, `0002`, ...)씩 아래 순서를 밟는다.

1. **장면 전용 컨텍스트 불러오기 (컨텍스트 절약)**
   ```powershell
   python scripts/build_scene_context.py --project <project-id> --scene <scene-id>
   ```
   - 이 스크립트가 출력하는 요약(전체 개요, 장면 역할, 이전 장면 종료 상태, 현재 장면 계획, 다음 장면 조건, 등장인물 설정, 해당 장면 학습 요소 원문, 시각 참조 경로)만 읽는다.
   - 이전 장면의 종료 상태(`prev_state`)와 현재 장면의 시작 조건이 모순되지 않는지 확인한다.

2. **대본 및 콘티 작성 (`SCRIPTED` → `STORYBOARDED`)**
   - `scenes/{scene-id}/script.md` 작성 (행동, 표정, 구도, 정확한 개념 용어가 담긴 자연스러운 대사).
     - **대사 벽 금지**: 1말풍선당 **최대 2~3줄(공백 포함 35~45자 이내)**로 끊고, 긴 개념 설명은 두 인물의 티키타카 + 소품 클로즈업으로 쪼갠다.
     - **호흡 컷 의무**: 장면당 최소 1컷 이상 무대사 컷 또는 짧은 리액션 컷을 배치한다.
   - `scenes/{scene-id}/storyboard.json` 작성 (`schemas/storyboard.schema.json` 준수).
     - 권장 단위: **9:16 스트립 1장당 2~3컷**, 장면당 **2~4스트립** (개념이 2~3개이거나 조건·예외가 많으면 3~4스트립으로 넉넉히 펼친다).
     - 구도 변주(확립/중거리/클로즈업/리액션/무대사 컷)와 세로 여백(short/medium/long)을 명시한다.
   - `scenes/{scene-id}/state.json` 작성 (`schemas/scene-state.schema.json` 준수 — 이 장면 종료 시점의 시간·장소·위치·의상·소품·감정·지식·확정 사건·미해결 갈등·인계 사항).
   - 검증 및 상태 갱신:
     ```powershell
     python scripts/validate_json.py --schema storyboard --file library/<project-id>/scenes/<scene-id>/storyboard.json
     python scripts/validate_json.py --schema scene-state --file library/<project-id>/scenes/<scene-id>/state.json
     python scripts/state_manager.py set-scene --project <project-id> --scene <scene-id> --status STORYBOARDED
     ```

3. **프롬프트 작성 및 실제 이미지 생성 (`RENDERED`)**
   - `scenes/{scene-id}/prompt.md`에 각 스트립의 프롬프트와 번호 매칭된 참조 이미지 경로를 기록한다.
   - 모든 프롬프트 하단에 가드레일을 필수 포함한다: 중복(클론) 인물 금지, 참조 의상·액세서리 색상 고정, 여백 빈 말풍선 금지, 정확한 한글·화자 꼬리 일치.
   - `GEMINI_API_KEY`가 있으면 `scripts/generate_api_image.py` (`--prompt-file`, `--refs`, `--aspect-ratio 9:16`, `--image-size 1K`)로 장면 내 스트립을 순차 생성하고, 없으면 `image-generator` 서브에이전트를 호출한다.
   - 생성 직후 `read_file`로 모든 스트립을 직접 시각 검수한다(중복 인물, 의상 일관성, 화자 꼬리, 한글 오탈자·중복어 4대 체크).

4. **식자 보정 및 장면 최종 원고 조립 (`LETTERED`)**
   - 생성 이미지에 한글 오탈자·전문용어·숫자 오류 또는 시각 결함(중복 인물, 의상 변형)이 있으면:
     - 1차: 원본 이미지를 참조로 `generate_api_image.py` (또는 `image-generator`) 편집 재생성으로 화풍·폰트 통일감을 유지한 채 수정.
     - 2차: 모델이 특정 전문용어·숫자 오탈자를 반복하면 `scripts/letter_image.py`의 **`"type": "ellipse"`** (타원형 웹툰 말풍선 + `auto_fit: true`)로 정확한 한글을 식자하고 `read_file`로 잔상 유무를 재확인.
   - 스트립들을 표준 폭(800px)으로 통일해 `scenes/{scene-id}/final/`에 저장한다 (여러 컷/스트립을 여백 포함 합성해야 하면 `scripts/assemble_strip.py` 사용).
   - 이미지 무결성 검사 및 상태 갱신:
     ```powershell
     python scripts/verify_images.py --project <project-id> --scene <scene-id>
     python scripts/state_manager.py set-scene --project <project-id> --scene <scene-id> --status LETTERED
     ```

5. **장면 단위 검수 호출**
   - `.agents/skills/comic-review/SKILL.md`의 "장면 단위 검수"를 즉시 수행한다.
   - 통과 시 `REVIEWED`로 갱신하고 다음 장면으로 넘어간다.

## 실패 시 행동
- `image-generator`가 3컷 이상에서 인물·대사를 꼬이게 만들면 즉시 1~2컷 단위로 쪼개 생성하고 `scripts/assemble_strip.py`로 세로 합성한다.
- 이미지 파일이 없거나 0바이트이면 절대 `RENDERED`/`LETTERED`로 상태를 바꾸지 않는다.
