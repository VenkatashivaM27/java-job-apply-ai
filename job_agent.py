from __future__ import annotations

import argparse
import csv
import re
import textwrap
import time
import webbrowser
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

import fitz
import yaml


ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.yaml"
DATA_DIR = ROOT / "data"
DRAFTS_DIR = ROOT / "drafts"
TRACKER_PATH = DATA_DIR / "applications.csv"
PROFILE_PATH = DATA_DIR / "resume_profile.txt"


TRACKER_COLUMNS = [
    "created_at",
    "status",
    "score",
    "title",
    "company",
    "location",
    "salary",
    "url",
    "notes",
]

CHALLENGE_COLUMNS = [
    "created_at",
    "status",
    "platform",
    "company",
    "title",
    "url",
    "challenge_type",
    "notes",
]

CHALLENGE_PATH = DATA_DIR / "challenges.csv"


@dataclass
class Job:
    title: str
    company: str
    location: str
    salary: str
    url: str
    notes: str = ""


def load_config() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def ensure_dirs() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    DRAFTS_DIR.mkdir(exist_ok=True)


def extract_pdf_text(pdf_path: str) -> str:
    doc = fitz.open(pdf_path)
    return "\n".join(page.get_text() for page in doc).strip()


def init_project() -> None:
    ensure_dirs()
    if not TRACKER_PATH.exists():
        with TRACKER_PATH.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=TRACKER_COLUMNS)
            writer.writeheader()
    if not CHALLENGE_PATH.exists():
        with CHALLENGE_PATH.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CHALLENGE_COLUMNS)
            writer.writeheader()
    build_profile()
    print(f"Initialized tracker: {TRACKER_PATH}")
    print(f"Extracted profile: {PROFILE_PATH}")


def build_profile() -> None:
    ensure_dirs()
    cfg = load_config()
    resume_path = cfg["candidate"]["resume_path"]
    if not Path(resume_path).exists():
        raise FileNotFoundError(f"Resume not found: {resume_path}")
    text = extract_pdf_text(resume_path)
    PROFILE_PATH.write_text(text, encoding="utf-8")
    print(PROFILE_PATH)


def show_profile() -> None:
    if not PROFILE_PATH.exists():
        build_profile()
    print(PROFILE_PATH.read_text(encoding="utf-8")[:4000])


def make_search_urls() -> list[tuple[str, str]]:
    cfg = load_config()
    roles = cfg["preferences"]["roles"]
    locations = cfg["preferences"]["locations"]
    query = quote_plus(" OR ".join(roles[:3]) + " fresher 0-1 years 3-4 LPA")

    urls: list[tuple[str, str]] = []
    for location in locations:
        loc = quote_plus(location)
        if cfg["search"]["portals"].get("naukri"):
            urls.append((f"Naukri - {location}", f"https://www.naukri.com/{quote_plus('java developer fresher')}-jobs-in-{loc}"))
        if cfg["search"]["portals"].get("linkedin"):
            urls.append((f"LinkedIn - {location}", f"https://www.linkedin.com/jobs/search/?keywords={query}&location={loc}"))
        if cfg["search"]["portals"].get("indeed"):
            urls.append((f"Indeed - {location}", f"https://in.indeed.com/jobs?q={query}&l={loc}"))
        if cfg["search"]["portals"].get("foundit"):
            urls.append((f"Foundit - {location}", f"https://www.foundit.in/srp/results?query={query}&locations={loc}"))
    return urls


def open_searches(open_browser: bool = True) -> None:
    urls = make_search_urls()
    for label, url in urls:
        print(f"{label}: {url}")
        if open_browser:
            webbrowser.open(url)


def parse_salary_lpa(salary: str) -> tuple[float | None, float | None]:
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", salary or "")]
    if not nums:
        return None, None
    if len(nums) == 1:
        return nums[0], nums[0]
    return min(nums), max(nums)


def score_job(job: Job) -> int:
    cfg = load_config()
    prefs = cfg["preferences"]
    haystack = " ".join([job.title, job.company, job.location, job.salary, job.notes]).lower()
    score = 0

    if "java" in haystack:
        score += 30
    if "spring" in haystack or "spring boot" in haystack:
        score += 15
    if any(word in haystack for word in ["fresher", "entry", "0-1", "graduate trainee", "trainee"]):
        score += 25
    if any(location.lower() in haystack for location in prefs["locations"] + prefs["cities"]):
        score += 20

    low, high = parse_salary_lpa(job.salary)
    if low is not None and high is not None:
        desired_low = prefs["expected_ctc_lpa_min"]
        desired_high = prefs["expected_ctc_lpa_max"]
        if high >= desired_low and low <= desired_high:
            score += 10
        elif high < desired_low:
            score -= 15

    avoid = ["senior", "lead", "architect", "5 years", "4 years", "3 years"]
    if any(term in haystack for term in avoid):
        score -= 40
    return max(score, 0)


