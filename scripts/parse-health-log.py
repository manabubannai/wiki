#!/usr/bin/env python3
"""
Parse health-log.php and extract all daily entries into individual markdown files.
Each file gets YAML frontmatter with machine-readable data points.
"""

import re
import os
import sys

HEALTH_LOG = os.path.expanduser("~/mblog-main/posts/health-log.php")
DAILY_DIR = os.path.expanduser("~/wiki/daily")

def extract_entries(content):
    """Split health-log.php into individual day entries."""
    pattern = r'<h2># (\d{4}-\d{2}-\d{2})</h2>\s*(?:<button[^>]*>Edit</button>)?\s*<pre>(.*?)</pre>'
    matches = re.findall(pattern, content, re.DOTALL)
    # Also try without button
    if not matches:
        pattern = r'<h2># (\d{4}-\d{2}-\d{2})</h2>\s*<pre>(.*?)</pre>'
        matches = re.findall(pattern, content, re.DOTALL)
    return matches

def parse_frontmatter(date, body):
    """Extract structured data from entry body into frontmatter dict."""
    fm = {"date": date}

    # Readiness / Sleep Score / Total Sleep
    m = re.search(r'Readiness:\s*(\d+)', body)
    if m: fm["readiness"] = int(m.group(1))

    m = re.search(r'Sleep Score:\s*(\d+)', body)
    if m: fm["sleep_score"] = int(m.group(1))

    m = re.search(r'Total Sleep:\s*(\d+)h(\d+)m', body)
    if m: fm["total_sleep_min"] = int(m.group(1)) * 60 + int(m.group(2))

    m = re.search(r'Total:\s*(\d+)h(\d+)m', body)
    if m and "total_sleep_min" not in fm:
        fm["total_sleep_min"] = int(m.group(1)) * 60 + int(m.group(2))

    # Sleep times
    m = re.search(r'Sleep Time:\s*(\d{1,2}:\d{2})~(\d{1,2}:\d{2})', body)
    if m:
        fm["bedtime"] = m.group(1)
        fm["waketime"] = m.group(2)
    else:
        m = re.search(r'(\d{1,2}:\d{2})[〜~](\d{1,2}:\d{2})', body)
        if m:
            fm["bedtime"] = m.group(1)
            fm["waketime"] = m.group(2)

    # Deep / REM
    m = re.search(r'Deep:\s*(\d+)h(\d+)m', body)
    if m: fm["deep_sleep_min"] = int(m.group(1)) * 60 + int(m.group(2))

    m = re.search(r'REM:\s*(\d+)h(\d+)m', body)
    if m: fm["rem_sleep_min"] = int(m.group(1)) * 60 + int(m.group(2))

    # HRV / HR
    m = re.search(r'HRV:\s*(\d+)', body)
    if m: fm["hrv"] = int(m.group(1))

    m = re.search(r'HR:\s*(\d+)bpm', body)
    if m: fm["resting_hr"] = int(m.group(1))

    # Weight / Muscle / Body Fat
    m = re.search(r'Weight:\s*([\d.]+)\s*kg', body)
    if m: fm["weight"] = float(m.group(1))

    m = re.search(r'Muscle(?:\s*Mass)?:\s*([\d.]+)\s*kg', body)
    if m: fm["muscle_mass"] = float(m.group(1))

    m = re.search(r'Body Fat:\s*([\d.]+)%', body)
    if m: fm["body_fat"] = float(m.group(1))

    # Steps
    m = re.search(r'Steps:\s*([\d,]+)', body)
    if m: fm["steps"] = int(m.group(1).replace(",", ""))

    # Daily Summary - extract totals
    # Try new format: kcal:  2,337 / 2,700
    m = re.search(r'kcal:\s*([\d,]+)\s*/\s*[\d,]+', body)
    if m: fm["calories"] = int(m.group(1).replace(",", ""))

    m = re.search(r'P:\s*([\d,]+)\s*/\s*[\d,]+g', body)
    if m: fm["protein"] = int(m.group(1).replace(",", ""))

    m = re.search(r'F:\s*([\d,]+)\s*/\s*[\d,]+g', body)
    if m: fm["fat"] = int(m.group(1).replace(",", ""))

    m = re.search(r'C:\s*([\d,]+)\s*/\s*[\d,]+g', body)
    if m: fm["carbs"] = int(m.group(1).replace(",", ""))

    m = re.search(r'Fiber:\s*([\d,]+)\s*/\s*[\d,]+g', body)
    if m: fm["fiber"] = int(m.group(1).replace(",", ""))

    # BP Score
    m = re.search(r'総合[：:]\s*(\d+)/100', body)
    if m: fm["bp_score"] = int(m.group(1))

    # Cannabis total
    cannabis_matches = re.findall(r'Cannabis\s+\w+\s+([\d.]+)g', body)
    if cannabis_matches:
        fm["cannabis_g"] = round(sum(float(x) for x in cannabis_matches), 1)

    # Workout detection
    fm["workout"] = bool(re.search(r'■ Workout', body))

    # Meditation detection
    fm["meditation"] = bool(re.search(r'Meditation', body))

    # Sunlight detection
    fm["sunlight"] = bool(re.search(r'Sunlight|日光', body))

    return fm

def frontmatter_to_yaml(fm):
    """Convert frontmatter dict to YAML string."""
    lines = ["---"]
    for key, val in fm.items():
        if isinstance(val, bool):
            lines.append(f"{key}: {'true' if val else 'false'}")
        elif isinstance(val, str):
            lines.append(f'{key}: "{val}"')
        else:
            lines.append(f"{key}: {val}")
    lines.append("---")
    return "\n".join(lines)

def clean_body(body):
    """Clean up the entry body text."""
    body = body.strip()
    # Replace ■ with ## for markdown
    body = re.sub(r'^■\s*', '## ', body, flags=re.MULTILINE)
    # Replace ✓ sections (keep as-is, they're already formatted)
    return body

def main():
    with open(HEALTH_LOG, "r", encoding="utf-8") as f:
        content = f.read()

    entries = extract_entries(content)
    print(f"Found {len(entries)} entries")

    os.makedirs(DAILY_DIR, exist_ok=True)

    for date, body in entries:
        fm = parse_frontmatter(date, body)
        yaml = frontmatter_to_yaml(fm)
        cleaned = clean_body(body)

        md_content = f"{yaml}\n\n# {date}\n\n{cleaned}\n"

        filepath = os.path.join(DAILY_DIR, f"{date}.md")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(md_content)

    print(f"Generated {len(entries)} daily files in {DAILY_DIR}")

if __name__ == "__main__":
    main()
