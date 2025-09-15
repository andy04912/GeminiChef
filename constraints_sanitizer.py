# constraints_sanitizer.py
from constraints_schema import ConstraintsSchema

_MEAT_WORDS = {"beef","pork","chicken","lamb","bacon","ham","turkey"}
_SEAFOOD_WORDS = {"fish","salmon","tuna","shrimp","prawn","crab","clam","oyster","squid","octopus"}

def sanitize_constraints(c: ConstraintsSchema) -> ConstraintsSchema:
    # diet 與 prefer/avoid 衝突處理（簡化示範）
    if c.diet:
        d = c.diet.lower()
        if d in {"vegetarian","vegan"}:
            # 移除肉/海鮮偏好
            c.prefer = [x for x in c.prefer if x.lower() not in (_MEAT_WORDS | _SEAFOOD_WORDS)]
            # 若沒特別 avoid 牛，幫忙加入（僅示範，可依需求移除）
            if "beef" not in {a.lower() for a in c.avoid}:
                c.avoid.append("beef")
        elif d == "pescatarian":
            # 移除肉類偏好，保留海鮮
            c.prefer = [x for x in c.prefer if x.lower() not in _MEAT_WORDS]
    # 去重、去空白
    c.avoid = sorted({x.strip() for x in c.avoid if x.strip()})
    c.prefer = sorted({x.strip() for x in c.prefer if x.strip()})
    return c
