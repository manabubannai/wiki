#!/usr/bin/env python3
"""
Generate topic pages by scanning all daily files' YAML frontmatter.
"""

import os
import re
import glob
from datetime import datetime

DAILY_DIR = os.path.expanduser("~/wiki/daily")
TOPICS_DIR = os.path.expanduser("~/wiki/topics")

def parse_frontmatter(filepath):
    """Extract YAML frontmatter from a daily file."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    if not content.startswith("---"):
        return {}

    end = content.index("---", 3)
    yaml_block = content[3:end].strip()

    fm = {}
    for line in yaml_block.split("\n"):
        if ":" in line:
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip().strip('"')
            try:
                if "." in val:
                    fm[key] = float(val)
                elif val in ("true", "false"):
                    fm[key] = val == "true"
                else:
                    fm[key] = int(val)
            except ValueError:
                fm[key] = val
    return fm

def load_all_daily():
    """Load all daily files and return list of frontmatter dicts."""
    files = sorted(glob.glob(os.path.join(DAILY_DIR, "*.md")))
    entries = []
    for f in files:
        fm = parse_frontmatter(f)
        if fm:
            entries.append(fm)
    return entries

def generate_sleep(entries):
    """Generate sleep topic page."""
    sleep_entries = [e for e in entries if "sleep_score" in e]
    if not sleep_entries:
        return "# Sleep Patterns\n\nNo sleep data available yet.\n"

    lines = ["# Sleep Patterns\n"]
    lines.append(f"Data points: {len(sleep_entries)} days\n")

    # Last 14 days table
    recent = sleep_entries[-14:]
    lines.append("## Last 14 Days\n")
    lines.append("| Date | Score | Readiness | Total | Deep | REM | HRV | HR | Bedtime |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for e in recent:
        date = e.get("date", "")
        score = e.get("sleep_score", "—")
        readiness = e.get("readiness", "—")
        total = e.get("total_sleep_min", 0)
        total_str = f"{total // 60}h{total % 60:02d}m" if total else "—"
        deep = e.get("deep_sleep_min", 0)
        deep_str = f"{deep // 60}h{deep % 60:02d}m" if deep else "—"
        rem = e.get("rem_sleep_min", 0)
        rem_str = f"{rem // 60}h{rem % 60:02d}m" if rem else "—"
        hrv = e.get("hrv", "—")
        hr = e.get("resting_hr", "—")
        bedtime = e.get("bedtime", "—")
        lines.append(f"| {date} | {score} | {readiness} | {total_str} | {deep_str} | {rem_str} | {hrv} | {hr} | {bedtime} |")

    # Averages
    scores = [e["sleep_score"] for e in sleep_entries if "sleep_score" in e]
    readiness_vals = [e["readiness"] for e in sleep_entries if "readiness" in e]
    hrv_vals = [e["hrv"] for e in sleep_entries if "hrv" in e]

    lines.append("\n## Averages (All Time)\n")
    if scores:
        lines.append(f"- Sleep Score: {sum(scores)/len(scores):.1f} (min: {min(scores)}, max: {max(scores)})")
    if readiness_vals:
        lines.append(f"- Readiness: {sum(readiness_vals)/len(readiness_vals):.1f} (min: {min(readiness_vals)}, max: {max(readiness_vals)})")
    if hrv_vals:
        lines.append(f"- HRV: {sum(hrv_vals)/len(hrv_vals):.1f}ms (min: {min(hrv_vals)}, max: {max(hrv_vals)})")

    # Best/worst days
    if scores:
        best_day = max(sleep_entries, key=lambda e: e.get("sleep_score", 0))
        worst_day = min(sleep_entries, key=lambda e: e.get("sleep_score", 999))
        lines.append(f"\n## Notable Days\n")
        lines.append(f"- Best Sleep: [{best_day['date']}](../daily/{best_day['date']}.md) — Score {best_day.get('sleep_score')}")
        lines.append(f"- Worst Sleep: [{worst_day['date']}](../daily/{worst_day['date']}.md) — Score {worst_day.get('sleep_score')}")

    return "\n".join(lines) + "\n"

def generate_nutrition(entries):
    """Generate nutrition topic page."""
    nut_entries = [e for e in entries if "calories" in e]
    if not nut_entries:
        return "# Nutrition\n\nNo nutrition data available yet.\n"

    lines = ["# Nutrition Trends\n"]
    lines.append(f"Data points: {len(nut_entries)} days\n")

    recent = nut_entries[-14:]
    lines.append("## Last 14 Days\n")
    lines.append("| Date | kcal | P | F | C | Fiber | BP Score |")
    lines.append("|---|---|---|---|---|---|---|")
    for e in recent:
        date = e.get("date", "")
        cal = e.get("calories", "—")
        p = e.get("protein", "—")
        f = e.get("fat", "—")
        c = e.get("carbs", "—")
        fib = e.get("fiber", "—")
        bp = e.get("bp_score", "—")
        lines.append(f"| {date} | {cal} | {p}g | {f}g | {c}g | {fib}g | {bp} |")

    # Target compliance
    target_cal = 2700
    target_p = 126
    cal_vals = [e.get("calories", 0) for e in nut_entries if e.get("calories")]
    p_vals = [e.get("protein", 0) for e in nut_entries if e.get("protein")]

    lines.append(f"\n## Target Compliance (Target: {target_cal}kcal / P:{target_p}g)\n")
    if cal_vals:
        days_hit_cal = sum(1 for c in cal_vals if c >= target_cal * 0.9)
        lines.append(f"- Calories 90%+ hit rate: {days_hit_cal}/{len(cal_vals)} days ({days_hit_cal/len(cal_vals)*100:.0f}%)")
        lines.append(f"- Average calories: {sum(cal_vals)/len(cal_vals):.0f}kcal")
    if p_vals:
        days_hit_p = sum(1 for p in p_vals if p >= target_p)
        lines.append(f"- Protein target hit rate: {days_hit_p}/{len(p_vals)} days ({days_hit_p/len(p_vals)*100:.0f}%)")
        lines.append(f"- Average protein: {sum(p_vals)/len(p_vals):.0f}g")

    return "\n".join(lines) + "\n"

def generate_body_composition(entries):
    """Generate body composition topic page."""
    body_entries = [e for e in entries if "weight" in e]
    if not body_entries:
        return "# Body Composition\n\nNo body data available yet.\n"

    lines = ["# Body Composition\n"]
    lines.append(f"Data points: {len(body_entries)} days\n")

    recent = body_entries[-14:]
    lines.append("## Last 14 Days\n")
    lines.append("| Date | Weight | Muscle | Body Fat |")
    lines.append("|---|---|---|---|")
    for e in recent:
        date = e.get("date", "")
        w = e.get("weight", "—")
        m = e.get("muscle_mass", "—")
        bf = e.get("body_fat", "—")
        w_str = f"{w}kg" if w != "—" else "—"
        m_str = f"{m}kg" if m != "—" else "—"
        bf_str = f"{bf}%" if bf != "—" else "—"
        lines.append(f"| {date} | {w_str} | {m_str} | {bf_str} |")

    weights = [e["weight"] for e in body_entries if "weight" in e]
    if weights:
        lines.append(f"\n## Trends\n")
        lines.append(f"- Current: {weights[-1]}kg")
        lines.append(f"- Range: {min(weights):.2f} - {max(weights):.2f}kg")
        lines.append(f"- Average: {sum(weights)/len(weights):.2f}kg")

    return "\n".join(lines) + "\n"

def generate_substances(entries):
    """Generate substances topic page."""
    sub_entries = [e for e in entries if "cannabis_g" in e and e["cannabis_g"] > 0]

    lines = ["# Substances (Cannabis)\n"]
    lines.append(f"Days with cannabis: {len(sub_entries)}\n")

    if sub_entries:
        recent = sub_entries[-14:]
        lines.append("## Recent Usage\n")
        lines.append("| Date | Amount | Sleep Score (next day) |")
        lines.append("|---|---|---|")
        for e in recent:
            date = e.get("date", "")
            amount = e.get("cannabis_g", 0)
            # Find next day's sleep score
            next_sleep = "—"
            for e2 in entries:
                if e2.get("date", "") > date and "sleep_score" in e2:
                    next_sleep = e2["sleep_score"]
                    break
            lines.append(f"| {date} | {amount}g | {next_sleep} |")

        amounts = [e["cannabis_g"] for e in sub_entries]
        lines.append(f"\n## Statistics\n")
        lines.append(f"- Average per use: {sum(amounts)/len(amounts):.1f}g")
        lines.append(f"- Total tracked: {sum(amounts):.1f}g over {len(sub_entries)} days")

    return "\n".join(lines) + "\n"

def generate_blood_tests(entries):
    """Generate blood tests topic page."""
    lines = ["# Blood Test Results\n"]
    lines.append("## 2026-04-02 — CM Mediclinic / N Health Diagnostic Services\n")
    lines.append("Doctor: Dr. Jittiya Hawkins\n")
    lines.append("| Marker | Value | Range | Status |")
    lines.append("|---|---|---|---|")
    lines.append("| Magnesium | 2.2 mg/dL | 1.6–2.6 | Normal |")
    lines.append("| hs-CRP | 0.24 mg/L | <1.0 Low Risk | Optimal |")
    lines.append("| Vitamin D (25-OH) | 34.5 ng/mL | 30–100 | Borderline |")
    lines.append("| TSH | 3.663 uIU/mL | 0.35–4.94 | High-normal ⚠️ |")
    lines.append("| Cortisol (AM) | 15.5 ug/dL | 3.7–19.4 | High-normal |")
    lines.append("| LH | 2.32 mIU/mL | 0.57–12.07 | Normal |")
    lines.append("| FSH | 9.39 mIU/mL | 0.95–11.95 | Normal |")
    lines.append("| Testosterone | 705 ng/dL | — | Normal |")
    lines.append("| Free Testosterone | 11.40 ng/dL | 5.71–17.84 | Normal |")
    lines.append("| SHBG | 51.70 nmol/L | 13.5–71.4 | Normal |")
    lines.append("| Albumin | 4.60 g/dL | 3.50–5.20 | Normal |")
    lines.append("")
    lines.append("## Key Monitoring Points\n")
    lines.append("- **TSH 3.66** — やや高め。大豆・グルテンの甲状腺への影響を監視")
    lines.append("- **Cortisol 15.5** — 上寄り。ストレス・睡眠・穀物との関連")
    lines.append("- **Vitamin D 34.5** — ギリギリ充足。40-60が理想")
    lines.append("- **hs-CRP 0.24** — 優秀。炎症リスク食材の摂取頻度を監視")
    lines.append("")
    lines.append("## Next Steps\n")
    lines.append("- WGS (Sequencing.com) 結果待ち — 2026年5月中旬〜下旬予定")
    lines.append("- 追加検査推奨: Free T4, TPO抗体, HbA1c, 空腹時インスリン, 脂質パネル(ApoB)")

    return "\n".join(lines) + "\n"

def generate_simple_topic(title, description):
    return f"# {title}\n\n{description}\n\n*Auto-generated. Data accumulating.*\n"

def main():
    entries = load_all_daily()
    print(f"Loaded {len(entries)} daily entries")

    os.makedirs(TOPICS_DIR, exist_ok=True)

    topics = {
        "sleep.md": generate_sleep(entries),
        "nutrition.md": generate_nutrition(entries),
        "body-composition.md": generate_body_composition(entries),
        "substances.md": generate_substances(entries),
        "blood-tests.md": generate_blood_tests(entries),
        "workouts.md": generate_simple_topic("Workouts", "筋トレ記録 + PR推移。Chest Day / Back Day / Leg Dayの記録。"),
        "meditation.md": generate_simple_topic("Meditation", "瞑想の継続性 + HRV相関分析。"),
        "supplements.md": generate_simple_topic("Supplements", "現在のサプリプロトコルと効果追跡。"),
        "gut-health.md": generate_simple_topic("Gut Health", "腸の状態の推移。4/1〜4/6に腸の痛みあり、4/8にほぼ完治。"),
    }

    for filename, content in topics.items():
        filepath = os.path.join(TOPICS_DIR, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"  Generated {filename}")

    print(f"Generated {len(topics)} topic pages")

if __name__ == "__main__":
    main()
