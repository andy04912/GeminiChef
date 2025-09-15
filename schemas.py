# schemas.py
from typing import List, Optional, Literal
from pydantic import BaseModel, Field

class StepItem(BaseModel):
    index: int = Field(ge=1, description="步驟編號，從 1 開始")
    instruction: str = Field(description="中文具體操作指示")
    duration_min: Optional[int] = Field(default=None, ge=0, description="此步驟大約花費的時間（分鐘）")
    heat_level: Optional[Literal["小火", "中火", "大火"]] = Field(default=None, description="加熱火候")
    utensils: List[str] = Field(default_factory=list, description="此步驟需要的工具（如 平底鍋、烤箱）")
    tips: Optional[str] = Field(default=None, description="此步驟小提醒或避免失敗要點")

class MealSchema(BaseModel):
    name: str
    prep_time_min: int = Field(ge=0)
    calories: Optional[int] = Field(default=None, ge=0)
    ingredients: List[str]
    steps: List[StepItem] = Field(min_items=1)
    notes: Optional[str] = None

class DinnerPlanSchema(BaseModel):
    format_version: str = Field(default="v2", description="方便前後端做版本控管")
    meals: List[MealSchema] = Field(min_items=1, max_items=3)
    grocery_list: List[str]
    rationale: str
