# Studytoon — 학습 자료를 세로 스크롤 웹툰으로 만드는 Antigravity 스튜디오

임의의 학습 자료(**PDF, Markdown, TXT, DOCX**)를 핵심 개념 누락 없이 분석해 **완결된 스토리·실제 생성 이미지·한국어 말풍선이 들어간 세로 스크롤 웹툰**으로 자동 제작하고, 전용 로컬 뷰어에서 감상할 수 있는 **Antigravity 전용 워크스페이스**입니다.

## 주요 특징

- **개념 누락 없는 드라마형 웹툰**: 단순 카드뉴스나 Q&A 요약이 아니라, 원본 자료의 정의·조건·예외·수치·판례/사례를 원자 단위로 분해(`concepts.json`)한 뒤 발단~결말이 있는 웹툰 스토리로 설계합니다.
- **듀얼 이미지 생성 모드 (키 없어도 동작 / API 키 연결 시 고속 생성)**:
  - **기본 모드 (API 키 불필요)**: `.env` 설정 없이도 Antigravity 내장 `image-generator` 서브에이전트로 즉시 웹툰을 제작합니다.
  - **고속 API 모드 (선택 권장)**: `.env`에 본인의 `GEMINI_API_KEY`를 넣으면 `scripts/generate_api_image.py`(`gemini-3.1-flash-image`)를 우선 사용해 5시간 쿼터 제한 없이 빠르게 생성합니다.
- **장면 단위 저장 & 언제든 이어 만들기**: 모든 진행 상태가 `library/{project-id}/production-state.json`에 저장되어 도중에 멈추거나 새 대화를 열어도 중단된 장면부터 바로 재개됩니다.
- **로컬 전용 웹툰 뷰어 내장**: `http://127.0.0.1:8765`에서 화별 보기 / 정주행 보기 / 다크·라이트 테마 / 자동 스크롤을 지원하며, 뷰어 없이 `library/{project-id}/published/*.webp` 파일만 열어도 완전한 만화로 읽힙니다.
- **개인 정보 & 학습 자료 자동 보호**: `.env` API 키는 물론 `input/`에 넣는 개인 공부 자료와 `library/`에 생성되는 작품들이 Git 커밋에 섞이지 않도록 `.gitignore`가 기본 설정되어 있습니다.

---

## 1. 빠른 시작 (Antigravity에게 한 줄로 세팅 맡기기)

Antigravity 채팅창에 아래 문장을 그대로 붙여넣으면 클론, 패키지 설치, 환경 검증, 다음 사용법 안내까지 자동으로 완료됩니다.

```text
https://github.com/vividhyeok/change2webtoonskill.git 이 레포 클론해서 README에 적힌 Antigravity 자동 세팅 가이드대로 환경 세팅이랑 테스트까지 다 해줘. 세팅 끝나면 내가 다음에 어떻게 쓰면 되는지도 순서대로 안내해줘!
```

### 수동으로 설치하고 싶다면

- **Windows**
  ```powershell
  git clone https://github.com/vividhyeok/change2webtoonskill.git
  cd change2webtoonskill
  .\setup.bat
  python -m unittest discover -s tests -v
  ```
- **macOS / Linux**
  ```bash
  git clone https://github.com/vividhyeok/change2webtoonskill.git
  cd change2webtoonskill
  bash ./setup.sh
  python3 -m unittest discover -s tests -v
  ```

---

## 2. 🤖 Antigravity 자동 세팅 가이드 (에이전트 실행 지침)

> **이 섹션은 사용자의 요청을 받아 환경을 세팅하는 Antigravity 에이전트를 위한 실행 지침입니다.**  
> 사용자가 이 저장소 세팅을 요청하면 아래 **1~4단계**를 순서대로 수행하세요.

### Step 1. 저장소 준비 확인
- 현재 열려 있는 워크스페이스가 이미 이 저장소(`AGENTS.md`, `.agents/skills/studytoon/SKILL.md` 존재)라면 클론을 건너뜁니다.
- 아직 클론 전이라면 현재 작업 경로(또는 사용자가 지정한 경로)에 `git clone https://github.com/vividhyeok/change2webtoonskill.git`을 실행하고 클론된 폴더 기준으로 다음 단계를 실행합니다.

