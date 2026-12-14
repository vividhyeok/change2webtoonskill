---
name: studytoon
description: >-
  Studytoon 메인 제작 관리 스킬. 사용자가 학습 자료를 세로 스크롤 웹툰으로 제작,
  input 폴더 자료 변환, 중단된 웹툰 제작 재개, 현재 제작 상태 확인, 특정 장면 수정,
  또는 로컬 웹툰 뷰어 실행을 요청할 때 사용한다.
---

# Studytoon — 메인 제작 오케스트레이터

이 스킬은 사용자가 자연어로 요청하는 모든 Studytoon 작업을 접수하고, 디스크의 제작 상태(`production-state.json`)를 기준으로 하위 스킬 절차를 순차 실행한다.

## 1. 지원 요청 유형 및 라우팅

| 사용자 요청 예시 | 수행 작업 |
| :--- | :--- |
| "첨부한 자료 웹툰으로 만들어 줘" / "input 폴더에 있는 자료 웹툰으로 만들어 줘" | 새 작품 초기화 → 전체 제작 파이프라인 순차 실행 |
| "지금 제작하던 작품 이어서 만들어 줘" | `state_manager.py status` 확인 → 중단 지점부터 재개 |
| "이 작품의 현재 제작 상태 알려 줘" | `state_manager.py status` 실행 후 단계·완료 장면·다음 작업 보고 |
| "세 번째 장면의 내용이 이상해. 수정해 줘" | 해당 장면만 `comic-production` / `comic-review` 재실행 후 재퍼블리시 |
| "웹툰 뷰어 실행해 줘" | `python viewer/server.py` (또는 `start.bat`) 안내/실행 |

## 2. 실행 전 공통 규칙

1. **상태 먼저 확인**: 작업을 시작할 때 항상 `python scripts/state_manager.py status`를 실행해 기존 작품과 진행 상태를 확인한다.
2. **모델 유지**: 현재 선택된 모델로 작은 단위씩 순차 진행하며, 임의로 모델을 전환하지 않는다.
3. **하위 스킬 실행 방식**: 각 단계에 진입할 때 해당 하위 스킬의 `SKILL.md`를 `read_file`로 읽고 그 절차를 그대로 따른다.
   - `SOURCE_ANALYZED` 전: `.agents/skills/source-analysis/SKILL.md`
   - `STORY_PLANNED` 전: `.agents/skills/story-design/SKILL.md`
   - `ART_READY` ~ `PRODUCING`: `.agents/skills/comic-production/SKILL.md`
   - `REVIEWING` ~ `COMPLETED`: `.agents/skills/comic-review/SKILL.md`

## 3. 신규 작품 제작 전체 절차

1. **초기화 (`INITIALIZED`)**
   - 첨부 파일이 있다면 `input/`에 저장하거나 직접 경로를 지정해 초기화한다.
   - `python scripts/init_project.py --id <project-id> --title "<가제>" --source <자료경로>`
2. **자료 분석 (`SOURCE_ANALYZED`)**
   - `.agents/skills/source-analysis/SKILL.md`를 읽고 수행한다.
   - `concepts.json` 스키마 검증 통과 후 상태를 `SOURCE_ANALYZED`로 갱신한다.
3. **전체 스토리 우선 설계 (`STORY_PLANNED`)**
   - `.agents/skills/story-design/SKILL.md`를 읽고 수행한다.
   - 이미지 생성 전에 `synopsis.md`, `story-bible.md`, `scene-plan.json`, `coverage.json`을 완성한다.
   - **사용자에게 전체 스토리(제목, 장르, 인물, 사건 흐름, 결말, 장면별 줄거리)를 먼저 제시한다.**
   - 사용자가 별도로 승인 대기를 요청하지 않았다면 곧바로 다음 단계로 자동 진행한다.
4. **아트 바이블 및 본편 장면 제작 (`ART_READY` → `PRODUCING`)**
   - `.agents/skills/comic-production/SKILL.md`를 읽고 수행한다.
   - 먼저 캐릭터 설정화·배경 참조·`art/style.md`를 확정해 `ART_READY`로 전환한다.
   - 이후 **장면 1개씩** `build_scene_context.py`로 필요한 컨텍스트만 불러와 제작하고, 각 장면 완료 직후 `comic-review`의 장면 단위 검수를 수행한다.
5. **최종 검수 및 퍼블리시 (`REVIEWING` → `COMPLETED`)**
   - 모든 장면이 `REVIEWED` 상태가 되면 `python scripts/slice_and_publish.py --project <project-id>`를 실행한다.
   - `.agents/skills/comic-review/SKILL.md`의 전체 작품 최종 검수를 수행한다.
   - 통과 시 `COMPLETED`로 갱신하고 뷰어 URL(`http://127.0.0.1:8765`)을 안내한다.

## 4. 중단 및 재개 규칙

- 오류·중단 발생 시 즉시 `scripts/state_manager.py set-stage --project <id> --stage BLOCKED --error "<원인>" --next-action "<후속작업>"`으로 기록한다.
- 재개 요청 시 `production-state.json`의 `stage`와 `next_scene`을 읽어 **완료된 단계나 `REVIEWED`/`PUBLISHED` 장면은 건너뛰고** 중단 지점부터 바로 이어서 실행한다.
