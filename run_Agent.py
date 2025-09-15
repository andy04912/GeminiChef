# run_agent.py
# 用法：
#   python run_agent.py -r "我想吃清爽，30 分鐘內完成，不吃牛，預算中等，我喜歡豆腐"
#   （可選）帶參數覆蓋條件，例如：
#   python run_agent.py -r "今晚想吃健康" --max-time 25 --diet vegetarian --avoid beef --prefer tofu,salmon --json

import argparse
import json
from dataclasses import asdict
from typing import Optional

from dotenv import load_dotenv

from foodAgentGemini import DinnerAgentGemini  # 你前一步建立的 V2 版本
from renderers import print_plan  # 上一步提供的列印器（把物件化步驟漂亮輸出）


from yaspin import yaspin

def _csv_list(s: Optional[str]):
    if not s:
        return []
    return [x.strip() for x in s.split(",") if x.strip()]


def main():
    load_dotenv()  # 允許用 .env 提供 GOOGLE_API_KEY

    p = argparse.ArgumentParser(description="Dinner Agent Runner (Gemini, v2 steps schema)")
    p.add_argument("-r", "--request", required=True, help="自然語言需求，例如：我想吃清爽，30 分鐘內完成，不吃牛")
    p.add_argument("--max-time", type=int, help="時間上限（分鐘）")
    p.add_argument("--diet", choices=["healthy", "vegetarian", "vegan", "pescatarian", "keto"], help="飲食型態")
    p.add_argument("--budget", choices=["low", "medium", "high"], help="預算")
    p.add_argument("--avoid", help="避免食材（逗號分隔）例如：beef, peanut")
    p.add_argument("--prefer", help="偏好食材（逗號分隔）例如：tofu, salmon")
    p.add_argument("--servings", type=int, help="人數")
    p.add_argument("--model", default="gemini-2.0-flash-001", help="Gemini 模型名稱")
    p.add_argument("--json", action="store_true", help="以 JSON 輸出（適合前端或調試）")
    args = p.parse_args()

    # 根據參數組 constraints（未指定就不帶，交給模型自由規劃）
    constraints = {
        "max_time_min": args.max_time,
        "diet": args.diet,
        "budget": args.budget,
        "avoid": _csv_list(args.avoid),
        "prefer": _csv_list(args.prefer),
        "servings": args.servings,
    }
    # 去掉 None / 空陣列
    constraints = {k: v for k, v in constraints.items() if v not in (None, [], "")}

    agent = DinnerAgentGemini(model=args.model)
    with yaspin(text="", color="cyan") as spinner:
        plan = agent.plan(request=args.request, constraints=(constraints or None))
        spinner.ok("✅ ")
    # plan = agent.plan(request=args.request, constraints=(constraints or None))

    if args.json:
        # dataclass -> dict -> JSON（方便串前端）
        print(json.dumps(asdict(plan), ensure_ascii=False, indent=2))
    else:
        # 漂亮列印（人看用）
        print_plan(plan)


if __name__ == "__main__":
    main()
