# renderers.py
from typing import List
from foodAgentGemini import DinnerPlan, Meal, Step  # or自行調整 import 路徑

def print_plan(plan: DinnerPlan):
    print("=== 規劃理由 ===")
    print(plan.rationale)
    print("\n=== 餐點 ===")
    for i, meal in enumerate(plan.meals, 1):
        print(f"{i}. {meal.name}（約 {meal.prep_time_min} 分鐘）")
        if meal.calories is not None:
            print(f"   熱量：約 {meal.calories} 大卡")
        print("   材料：", ", ".join(meal.ingredients))
        print("   步驟：")
        for step in meal.steps:
            # 自動帶 index、可用時顯示火候/時間/工具/提醒
            meta = []
            if step.heat_level:
                meta.append(step.heat_level)
            if step.duration_min is not None:
                meta.append(f"約 {step.duration_min} 分鐘")
            if step.utensils:
                meta.append("工具：" + "、".join(step.utensils))
            meta_text = f"（{'，'.join(meta)}）" if meta else ""
            print(f"   {step.index}. {step.instruction}{meta_text}")
            if step.tips:
                print(f"      小提醒：{step.tips}")
        if meal.notes:
            print("   備註：", meal.notes)
        print()

    print("=== 採買清單 ===")
    for item in plan.grocery_list:
        print("-", item)
