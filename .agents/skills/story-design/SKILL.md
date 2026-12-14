---
name: story-design
description: >-
  분석된 학습 요소(concepts.json)를 기반으로 처음부터 결말까지 완결된 웹툰 전체 스토리,
  세계관, 캐릭터, 인과관계, 장면별 줄거리(synopsis.md, story-bible.md, scene-plan.json, coverage.json)를
  설계할 때 사용한다.
---

# Story Design — 전체 스토리 우선 설계

## 필수 참조 문서 (작업 시작 시 읽기)
- `references/storytelling-guide.md`
- `references/webtoon-language.md`
- `templates/synopsis.md`, `templates/story-bible.md`

## 입력
- `library/{project-id}/analysis/concepts.json`

## 출력
- `library/{project-id}/story/synopsis.md`
- `library/{project-id}/story/story-bible.md`
- `library/{project-id}/story/scene-plan.json` (`schemas/scene-plan.schema.json` 준수)
- `library/{project-id}/analysis/coverage.json` (`schemas/coverage.schema.json` 준수)
- `library/{project-id}/analysis/concepts.json` (각 개념의 `scene_ids`와 `status: "PLANNED"` 업데이트)

## 수행 절차

1. **스토리 컨셉 확정 (강의형 금지)**
   - 페이지 순서대로 개념을 나열하지 말고, 학습 요소들 사이의 논리적·인과적 관계를 하나의 통합된 드라마로 엮는다.
   - 주인공의 구체적 목표와 동기, 장애물/갈등, 갈등 심화, 인물의 선택, 클라이맥스, 결말을 설계한다.
   - 등장인물이 실제 문제에 부딪혀 해결하는 과정에서 각 개념의 **정확한 명칭·정의·조건·예외**가 자연스럽게 등장하도록 배치한다.

2. **산출물 작성**
   - `story/synopsis.md`: 제목, 장르, 세계관, 주요 인물, 목표/동기, 관계, 발단·갈등·심화·선택·클라이맥스·결말, 전체 장면별 상세 줄거리.
   - `story/story-bible.md`: 고정 인물 외형/의상/말투/표정 3종, 핵심 장소, 사건 인과관계, 허구 설정과 원문 사실의 구분 명시.
   - `story/scene-plan.json`: 장면 ID(`0001`, `0002`, ...) 순서대로 역할, 장소/시간, 등장인물, 담당 `concept_ids`(**장면당 1~2개 권장, 최대 3개**), `entry_condition`, `exit_condition` 기록. 전체 6장면 이상이면 3~5장면 단위로 기승전결 `episodes` 배열도 반드시 설계한다.
   - `analysis/coverage.json`: 모든 `C001~` 학습 요소가 어느 장면에서 어떤 사건으로 전달되는지 100% 매핑.
   - `analysis/concepts.json`의 각 항목에 `scene_ids`와 `status: "PLANNED"` 반영.

3. **자동 검증 (누락 0건 확인)**
   ```powershell
   python scripts/validate_json.py --schema scene-plan --file library/<project-id>/story/scene-plan.json
   python scripts/validate_json.py --schema coverage --file library/<project-id>/analysis/coverage.json
   python scripts/check_coverage.py --project <project-id>
   ```

4. **상태 갱신 및 사용자 제시**
   ```powershell
   python scripts/state_manager.py set-stage --project <project-id> --stage STORY_PLANNED --next-scene 0001 --next-action "아트 바이블 및 캐릭터 설정화 제작"
   ```
   - 완성된 전체 스토리 요약과 장면 계획을 사용자에게 먼저 보여준다.
   - 사용자가 별도로 승인 단계를 요구하지 않았다면 곧바로 `comic-production` 단계로 진행한다.

## 실패 시 행동
- `check_coverage.py`에서 미매핑 개념이 1건이라도 나오면 장면을 추가하거나 보완해 누락이 0건이 될 때까지 수정한다.
- 한 장면에 학습 요소가 4개 이상 몰려 과밀하면 연속된 하위 장면으로 분할한다.
