"""✏️ 내 데이터 봇 설정 — 미니 프로젝트에서는 **이 파일 하나만** 고칩니다

   이 봇(bot_graph.py · slack_agent_bot.py)은 «무엇을 찾아 답하는 봇인가» 를 전부 여기서 읽습니다.
   기본값은 학칙 봇(10주차 학칙.pdf 전체)입니다. 내 데이터 봇으로 바꾸는 순서:

     ① 내 문서를  my_data/  폴더에 넣는다             (PDF · MD · TXT · CSV — 10주차 2교시 «형식»)
     ② python build_my_index.py                      → index_my/ 가 생긴다 (임베딩 · 저장)
     ③ 아래 «✏️» 표시 값을 내 주제로 바꾼다            (INDEX · TOPIC · 예시 질문 · 문서 이름 …)
     ④ python bot_graph.py                           → 터미널에서 먼저 확인
     ⑤ python slack_agent_bot.py                     → 슬랙에서

   ★ 10 · 12주차에 이미 만든 인덱스가 있으면 ① ② 를 건너뛰고 INDEX 에 그 폴더 경로만 적어도 됩니다.
     단, 그 인덱스를 만든 임베딩 모델과 .env 의 EMBED_MODEL 이 같아야 합니다 (다르면 차원이 달라 검색이 깨집니다).

  ⚠️ 아래 글자 안에 중괄호 { } 를 쓰지 마세요 — 프롬프트 틀(ChatPromptTemplate)이 변수로 읽습니다.
"""

import os
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ── ✏️ ① 인덱스 — 어느 폴더의 벡터 인덱스를 읽나 (이 폴더 기준 경로) ─────────────
#    [공항봇 변경] 학칙 인덱스(index_pdf) → 내 자료로 만든 index_my
#    index_my/ 는 python build_my_index.py 를 돌리면 생깁니다.
INDEX = os.getenv("BOT_INDEX", "index_my")
INDEX_DIR = (HERE / INDEX).resolve()

# ── ✏️ ② 무엇을 하는 봇인가 ──────────────────────────────────────────────
USE_RAG = True   # 문서에서 찾아 답하는 갈래 (② Agentic RAG)
USE_MCP = True   # [공항봇 변경] MCP 도구 필수(12-01) — battery_wh · list_packing · add_packing (mcp_server.py)

BOT_INTRO = "공항 짐싸기 도우미"                  # 도움말 · 사용법 첫 줄
TOPIC = "짐싸기"                                  # 분류 갈래 이름 («도구» «도움말» «일반» 과 겹치면 안 됨)
# 분류 기준 — 이 설명에 맞는 질문만 검색 갈래로 간다. 범위(기내·위탁·한국 입국 면세)를 분명히 적었다
TOPIC_DESC = ("비행기 기내 반입 · 위탁 수하물 규정(보조배터리 · 액체류 · 칼 · 가위 · 라이터 · 전자담배 등)이나 "
              "한국 입국 면세 한도(술 · 담배 · 향수 · 800달러)를 찾아봐야 답할 수 있는 질문")
# 분류 예시 — 일부러 구어체 · 줄임말을 섞었다 (12주차 «헷갈리는 예시일수록 좋다»)
TOPIC_EXAMPLES = [
    "보배 몇 개까지 들고 탈 수 있어?",
    "고데기 캐리어에 넣어도 돼?",
    "위스키 몇 병까지 면세야?",
]
DOC_NAME = "공항 반입 규정 자료"                  # 프롬프트 속 «어디에서 찾나» · «…에서 찾지 못했습니다»
# 재작성(rewrite) 때 쓰게 할 낱말 — 자료 속 제목에 쓰인 공식 용어
REWRITE_HINT = "규정 용어(보조배터리·기내 반입·위탁 수하물·액체류·면세 한도 등)"
REWRITE_EXAMPLE = "'보배 부쳐도 돼?' → '보조배터리를 위탁 수하물로 보낼 수 있나요?'"
CITE_EXAMPLE = "보조배터리 개수와 용량 · 보조배터리_전자기기.md"   # my_data 의 «## 제목 · 파일 이름» 모양
TOPIC_HELP = "보조배터리 · 액체류 · 칼 · 가위 · 라이터 같은 짐이 기내나 위탁으로 되는지, 한국 입국 면세 한도를 물으면 공식 자료에서 찾아 출처와 함께 답합니다"

