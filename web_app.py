# src/web_app.py
import streamlit as st
from foodAgentGemini import DinnerAgentGemini
from renderers import print_plan  # 這是 CLI 用的，不過我們可以自己渲染

# 建立 Agent
agent = DinnerAgentGemini()

st.set_page_config(page_title="AI 大廚", layout="wide")

st.title("🍳 AI 大廚")
st.markdown("輸入你的需求，讓 AI 幫你生成一份完整的晚餐計畫！")

# 使用者輸入
request = st.text_area("輸入需求", "我想吃清爽，30 分鐘內完成，不吃牛肉，我喜歡豆腐")

# 按鈕觸發
if st.button("生成晚餐計劃"):
    with st.spinner("正在規劃中..."):
        plan = agent.plan(request)

    # 顯示規劃理由
    st.subheader("📌 規劃理由")
    st.write(plan.rationale)

    # 顯示每道餐點
    st.subheader("🍽️ 餐點")
    for meal in plan.meals:
        with st.expander(f"{meal.name}（約 {meal.prep_time_min} 分鐘）", expanded=True):
            if meal.calories:
                st.markdown(f"- 熱量：約 **{meal.calories} 大卡**")
            st.markdown("**材料：** " + "、".join(meal.ingredients))

            st.markdown("**步驟：**")
            for step in meal.steps:
                meta = []
                if step.heat_level:
                    meta.append(step.heat_level)
                if step.duration_min is not None:
                    meta.append(f"約 {step.duration_min} 分鐘")
                if step.utensils:
                    meta.append("工具：" + "、".join(step.utensils))
                meta_text = f"（{'，'.join(meta)}）" if meta else ""
                st.markdown(f"{step.index}. {step.instruction} {meta_text}")
                if step.tips:
                    st.info(f"💡 小提醒：{step.tips}")

            if meal.notes:
                st.warning("📌 備註：" + meal.notes)

    # 顯示採買清單
    st.subheader("🛒 採買清單")
    st.markdown("\n".join([f"- {item}" for item in plan.grocery_list]))
