from typing import List, Optional
from pydantic import BaseModel, Field

class ConstraintsSchema(BaseModel):
    max_time_min: Optional[int] = Field(default=None, ge=1, description="料理時間上限（分鐘）")
    diet: Optional[str] = Field(default=None, description="healthy/vegetarian/vegan/pescatarian 等")
    budget: Optional[str] = Field(default=None, description="low/medium/high")
    avoid: List[str] = Field(default_factory=list, description="避免食材，例如 beef, peanut")
    prefer: List[str] = Field(default_factory=list, description="偏好食材，例如 salmon, tofu")
    servings: Optional[int] = Field(default=None, ge=1, description="人數")