### Step 2. 필수 패키지 설치 및 `.env` 초안 생성
- **필수 요구사항**: Python 3.10 이상
- 운영체제에 맞춰 비대화형(non-interactive) 모드로 설치 스크립트를 실행합니다:
  - **Windows (PowerShell/CMD)**:
    ```powershell
    .\setup.bat --no-pause
    ```
  - **macOS / Linux**:
    ```bash
    bash ./setup.sh
    ```
- 이 스크립트는 `input/`, `library/` 폴더를 준비하고, `.env`가 없을 경우 `.env.example`을 복사해 빈 `.env` 파일을 생성하며, `requirements.txt`(`Pillow`, `PyMuPDF`, `jsonschema`, `python-docx`, `google-genai`)를 설치합니다.
- **보안 규칙**: 기존 `.env` 파일이 이미 있다면 절대 덮어쓰거나 내용을 읽지 마세요.

### Step 3. 파이프라인 정상 동작 검증
- 아래 자동화 테스트를 실행해 스키마 검증, 상태 관리, 이미지 조립·한글 식자·웹툰 분할 퍼블리시가 모두 `OK`인지 확인합니다.
  - **Windows**: `python -m unittest discover -s tests -v`
  - **macOS / Linux**: `python3 -m unittest discover -s tests -v`

### Step 4. 세팅 완료 후 사용자에게 반드시 안내할 사항 (필수)
세팅과 테스트가 모두 통과하면 사용자에게 아래 **4가지 안내**를 깔끔하게 정리해 전달하세요:

1. **워크스페이스 폴더 열기 확인 (가장 중요)**
   - 만약 상위 폴더에서 `git clone`을 실행해 현재 Antigravity 워크스페이스 루트가 `change2webtoonskill` 폴더가 아니라면, 반드시 Antigravity 메뉴 **`File → Open Folder...`**로 **`change2webtoonskill` 폴더 자체**를 열어야 `AGENTS.md` 규칙과 5개 웹툰 제작 스킬(`.agents/skills/`)이 자동 활성화된다고 안내하세요.
   - 이미 `change2webtoonskill` 폴더가 워크스페이스 루트로 열려 있다면 "바로 제작 요청을 하실 수 있습니다!"라고 알려주세요.
