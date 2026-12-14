---
name: comic-review
description: >-
  제작된 웹툰 장면 및 완성 작품의 학습 내용 정확성, 서사 개연성, 장면 연속성,
  대사 자연스러움, 한국어 가독성, 캐릭터 일관성을 검수하고 오류가 있는 구간만
  선택 수정할 때 사용한다.
---

# Comic Review — 의미적·시각적 품질 검수

단순 JSON 검증이나 키워드 검색만으로 통과 처리하지 않는다. 반드시 생성된 이미지(`final/` 또는 `published/`)를 `read_file`로 직접 눈으로 확인하고 의미적 검수를 수행한다.

## 검수 우선순위 (높은 순)
1. 학습 내용의 정확성과 완전성 (정의·조건·예외·수치·공식·전문용어)
2. 전체 스토리의 개연성
3. 장면과 장면 사이의 연속성 (의상·소품·위치·감정·인물 지식)
4. 대사와 행동의 자연스러움
5. 세로 스크롤 웹툰 가독성과 연출 (여백, 구도 변주, 모바일 시인성)
6. 캐릭터와 배경의 시각적 일관성
7. 세부 작화 완성도 (사소한 손가락/배경 오차는 이야기 이해에 지장 없으면 허용)

## 반드시 수정해야 하는 치명 오류 (Critical)
- 한 컷 안에 동일 인물이 중복(클론) 등장함
- 등장인물의 얼굴·의상·액세서리가 이유 없이 바뀜
- 여백(Gutter)에 빈 말풍선이 떠 있거나 말풍선 잔상이 남음
- 이전 장면과 다음 장면이 연결되지 않음
- 인물이 아직 알 수 없는 정보를 말함
- 말풍선 꼬리(화자)와 행동 주체가 불일치함
- 컷/장면 순서가 뒤바뀜
- 중요한 학습 개념 누락, 적용 조건·예외 왜곡
- 숫자, 공식, 조문, 전문용어 오기 또는 단어 중복
- 한국어 대사를 읽을 수 없거나 깨짐, 혹은 한 말풍선에 5줄 이상 대사 벽이 형성됨

## 1. 장면 단위 검수 (각 장면 `LETTERED` 직후)

1. 이전 장면의 마지막 `final/` 이미지(있다면)와 현재 장면의 `final/` 이미지를 순서대로 `read_file`로 연다.
2. `scenes/{scene-id}/state.json`과 해당 장면 `concepts.json` 원문을 대조한다.
3. 위 7개 우선순위 및 치명 오류 항목을 점검한다.
4. `scenes/{scene-id}/review.json`을 작성하고 스키마 검증한다:
   ```powershell
   python scripts/validate_json.py --schema review --file library/<project-id>/scenes/<scene-id>/review.json
   ```
5. **결과 처리**:
   - `passed: true` → `python scripts/state_manager.py set-scene --project <project-id> --scene <scene-id> --status REVIEWED`
   - `passed: false` → `issues`에 기록된 **오류 스트립만** `comic-production` 절차로 수정·재생성 후 재검수한다. 이미 정상인 스트립은 건드리지 않는다.

## 2. 전체 작품 최종 검수 및 퍼블리시 (`REVIEWING` → `COMPLETED`)

1. 모든 장면이 `REVIEWED`가 되면 최종 세로 원고를 순서대로 묶고 `manifest.json`을 갱신한다:
   ```powershell
   python scripts/slice_and_publish.py --project <project-id>
   python scripts/check_coverage.py --project <project-id>
   python scripts/verify_images.py --project <project-id>
   ```
2. `published/`의 순차 이미지(`000001.webp`, `000002.webp`, ...)가 뷰어와 동일한 순서로 매끄럽게 이어지는지 확인한다.
3. `analysis/concepts.json`의 검증 완료 개념을 `VERIFIED`로, `analysis/coverage.json`의 `verified: true`로 업데이트한다.
4. 문제가 없으면 완료 처리:
   ```powershell
   python scripts/state_manager.py set-stage --project <project-id> --stage COMPLETED --next-action "로컬 웹툰 뷰어에서 감상 가능"
   ```

## 실패 시 행동
- 특정 장면만 수정 요청을 받았을 때는 해당 장면의 `review.json`에 사유를 기록하고 그 장면만 재생성 → 재검수 → `slice_and_publish.py` 재실행한다.
