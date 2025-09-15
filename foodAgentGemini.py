# -*- coding: utf-8 -*-
# pip install google-genai pydantic python-dotenv
# 環境變數：GOOGLE_API_KEY=xxxxxxxxxxxxxxxx

import os
import json
from dataclasses import dataclass
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field
from dotenv import load_dotenv

from google import genai
from google.genai import types as gx

from schemas import DinnerPlanSchema, MealSchema, StepItem


from utils.secrets import get_secret

# -----------------------------
# 1) Domain models（前後端共用資料結構）
# -----------------------------
@dataclass
class Step:
    index: int
    instruction: str
    duration_min: Optional[int]
    heat_level: Optional[str]
    utensils: List[str]
    tips: Optional[str]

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
    rationale: str


# -----------------------------
# 2) Pydantic Schema（給 Gemini「結構化輸出」）
#    * Gemini 支援以 Pydantic 模型作為 response_schema
#    * 方便驗證與後續擴充
# -----------------------------
class MealSchema(BaseModel):
    name: str
    prep_time_min: int = Field(ge=0)
    calories: Optional[int] = Field(default=None, ge=0)
    ingredients: List[str]
    steps: List[StepItem] = Field(min_items=1)
    notes: Optional[str] = None


class DinnerPlanSchema(BaseModel):
    meals: List[MealSchema] = Field(min_items=1, max_items=3)
    grocery_list: List[str]
    rationale: str


# -----------------------------
# 3) AI Agent（Gemini 版本）
# -----------------------------
class DinnerAgentGemini:
    """
    用 Gemini 產生「結構化」晚餐規劃：
    - 輸入：自然語言需求 + 可選的結構化約束
    - 輸出：符合 DinnerPlanSchema 的 JSON，並轉為資料類別（DinnerPlan/Meal）
    """

    def __init__(self, model: str = "gemini-2.0-flash-001", api_key: Optional[str] = None):
        """
        model 建議：
          - 快速回應：gemini-2.0-flash-001 / gemini-1.5-flash
          - 品質優先：gemini-1.5-pro
        """
        api_key = api_key or get_secret("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError("缺少 GOOGLE_API_KEY。請在本機 .env 或 Streamlit Secrets 設定。")
        self.client = genai.Client(api_key=api_key)
        self.model = get_secret("MODEL", model)  # 允許從 Secrets 覆蓋

    # ---- Prompt 組裝 ----
    def _build_system_instruction(self) -> str:
        """
        定義 Agent 的角色與規則（可依企業/產品需求調整）
        """
        return (
            "你是一個負責晚餐規劃的 AI 智能體。"
            "務必以台灣繁體中文回覆，不得輸出任何英文或拉丁字母。"
            "輸出必須符合提供的 JSON Schema。"
            "每道料理的 steps 必須是一個物件陣列，每個物件包含："
            "index（從 1 開始）、instruction（中文具體操作）、"
            "可選的 duration_min（分鐘）、heat_level（小火/中火/大火）、"
            "utensils（工具清單）、tips（該步驟小提醒）。"
            "請在 1–3 道可在家完成的料理中，依照時間上限、飲食偏好、過敏、預算、營養等條件規劃。"
            "步驟要具體可執行、避免冗長。若條件互相衝突，請在 rationale 以中文說明取捨。"
        )

    def _build_user_payload(self, request: str, constraints: Optional[Dict[str, Any]] = None) -> str:
        """
        把自然語言與結構化參數包成 JSON（方便記錄/追蹤/重放）
        
        """
        payload = {
            "task": "Plan dinner options",
            "request": request,
            "constraints": {
                "language": "zh-TW",
                "no_english": True,
                **(constraints or {})
            }
        }
        return json.dumps(payload, ensure_ascii=False)

    # ---- 決策主流程 ----
    def plan(self, request: str, constraints: Optional[Dict[str, Any]] = None) -> DinnerPlan:
        """
        呼叫 Gemini，要求以 DinnerPlanSchema 結構輸出，並轉為資料類別
        """
        config = gx.GenerateContentConfig(
            system_instruction=self._build_system_instruction(),
            response_mime_type="application/json",  # 要求 JSON 回傳
            response_schema=DinnerPlanSchema,       # 直接用 Pydantic 模型
            temperature=0.3,                        # 降低隨機性，輸出更穩定
            max_output_tokens=2048,
        )

        contents = self._build_user_payload(request, constraints)

        resp = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=config,
        )

        # Gemini 會把 JSON 字串放在 resp.text
        raw_text = resp.text or "{}"

        # 先用 Pydantic 驗證（確保 schema 正確），再轉成 dataclass
        parsed = DinnerPlanSchema.model_validate_json(raw_text)

        meals: List[Meal] = []
        for m in parsed.meals:
            steps = [
                Step(
                    index=s.index,
                    instruction=s.instruction,
                    duration_min=s.duration_min,
                    heat_level=s.heat_level,
                    utensils=list(s.utensils),
                    tips=s.tips,
                )
                for s in m.steps
            ]
            meals.append(
                Meal(
                    name=m.name,
                    prep_time_min=m.prep_time_min,
                    calories=m.calories,
                    ingredients=list(m.ingredients),
                    steps=steps,
                    notes=m.notes,
                )
            )

        return DinnerPlan(
            meals=meals,
            grocery_list=list(parsed.grocery_list),
            rationale=parsed.rationale,
        )


