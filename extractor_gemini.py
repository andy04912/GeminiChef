# extractor_gemini.py
import os, json, re
from typing import Optional
from dotenv import load_dotenv
from pydantic import ValidationError
from google import genai
from google.genai import types as gx
from constraints_schema import ConstraintsSchema

class ConstraintsExtractorGemini:
    """
    從自然語言抽取 constraints：
    - mode="strict": 只抽「明確提到」的條件，其餘為 None/空陣列（不亂猜）
    - mode="smart" : 允許在沒明講時「合理推斷」常見預設（例如 budget=medium）
    """

    def __init__(self, model: str = "gemini-2.0-flash-001", api_key: Optional[str] = None):
        load_dotenv()
        api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError("缺少 GOOGLE_API_KEY。")
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def _system(self, mode: str) -> str:
        base = (
            "你是約束抽取器。從使用者中文描述中萃取結構化條件，"
            "輸出只包含定義於 schema 的欄位，其他一律不要輸出。"
            "避免英文字母，食材用台灣常見中文名稱。"
        )
        if mode == "strict":
            base += " 未明確提到的欄位請維持為 null 或空陣列，不要自行猜測或補值。"
        else:
            base += " 若未明確提到，可在合理範圍給出常見預設（例如預算=medium）。"
        return base

    def extract(self, request: str, mode: str = "strict") -> ConstraintsSchema:
        config = gx.GenerateContentConfig(
            system_instruction=self._system(mode),
            response_mime_type="application/json",
            response_schema=ConstraintsSchema,
            temperature=0.2 if mode == "strict" else 0.5,
            max_output_tokens=1024,
        )

        # 你也能帶 domain hints（可選）
        payload = {
            "request": request,
            "hints": {
                "diet_keywords": ["素", "全素", "奶蛋素", "吃魚", "清淡", "健康", "低碳", "生酮"],
                "time_keywords": ["分鐘", "半小時", "快速", "簡單"],
                "budget_keywords": ["便宜", "平價", "中等", "高級"]
            },
            "mode": mode
        }

        resp = self.client.models.generate_content(
            model=self.model,
            contents=json.dumps(payload, ensure_ascii=False),
            config=config,
        )

        raw = resp.text or "{}"
        try:
            return ConstraintsSchema.model_validate_json(raw)
        except ValidationError as e:
            # 兜底：輸出空的 schema，避免整個流程中斷
            return ConstraintsSchema()
