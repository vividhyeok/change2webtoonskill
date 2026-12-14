# Studytoon Workspace Rules

Studytoon은 임의의 학습 자료를 **실제 이미지 기반 세로 스크롤 웹툰**으로 제작하는 개인용 로컬 스튜디오다.

## 1. 모델 및 작업 단위 원칙
- 모든 웹툰 제작은 현재 선택된 모델로 수행하며, 임의로 고비용 추론 모델로 전환하지 않는다.
- 한 번의 요청에 전체 원본 자료와 모든 장면 산출물을 한꺼번에 넣지 않는다.
- 파일 처리, PDF 추출, 스키마 검증, 이미지 폭 통일·합성·분할, 식자 보조, manifest 갱신, 상태 관리, 누락 검사는 반드시 `scripts/`의 Python 스크립트를 실행한다.
- 이미지 생성은 `.env`/환경변수에 `GEMINI_API_KEY`가 있으면 `scripts/generate_api_image.py` (`gemini-3.1-flash-image`)를 우선 사용하고, 없으면 내장 `image-generator`를 사용한다. (`.env` 키 값은 절대 읽거나 출력하지 않는다.)
- 에이전트는 **자료 이해, 스토리 창작, 호흡 있는 콘티·대사 작성(1말풍선 35~45자 이내, 장면당 무대사/리액션 컷 포함), 프롬프트 작성, 의미적·시각적 품질 검수**에 집중한다.

## 2. 결과물 정의 (필수 기준)
- 최종 산출물은 연재 웹툰 형식(스토리·동기·갈등·인과관계·실제 생성 이미지·이미지 내 한국어 말풍선·연속 세로 스크롤)을 갖춰야 한다.
- **금지**: 카드뉴스, 교수-학생 Q&A 설명 만화, 삽화+설명문 나열, HTML/CSS로 흉내 낸 말풍선, 학습 개념 임의 축소·누락.
- 최종 원고는 뷰어 없이 `library/{project-id}/published/*.webp`만 열어도 완전한 만화로 읽혀야 한다.

## 3. 제작 순서 및 상태 저장 원칙
1. `INITIALIZED` → `SOURCE_ANALYZED` → `STORY_PLANNED` → `ART_READY` → `PRODUCING` → `REVIEWING` → `COMPLETED`
2. **전체 스토리 우선**: 이미지 생성 전에 처음부터 결말까지 전체 스토리(`synopsis.md`, `story-bible.md`, `scene-plan.json`)를 완성하고 사용자에게 제시한다. 사용자가 별도 승인을 요구하지 않았다면 곧바로 제작을 이어간다.
3. **장면 단위 제작**: 장면별 상태(`PENDING` → `SCRIPTED` → `STORYBOARDED` → `RENDERED` → `LETTERED` → `REVIEWED` → `PUBLISHED`)를 매 단계 디스크(`production-state.json`)에 저장한다.
4. **중단 및 재개**: 새 대화 세션에서도 `production-state.json`을 읽어 중단 지점부터 재개한다. 이미 검수를 통과한 장면은 수정 요청이 없으면 재생성하지 않는다.
5. **원본 보존**: `library/{project-id}/source/`의 원본 자료는 삭제하거나 덮어쓰지 않는다.

## 4. 스킬 및 참조 문서 로딩 (컨텍스트 절약)
- 사용자가 웹툰 제작, 재개, 상태 확인, 장면 수정, 뷰어 실행을 요청하면 `.agents/skills/studytoon/SKILL.md`를 따른다.
- 세부 지침은 각 스킬이 필요 시점에만 `references/` 문서를 읽도록 한다.
- 뷰어 코드(`viewer/`)는 새 작품 제작 시 수정하지 않는다. 작품은 `library/{project-id}/manifest.json`으로 자동 등록된다.
