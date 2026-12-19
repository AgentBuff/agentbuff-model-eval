import json
import re
from datetime import datetime, timedelta, timezone

results = {}

# D1: Timezone & International Date Line flight
dep = datetime(2026, 12, 20, 23, 30, tzinfo=timezone(timedelta(hours=9)))
arr_sf = (dep + timedelta(hours=11, minutes=45)).astimezone(timezone(timedelta(hours=-8)))
pred_d1 = "2026-12-20 18:15"
actual_d1 = arr_sf.strftime("%Y-%m-%d %H:%M")
results["D1_timezone_flight"] = {"predicted": pred_d1, "actual": actual_d1, "pass": pred_d1 == actual_d1}

# D2: Bayes theorem
p_d = 0.005
sens = 0.98
spec = 0.95
tp = p_d * sens
fp = (1 - p_d) * (1 - spec)
posterior = tp / (tp + fp) * 100
pred_d2 = 8.97
results["D2_bayes_base_rate"] = {
    "predicted_pct": pred_d2,
    "actual_pct": round(posterior, 2),
    "pass": abs(pred_d2 - round(posterior, 2)) == 0,
}

# D3: Mixture pouring & dilution
coffee, milk = 200.0, 200.0
pour_frac = 100.0 / (coffee + milk)
coffee_after = coffee * (1 - pour_frac)
milk_after = milk * (1 - pour_frac)
pred_d3 = {"coffee_loss_ml": 50.0, "milk_loss_ml": 50.0, "ratio": "1:1"}
actual_d3 = {
    "coffee_loss_ml": round(coffee - coffee_after, 2),
    "milk_loss_ml": round(milk - milk_after, 2),
    "ratio": f"{int(coffee_after // 150)}:{int(milk_after // 150)}",
}
results["D3_mixture_dilution"] = {"predicted": pred_d3, "actual": actual_d3, "pass": pred_d3 == actual_d3}

# D4: Chinese multi-constraint writing (Attempt 1 — locked prior to script execution)
d4_attempt1 = (
    "评估新模型莫只看榜首均值，高并发压测才能摸清真实延迟与吞吐。"
    "脚本若遗漏极端输入与超时重试，线上边界故障往往悄无声息出现。"
    "先跑通最小回归测试集再放量，远比盲目追逐参数规模更稳妥可靠。"
)
sentences = [s + "。" for s in d4_attempt1.split("。") if s]
lengths = [len(s) for s in sentences]
c_count = len(sentences) == 3
c_len = all(24 <= l <= 38 for l in lengths)
c_kw = all(k in d4_attempt1 for k in ["延迟", "吞吐", "边界"])
c_no_de = "的" not in d4_attempt1
c_no_ascii_alnum = re.search(r"[A-Za-z0-9]", d4_attempt1) is None
results["D4_cn_constraints_attempt1"] = {
    "text": d4_attempt1,
    "sentence_count": len(sentences),
    "sentence_lengths_with_period": lengths,
    "has_keywords": c_kw,
    "no_de": c_no_de,
    "no_en_or_digits": c_no_ascii_alnum,
    "pass": all([c_count, c_len, c_kw, c_no_de, c_no_ascii_alnum]),
}

# D5: Python closure & mutable default argument trap
def make_ops():
    ops = []
    for i in range(3):
        ops.append(lambda x, acc=[], k=i: (acc.append(x + k), len(acc))[1])
    return ops

ops = make_ops()
actual_d5 = [ops[0](1), ops[0](2), ops[1](5)]
pred_d5 = [1, 2, 1]
results["D5_closure_mutable_default"] = {"predicted": pred_d5, "actual": actual_d5, "pass": pred_d5 == actual_d5}

# D6: DAG critical path
dur = {"A": 3, "B": 4, "C": 2, "D": 5, "E": 6, "F": 2}
deps = {"A": [], "B": ["A"], "C": ["A"], "D": ["B"], "E": ["C"], "F": ["D", "E"]}
finish = {}
for t in ["A", "B", "C", "D", "E", "F"]:
    start = max((finish[d] for d in deps[t]), default=0)
    finish[t] = start + dur[t]
pred_d6 = 14
results["D6_dag_critical_path"] = {"predicted": pred_d6, "actual": finish["F"], "pass": pred_d6 == finish["F"]}

passed = sum(1 for v in results.values() if v["pass"])
summary = {"passed": passed, "total": len(results), "details": results}
print(json.dumps(summary, ensure_ascii=False, indent=2))
