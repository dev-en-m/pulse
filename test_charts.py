from charts import choose_chart

CASES = {
    "one number":       (["total_hours"], [[7184.5]]),
    "hours per day":    (["day", "hours"], [["2026-12-01", 310.2], ["2026-12-02", 298.7]]),
    "hours per person": (["id", "name", "hours"], [[4, "dina", 57.1], [1, "asha", 44.4]]),
    "many people":      (["name", "hours"], [[f"worker_{i}", 1.0] for i in range(40)]),
    "two numbers":      (["users", "hours"], [[1489, 9000.5]]),
    "one winner":       (["day", "productive_hours"], [["2026-12-06", 3172.8]]),
}

for name, (columns, rows) in CASES.items():
    print(f"{name:17} → {choose_chart(columns, rows)['type']}")