2. **Gemini API 키 설정 방법 (선택 사항)**
   - API 키를 넣지 않아도 Antigravity 내장 이미지 생성기로 바로 사용 가능하다는 점을 먼저 안내하세요.
   - 5시간 쿼터 제한 없이 더 빠르게 대량 이미지를 생성하고 싶다면 [Google AI Studio](https://aistudio.google.com/apikey)에서 API 키를 발급받아 프로젝트 폴더 안의 `.env` 파일을 직접 열어 `GEMINI_API_KEY=여기에_키_붙여넣기` 형태로 저장하면 된다고 알려주세요. *(보안상 채팅창에 API 키를 직접 입력하지 말고 `.env` 파일에 저장하도록 안내하세요.)*
3. **바로 따라 해볼 수 있는 첫 명령어 안내**
   - 샘플 자료로 첫 테스트: `"input 폴더에 있는 샘플 자료 웹툰으로 만들어 줘"`
   - 내 공부 자료로 웹툰 제작: PDF·마크다운·텍스트·DOCX 파일을 `input/` 폴더에 넣거나 채팅에 첨부한 뒤 `"이 자료 웹툰으로 만들어 줘"`
   - 중단 후 이어 만들기: `"지금 제작하던 작품 이어서 만들어 줘"`
4. **완성된 웹툰 보는 법 안내**
   - 채팅으로 `"웹툰 뷰어 실행해 줘"`라고 말하거나 `start.bat`(Mac/Linux는 `./start.sh`)을 실행하면 `http://127.0.0.1:8765` 브라우저 뷰어에서 세로 스크롤로 감상할 수 있다고 안내하세요.

---

## 3. 이미지 생성 모드 및 `.env` 설정

프로젝트 루트의 `.env` 파일(`setup` 실행 시 자동 생성)로 이미지 생성 방식을 제어합니다.

| 모드 | 설정 방법 | 동작 방식 및 특징 |
| :--- | :--- | :--- |
| **기본 내장 모드** | `.env`의 `GEMINI_API_KEY=` 비워 둠 | Antigravity 내장 `image-generator` 서브에이전트 사용 (별도 API 키 없이 즉시 사용 가능) |
| **Gemini API 고속 모드** | `.env`에 `GEMINI_API_KEY=AIza...` 입력 | `scripts/generate_api_image.py` (`gemini-3.1-flash-image`) 우선 사용 (다중 참조 이미지 지원, 빠른 연속 생성) |

> **주의**: `.env` 파일은 `.gitignore`에 등록되어 있어 Git에 올라가지 않습니다. 에이전트에게 채팅으로 키를 보내지 말고 `.env` 파일에 직접 붙여넣어 저장하세요.

---

## 4. 사용 방법 (자연어 명령어 모음)

`change2webtoonskill` 폴더를 Antigravity 워크스페이스로 연 뒤 채팅창에 자연어로 요청하면 `.agents/skills/studytoon/SKILL.md`가 자동으로 실행됩니다.

- **내 자료로 새 웹툰 만들기**
  - 공부할 파일(PDF, MD, TXT, DOCX)을 `input/` 폴더에 넣거나 채팅에 첨부한 후:
  - `"input 폴더에 있는 자료 웹툰으로 만들어 줘"` 또는 `"첨부한 자료 웹툰으로 만들어 줘"`
- **샘플로 동작 테스트해보기**
  - `"input 폴더에 있는 샘플 자료 웹툰으로 만들어 줘"` (`input/sample_shield_lesson.md` 활용)
- **제작 진행 상태 확인하기**
  - `"현재 제작 상태 알려 줘"`
- **중단된 작업 이어서 만들기 (새 채팅방에서도 가능)**
  - `"지금 제작하던 작품 이어서 만들어 줘"`
- **특정 장면만 다시 고치기**
  - `"세 번째 장면 대사가 너무 길어. 수정해 줘"`
- **로컬 웹툰 뷰어 열기**
  - `"웹툰 뷰어 실행해 줘"` (또는 `start.bat` 더블클릭 / `./start.sh` 실행 → `http://127.0.0.1:8765`)

> **제작 흐름 요약**:  
> `자료 분석(concepts.json)` → `전체 스토리·콘티 기획 먼저 제시(synopsis.md, story-bible.md, scene-plan.json)` → `캐릭터·배경 설정화 생성` → `장면 1개씩 이미지 생성·한글 말풍선 검수` → `세로 스크롤 WebP 퍼블리시(published/*.webp)`

---

## 5. 워크스페이스 구조

```text
change2webtoonskill/
├── AGENTS.md                 # Antigravity 워크스페이스 핵심 제작 규칙 (항상 자동 적용)
├── .agents/skills/           # 5개 핵심 스킬 (studytoon, source-analysis, story-design, comic-production, comic-review)
├── references/               # 웹툰 연출·스토리텔링·시각 일관성·한국어 식자 세부 가이드
├── schemas/                  # 단계별 산출물 검증용 JSON Schema 8종
├── templates/                # 스토리/콘티 템플릿 및 OS별 한글 폰트 설정 (font-config.json)
├── scripts/                  # 자동화 Python 스크립트 (문서 추출, 상태 관리, API 이미지 생성, 식자, 분할 퍼블리시)
├── viewer/                   # 로컬 전용 세로 스크롤 웹툰 뷰어 (127.0.0.1:8765)
├── input/                    # 변환할 학습 자료를 넣는 폴더 (개인 파일 Git 자동 제외, 샘플 1종 포함)
├── library/                  # 완성/제작 중 웹툰이 저장되는 폴더 (개인 작품 Git 자동 제외)
├── tests/                    # 파이프라인 자동 검증 테스트
├── .env.example              # 환경변수 템플릿 (실제 .env는 로컬 전용·Git 제외)
├── requirements.txt          # Python 필수 패키지 목록
├── setup.bat / setup.sh      # 초기 환경 자동 세팅 스크립트 (Windows / macOS·Linux)
└── start.bat / start.sh      # 로컬 웹툰 뷰어 실행 스크립트 (Windows / macOS·Linux)
```
