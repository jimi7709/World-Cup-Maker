# 이상형 월드컵 (Ideal Type World Cup)

이해를 돕기 위해 AI로 생성한 파일입니다.

Python Streamlit과 MariaDB를 사용하여 만든 이상형 월드컵 서비스입니다.
사용자가 직접 월드컵을 생성하고, 공유하며, 랭킹을 확인할 수 있습니다.

##  폴더 구조

```
worldCupMaker/
├── .env.example          # DB 설정 예시 파일
├── .env                  # 실제 DB 설정 (사용자 생성 필요)
├── requirements.txt      # 파이썬 의존성 목록
├── schema.sql            # MariaDB 테이블 생성 SQL
├── Home.py               # 메인 홈페이지 (월드컵 목록)
├── db.py                 # DB 연결 모듈 (SQLAlchemy)
├── repo.py               # DB 데이터 처리/쿼리 로직
├── utils.py              # 파일 저장, 유틸리티 함수
├── assets/               # 정적 리소스 (placeholder.png 등)
├── uploads/              # 업로드된 이미지 저장소 (자동 생성)
└── pages/
    ├── 1_Create_Worldcup.py  # 월드컵 생성 페이지
    ├── 2_Start_Game.py       # 게임 진행 페이지
    ├── 3_Result.py           # 결과/댓글 페이지
    └── 4_Ranking.py          # 랭킹/통계 페이지
```

##  실행 방법 (처음부터 완벽 재현)

### 1. 데이터베이스 준비 (MariaDB)
1.  **MariaDB** 설치 및 실행.
2.  **HeidiSQL** 등의 도구로 접속.
3.  새 데이터베이스 생성 (예: `worldcup_db`).
    ```sql
    CREATE DATABASE worldcup_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    ```
4.  만들어진 DB를 선택한 후, 프로젝트 폴더의 `schema.sql` 내용을 복사하여 쿼리 실행 탭에서 실행(F9)합니다.
    *   `worldcups`, `items`, `game_sessions`, `match_history`, `comments` 테이블이 생성되었는지 확인합니다.

### 2. 환경 변수 설정
1.  `.env.example` 파일을 복사하여 `.env` 파일 생성.
2.  `.env` 파일을 열어 본인의 DB 접속 정보 입력.
    ```ini
    DB_HOST=127.0.0.1
    DB_PORT=3306
    DB_USER=root
    DB_PASSWORD=내비밀번호
    DB_NAME=worldcup_db
    ```

### 3. 프로젝트 실행
터미널(CMD/PowerShell)을 열고 프로젝트 폴더로 이동 후:

1.  **필요 라이브러리 설치**
    ```bash
    pip install -r requirements.txt
    ```

2.  **앱 실행**
    ```bash
    streamlit run Home.py
    ```
3.  브라우저가 열리면 성공! (기본 주소: `http://localhost:8501`)

##  테이블 구조 상세

*   **worldcups**: 월드컵의 기본 정보 (제목, 설명, 썸네일 경로).
*   **items**: 각 월드컵에 속한 후보들. `worldcup_id`로 연결됩니다. 이미지는 `uploads/` 폴더에 저장되고, DB에는 경로만 저장됩니다.
*   **game_sessions**: 사용자가 게임을 시작할 때마다 생성되는 세션. 진행 상태(`PLAYING`/`FINISHED`)와 현재 라운드 정보를 가집니다.
    *   `winner_id`: 최종 우승자가 결정되면 기록됩니다.
*   **match_history**: 모든 1:1 대결 기록. 게임을 멈추고 다시 들어와도 이 기록을 통해 진행 상황을 복구합니다.
    *   `round_no`: 16강, 8강 등의 라운드 정보.
    *   `winner_item_id`: 승자가 결정되면 업데이트됩니다.
*   **comments**: 결과 페이지의 응원 한마디.

##  주요 로직 설명

### 토너먼트 진행 및 DB 복원
*   **게임 시작**: 후보 수가 N명일 때, 가능한 강수(2, 4, 8..) 중 하나를 선택합니다. 후보들은 랜덤 셔플되어 대진표(`match_history`)가 DB에 생성됩니다.
*   **진행 유지**: Streamlit은 사용자가 버튼을 누를 때마다 코드를 재실행합니다. `session_state`나 `query_params`에 있는 `game_id`를 이용해 DB에서 현재 진행 중인 매치를 불러와 보여줍니다. 따라서 **새로고침을 해도 DB 기록을 읽어오므로 게임이 유지됩니다.**
*   **라운드 종료**: 한 라운드의 모든 매치가 끝나면, 승자들을 모아 다음 라운드(예: 8강 -> 4강)의 대진표를 자동으로 생성합니다.

### 통계 계산 방식 (랭킹)
*   **우승비율**: (우승 횟수 / 전체 게임 종료 수) * 100
*   **승률**: (1:1 대결 승리 횟수 / 전체 1:1 대결 참가 횟수) * 100
*   정확한 통계를 위해 집계 테이블 없이 실시간으로 `game_sessions`와 `match_history`를 조회하여 계산합니다.

##  Streamlit 핵심 개념 (초보자용)
*   **pages 라우팅**: `pages/` 폴더 안의 파일들은 자동으로 사이드바 메뉴가 됩니다.
*   **st.session_state**: 브라우저 탭이 유지되는 동안 변수를 저장합니다. 하지만 새로고침(F5) 하면 초기화되므로, 중요한 진행 정보(게임 ID)는 **URL Query Parameter**(`?game_id=...`)나 **DB**에 저장해야 안전합니다.
*   **File Upload**: `st.file_uploader`는 파일을 바이트로 받아옵니다. 이를 `utils.py`에서 물리 파일(uploads 폴더)로 저장하고 경로만 DB에 남기는 방식을 사용했습니다.
