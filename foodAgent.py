# pip install openai>=1.40.0 python-dotenv
# .env 內放 OPENAI_API_KEY=xxx（或用系統環境變數）

import json
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from openai import OpenAI

# -----------------------------
# Domain models（方便你在前端或後續流程使用）
# -----------------------------
@dataclass
class Meal:
    name: str
    prep_time_min: int
    calories: Optional[int]
    ingredients: List[str]
    steps: List[str]
    notes: Optional[str] = None

@dataclass
class DinnerPlan:
    meals: List[Meal]
    grocery_list: List[str]
    rationale: str  # 模型的規劃理由（可顯示給使用者或紀錄）

# -----------------------------
# Agent：用 LLM 產生結構化決策
# -----------------------------
class DinnerAgent:
    def __init__(self, model: str = "gpt-4.1-mini"):
        self.client = OpenAI()
        self.model = model

        # JSON Schema：強制模型輸出結構化資料，避免自由文字難解析
        self.response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": "dinner_plan_schema",
                "schema": {
                    "type": "object",
                    "properties": {
                        "meals": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "name": {"type": "string"},
                                    "prep_time_min": {"type": "integer"},
                                    "calories": {"type": ["integer", "null"]},
                                    "ingredients": {
                                        "type": "array",
                                        "items": {"type": "string"}
                                    },
                                    "steps": {
                                        "type": "array",
                                        "items": {"type": "string"}
                                    },
                                    "notes": {"type": ["string", "null"]}
                                },
                                "required": ["name", "prep_time_min", "ingredients", "steps"]
                            },
                            "minItems": 1,
                            "maxItems": 3
                        },
                        "grocery_list": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "rationale": {"type": "string"}
                    },
                    "required": ["meals", "grocery_list", "rationale"],
                    "additionalProperties": False
                }
            }
        }

    def build_system_prompt(self) -> str:
        # 你可在此加入更多企業規範（成本/營養/飲食文化等）
        return (
            "You are a dinner-planning AI agent. "
            "Given user constraints, produce 1-3 dinner options that can be cooked at home. "
            "Prioritize constraints like time limit, dietary preferences, allergies, budget, and nutrition. "
            "Prefer ingredients commonly found in Taiwanese markets. "
            "Keep steps concise and executable. "
            "If a constraint conflicts, explain trade-offs in 'rationale'."
        )

    def build_user_prompt(
        self,
        request: str,
        constraints: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        request: 使用者自然語言需求
        constraints: 額外結構化約束（可選），例如：
            {
              "max_time_min": 30,
              "diet": "healthy|keto|vegetarian|vegan|pescatarian",
              "budget": "low|medium|high",
              "avoid": ["peanut", "shrimp"],
              "prefer": ["salmon", "broccoli"],
              "servings": 1
            }
        """
        base = {
            "task": "Plan dinner options",
            "request": request,
            "constraints": constraints or {}
        }
        return json.dumps(base, ensure_ascii=False)

    def plan(
        self,
        request: str,
        constraints: Optional[Dict[str, Any]] = None
    ) -> DinnerPlan:
        """
        呼叫 LLM，取得結構化菜單與採買清單
        """
        system_prompt = self.build_system_prompt()
        user_prompt = self.build_user_prompt(request, constraints)

        resp = self.client.responses.create(
            model=self.model,
            # Responses API 使用 input，多段角色訊息以 dict 陣列呈現
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            # 要求以 JSON Schema 格式輸出
            response_format=self.response_format,
        )

        # Responses API 統一從 output_text/parsed 取資料（SDK 會處理轉換）
        # 為確保兼容性，這裡優先嘗試 parsed，fallback 到 text 再做 json.loads
        content: Dict[str, Any]
        if hasattr(resp, "output") and getattr(resp, "output", None):
            # 新 SDK：可從 .output[0].content[0].parsed 取得
            parsed = None
            try:
                parts = resp.output  # type: ignore[attr-defined]
                for p in parts:
                    for c in getattr(p, "content", []):
                        if hasattr(c, "parsed") and c.parsed:
                            parsed = c.parsed
                            break
                    if parsed:
                        break
            except Exception:
                parsed = None

            if parsed is not None:
                content = parsed  # 已是 dict
            else:
                # 後備：抓純文字再 json.loads
                text = getattr(resp, "output_text", None) or ""
                content = json.loads(text)
        else:
            # 更舊/保險路徑
            text = getattr(resp, "output_text", None) or ""
            content = json.loads(text)

        # 轉換為資料類別
        meals: List[Meal] = []
        for m in content["meals"]:
            meals.append(
                Meal(
                    name=m["name"],
                    prep_time_min=m["prep_time_min"],
                    calories=m.get("calories"),
                    ingredients=m["ingredients"],
                    steps=m["steps"],
                    notes=m.get("notes")
                )
            )

        plan = DinnerPlan(
            meals=meals,
            grocery_list=content["grocery_list"],
            rationale=content["rationale"]
        )
        return plan


# -----------------------------
# Demo（你可在自己的程式呼叫）
# -----------------------------
if __name__ == "__main__":
    agent = DinnerAgent(model="gpt-4.1-mini")

    user_request = "我今天想吃健康一點，且 30 分鐘內能煮好；不吃牛，預算中等。"
    constraints = {
        "max_time_min": 30,
        "diet": "healthy",
        "budget": "medium",
        "avoid": ["beef"],
        "prefer": ["salmon", "tofu"],
        "servings": 1
    }

    plan = agent.plan(user_request, constraints)

    # 以下為輸出格式示例（你可改為回傳 JSON/渲染 UI）
    print("=== 規劃理由 (rationale) ===")
    print(plan.rationale)
    print("\n=== 餐點（meals）===")
    for i, meal in enumerate(plan.meals, 1):
        print(f"{i}. {meal.name}（約 {meal.prep_time_min} 分鐘）")
        if meal.calories is not None:
            print(f"   熱量：約 {meal.calories} kcal")
        print("   材料：", ", ".join(meal.ingredients))
        print("   步驟：")
        for step in meal.steps:
            print("   -", step)
        if meal.notes:
            print("   備註：", meal.notes)
        print()

    print("=== 採買清單（grocery_list）===")
    for item in plan.grocery_list:
        print("-", item)
