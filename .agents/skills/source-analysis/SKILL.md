---
name: source-analysis
description: >-
  학습 자료(PDF, 텍스트, 마크다운, DOCX 등)를 분석해 모든 개념, 정의, 조건, 예외,
  수치, 공식, 사례, 판례를 누락 없이 원자적 학습 요소(concepts.json)로 구조화할 때 사용한다.
---

# Source Analysis — 학습 자료 완전 분석

## 입력
- `library/{project-id}/source/`에 보관된 원본 학습 자료 (절대 삭제·덮어쓰기 금지)

## 출력
- `library/{project-id}/analysis/extracted/` (스크립트 추출 텍스트 및 표/이미지 페이지 PNG)
- `library/{project-id}/analysis/concepts.json` (`schemas/concepts.schema.json` 준수)

## 수행 절차

1. **원본 추출 실행**
   ```powershell
   python scripts/extract_source.py --project <project-id>
   ```
   - 긴 자료는 스크립트가 페이지/청크 단위로 분할 저장한다. 한 번에 전체를 읽지 말고 청크 파일(`chunk_001.txt`, ...)을 순서대로 읽는다.
   - PDF에 표·도표·이미지가 감지되어 렌더링된 페이지 PNG(`page_001.png` 등)가 있으면 `read_file`로 직접 시각 확인해 표/도표 안의 정보도 빠짐없이 추출한다.

2. **원자적 학습 요소 분해**
   - 단순 요약이나 임의 축소를 금지한다.
   - 서로 다른 개념, 정의, 적용 조건, 예외, 숫자·비율·기한, 공식, 사례·판례, 교수자 강조점을 각각 고유 ID(`C001`, `C002`, ...)로 분리한다.
   - 중복 설명만 통합하고, 서로 다른 정보는 생략하지 않는다.
   - 원문에 없는 사실을 임의로 추가하지 않는다.
   - 원문 자체가 불명확하거나 모순되는 부분은 `ambiguities` 배열에 위치와 내용을 별도 기록한다.

3. **JSON 작성 및 검증**
   - `library/{project-id}/analysis/concepts.json`을 작성한다.
   - 모든 항목에 `id`, `name`, `exact_content`, `source_quote`, `source_location`, `conditions`, `exceptions`, `examples`, `prerequisites`, `scene_ids: []`, `status: "UNMAPPED"`를 채운다.
   - 스키마 검증 실행:
     ```powershell
     python scripts/validate_json.py --schema concepts --file library/<project-id>/analysis/concepts.json
     ```

4. **상태 갱신**
   ```powershell
   python scripts/state_manager.py set-stage --project <project-id> --stage SOURCE_ANALYZED --next-action "전체 스토리 및 장면 계획 설계"
   ```

## 실패 시 행동
- PDF가 스캔 이미지 전용이어서 텍스트 추출이 비어 있으면 `extract_source.py`가 생성한 페이지 PNG를 `read_file`로 직접 읽어 분석한다.
- 스키마 검증이 실패하면 누락 필드를 보완한 뒤 재검증하며, 통과 전에는 `SOURCE_ANALYZED`로 전환하지 않는다.