def add_job(args: argparse.Namespace) -> None:
    ensure_dirs()
    if not TRACKER_PATH.exists():
        init_project()
    job = Job(args.title, args.company, args.location, args.salary, args.url, args.notes or "")
    row = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "status": "new",
        "score": score_job(job),
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "salary": job.salary,
        "url": job.url,
        "notes": job.notes,
    }
    with TRACKER_PATH.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TRACKER_COLUMNS)
        writer.writerow(row)
    print(f"Added: {job.title} at {job.company} | score {row['score']}")


def rank_jobs() -> None:
    if not TRACKER_PATH.exists():
        init_project()
    with TRACKER_PATH.open("r", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["score"] = str(score_job(Job(row["title"], row["company"], row["location"], row["salary"], row["url"], row.get("notes", ""))))
    rows.sort(key=lambda r: int(r["score"]), reverse=True)
    with TRACKER_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TRACKER_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    for row in rows[:20]:
        print(f"{row['score']:>3} | {row['status']:<10} | {row['title']} | {row['company']} | {row['location']} | {row['url']}")


def draft_application(args: argparse.Namespace) -> None:
    ensure_dirs()
    cfg = load_config()
    if not PROFILE_PATH.exists():
        try:
            build_profile()
        except FileNotFoundError:
            pass

    candidate = cfg["candidate"]
    answers = cfg["default_answers"]
    role = args.role
    company = args.company

    cover_letter = f"""
    Dear Hiring Team,

    I am applying for the {role} role at {company}. I am currently pursuing my MCA at Krupanidhi College of Management with a CGPA of 8.4, and I have a BCA background with a CGPA of 8.7.

    My core skills include Java, Spring Boot, REST APIs, MySQL, MongoDB, JavaScript, React, HTML, CSS, Python, OOP, data analysis, and data visualization. I have built practical projects including a Streamlit BMI calculator and a real-time temperature converter, and I have completed internships in Python programming and web development.

    I am available to join immediately, open to opportunities in Karnataka, Tamil Nadu, and Andhra Pradesh, and my expected CTC is {answers["expected_ctc"]}. I would be glad to contribute as a fresher Java developer and continue growing with your engineering team.

    Regards,
    {candidate["name"]}
    {candidate["phone"]}
    {candidate["email"]}
    """
    body = textwrap.dedent(cover_letter).strip()
    safe_company = re.sub(r"[^A-Za-z0-9_-]+", "_", company).strip("_") or "company"
    safe_role = re.sub(r"[^A-Za-z0-9_-]+", "_", role).strip("_") or "role"
    out = DRAFTS_DIR / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{safe_company}_{safe_role}.txt"
    out.write_text(body, encoding="utf-8")
    print(out)
    print()
    print(body)


def application_answers() -> None:
    cfg = load_config()
    print("Default application answers")
    for key, value in cfg["default_answers"].items():
        print(f"{key}: {value}")


def watch_searches(minutes: int) -> None:
    if minutes < 15:
        raise SystemExit("Use at least 15 minutes between search cycles.")
    print(f"Watching job searches every {minutes} minutes. Press Ctrl+C to stop.")
    try:
        while True:
            print(f"\n[{datetime.now().isoformat(timespec='seconds')}] Opening searches")
            open_searches(open_browser=True)
            time.sleep(minutes * 60)
    except KeyboardInterrupt:
        print("\nStopped watcher.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Java fresher job application assistant")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init")
    sub.add_parser("profile")
    sub.add_parser("answers")

    searches = sub.add_parser("searches")
    searches.add_argument("--no-open", action="store_true", help="Print URLs without opening browser tabs")

    watch = sub.add_parser("watch")
    watch.add_argument("--minutes", type=int, default=120, help="Minutes between search cycles")

    add = sub.add_parser("add")
    add.add_argument("--title", required=True)
    add.add_argument("--company", required=True)
    add.add_argument("--location", required=True)
    add.add_argument("--salary", default="")
    add.add_argument("--url", required=True)
    add.add_argument("--notes", default="")

    sub.add_parser("rank")

    draft = sub.add_parser("draft")
    draft.add_argument("--company", required=True)
    draft.add_argument("--role", required=True)

    args = parser.parse_args()
    if args.cmd == "init":
        init_project()
    elif args.cmd == "profile":
        show_profile()
    elif args.cmd == "answers":
        application_answers()
    elif args.cmd == "searches":
        open_searches(open_browser=not args.no_open)
    elif args.cmd == "watch":
        watch_searches(args.minutes)
    elif args.cmd == "add":
        add_job(args)
    elif args.cmd == "rank":
        rank_jobs()
    elif args.cmd == "draft":
        draft_application(args)


if __name__ == "__main__":
    main()