# 터미널 데모 질문 — (스레드, 질문). 같은 스레드에서 «그럼 …» 으로 이어 묻는 줄이 핵심 (① 기억 확인)
#   ※ contextualize 는 질문에 «그럼 · 그거 · 거기 · 아까» 가 있을 때만 앞 대화를 붙여 질문을 다시 쓴다
DEMO = [
    ("thread-A", "보조배터리는 기내에 몇 개까지 들고 탈 수 있나요?"),
    ("thread-A", "그럼 위탁 수하물로 부치는 건 돼요?"),
    ("thread-B", "화장품 150ml짜리는 기내에 가져가도 돼?"),
    ("thread-C", "안녕하세요!"),
    ("thread-C", "대한항공 위탁 수하물 무게 제한이 몇 kg이에요?"),   # 자료에 없는 질문 — «찾지 못했습니다» 를 기대
    ("thread-D", "20000mAh 보조배터리 몇 Wh야? 기내 돼?"),           # MCP 도구 battery_wh (계산 · 승인 없음)
    ("thread-D", "짐 목록에 여권 추가해줘"),                          # MCP 도구 add_packing — ⏸ 승인 요청
    ("thread-D", "내 짐 목록 보여줘"),                                # MCP 도구 list_packing (읽기 · 승인 없음)
]


# ── 출처 한 줄 — 슬랙 답 아래 «📚 근거» 에 쓰인다 (10주차 metadata 의 회수) ───────────
def source_label(doc) -> str:
    """metadata 로 «어디서 왔나» 한 줄을 만든다.

    학칙 인덱스(10주차 build_index.py): article «제29조(제적)» · page
    내 데이터 인덱스(build_my_index.py): title(문서 제목 · CSV 첫 칸) · page(PDF 쪽) · row(CSV 행)
    """
    m = doc.metadata
    head = m.get("article") or m.get("title") or m.get("chapter") or ""
    where = m.get("source", "?")
    if "page" in m:
        where += f" p.{m['page']}"
    if "row" in m:
        where += f" 행{m['row']}"
    return f"{head} · {where}" if head else where


# ─────────────────────────────────────────────────────────────────────────
# ✏️ 예시 — 내 데이터 봇으로 바꾼 모습 (주석을 풀고 위 값 대신 쓰세요)
#
# INDEX = os.getenv("BOT_INDEX", "index_my")
# INDEX_DIR = (HERE / INDEX).resolve()
# BOT_INTRO = "동아리 안내 봇"
# TOPIC = "동아리"
# TOPIC_DESC = "우리 동아리의 회칙 · 모임 일정 · 회비 · 장비 대여 규칙을 찾아봐야 답할 수 있는 질문"
# TOPIC_EXAMPLES = ["회비 얼마야?", "카메라 빌리려면 어떻게 해?", "정기 모임 언제야?"]
# DOC_NAME = "동아리 자료"
# REWRITE_HINT = "회칙 용어(회비·정기모임·장비대여·가입·탈퇴 등)"
# REWRITE_EXAMPLE = "'돈 언제 내?' → '회비 납부 기한은 언제인가요?'"
# CITE_EXAMPLE = "회칙.md"
# TOPIC_HELP = "회칙 · 일정 · 회비 · 장비 대여를 물으면 동아리 자료에서 찾아 출처와 함께 답합니다"
# DEMO = [("thread-A", "회비는 얼마예요?"), ("thread-A", "그럼 그거 언제까지 내요?"), ("thread-B", "안녕!")]
