"""[공항봇 변경] MCP 서버 — 짐싸기 도우미가 쓰는 도구 세 개 (FastMCP)

   기준 코드의 «메모» 도구 세 개를 공항 짐싸기 주제에 맞게 바꿨습니다.
   9주차 mcp_test/mcp_server.py 와 같은 모양 — @mcp.tool 을 붙이면 MCP 도구가 됩니다.

       도구           하는 일                                       승인
       battery_wh     보조배터리 mAh → Wh 계산 + 기내 반입 판정 (계산)   필요 없음
       list_packing   짐 체크리스트 보기 (읽기)                        필요 없음
       add_packing    짐 체크리스트에 물건 하나 추가 (쓰기)             ⏸ 필요 — bot_graph.DANGEROUS

   ★ 왜 battery_wh 는 RAG 가 아니라 도구인가
     자료에는 «Wh = mAh × 전압 ÷ 1000» 공식과 예시 몇 개만 있다. 소형 모델(gemma3:4b)에게
     곱셈 · 나눗셈을 맡기면 틀리기 쉬우므로(실측 — README 6번 «37Wh 기준» 오답), 계산은 코드가 정확히 한다.

   ★ 승인(interrupt)은 이 서버가 아니라 봇 그래프(bot_graph.py 의 tools 노드)에서 겁니다.

   짐 목록은 이 폴더의 packing.json 에 저장됩니다 (없으면 처음 쓸 때 만들어집니다 · GitHub 에 올리지 않음).

  ⚠️ 이 파일은 직접 실행하지 않습니다. bot_graph.py 가 자식 프로세스로 띄우고, 끝나면 종료합니다.
  ⚠️ 이 파일에서는 print() 를 쓰지 않습니다 — stdio 전송은 표준출력이 곧 통신 통로입니다 (9주차).
"""

import json
from datetime import datetime
from pathlib import Path

from fastmcp import FastMCP

PACKING = Path(__file__).with_name("packing.json")

# 국토교통부 기준 (2026-04-20 시행) — my_data/보조배터리_전자기기.md 와 같은 값
LIMIT_WH = 160      # 1개당 기내 반입 상한
MAX_COUNT = 2       # 1인당 개수 상한

mcp = FastMCP("airport-packing")


# ── 계산 도구 ─────────────────────────────────────────────────────
@mcp.tool
def battery_wh(mah: int, voltage: float | None = None) -> str:
    """보조배터리 용량(mAh)을 Wh 로 계산하고 비행기 기내 반입이 되는지 알려 준다.
    mah 는 보조배터리에 적힌 mAh 숫자(예: 20000), voltage 는 전압(모르면 비워 둔다 — 3.7V 로 계산)이다."""
    # [실측 후 수정 12-04] llama3.2:3b 가 전압을 모를 때 voltage=None 을 넣어 «validation error» 가 났다.
    #   프롬프트(TOOL_SYSTEM)로 «넣지 마라» 고 해도 소형 모델은 지키지 않으므로, 도구 쪽에서 None 을 받아 기본값으로 바꾼다.
    if voltage is None:
        voltage = 3.7
    if mah <= 0 or voltage <= 0:
        return "mAh 와 전압은 0보다 커야 합니다."
    wh = mah * voltage / 1000
    calc = f"{mah:,}mAh × {voltage}V ÷ 1000 = {wh:.1f}Wh"
    if wh <= LIMIT_WH:
        verdict = (f"1개당 {LIMIT_WH}Wh 이하라서 기내 반입 가능합니다 "
                   f"(1인당 최대 {MAX_COUNT}개 · 위탁 수하물은 불가 · 기내 사용 · 충전 금지).")
    else:
        verdict = f"{LIMIT_WH}Wh 를 넘어서 기내 · 위탁 모두 반입할 수 없습니다."
    return f"{calc} → {verdict} (기준: 국토교통부 2026-04-20 시행)"


# ── 짐 체크리스트 (읽기 · 쓰기) ────────────────────────────────────
def _load() -> list[dict]:
    if not PACKING.exists():
        return []
    return json.loads(PACKING.read_text(encoding="utf-8"))


def _save(items: list[dict]) -> None:
    PACKING.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


@mcp.tool
def list_packing() -> str:
    """짐 체크리스트(챙길 물건 목록)를 번호와 함께 보여 준다."""
    items = _load()
    if not items:
        return "짐 체크리스트가 비어 있습니다."
    return "\n".join(f"{i['id']}. {i['item']}  ({i['at']})" for i in items)


@mcp.tool
def add_packing(item: str) -> str:
    """짐 체크리스트에 챙길 물건 하나를 추가한다. item 은 물건 이름이다(예: 여권)."""
    items = _load()
    new_id = max((i["id"] for i in items), default=0) + 1
    items.append({"id": new_id, "item": item, "at": datetime.now().strftime("%m-%d %H:%M")})
    _save(items)
    return f"짐 체크리스트 {new_id}번에 추가했습니다: {item}"


if __name__ == "__main__":
    mcp.run(show_banner=False)
