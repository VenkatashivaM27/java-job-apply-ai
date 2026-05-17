from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

import yaml


ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "apply_bot_config.yaml"
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "job_assistant.db"
BROWSER_PROFILE = DATA_DIR / "playwright-profile"


BLOCKER_PATTERNS = [
    "captcha",
    "recaptcha",
    "otp",
    "one time password",
    "verification code",
    "verify your identity",
    "payment",
    "pay ",
]


@dataclass
class ApplyResult:
    company: str
    title: str
    location: str
    url: str
    status: str
    reason: str


def load_config(path: Path = CONFIG_PATH) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def ensure_db() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS applied_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                applied_at TEXT NOT NULL,
                company TEXT NOT NULL,
                title TEXT NOT NULL,
                location TEXT,
                salary TEXT,
                url TEXT UNIQUE,
                source TEXT,
                notes TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS apply_bot_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                company TEXT,
                title TEXT,
                location TEXT,
                url TEXT,
                status TEXT NOT NULL,
                reason TEXT
            )
            """
        )
        conn.commit()


def log_event(result: ApplyResult) -> None:
    ensure_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO apply_bot_events
            (created_at, company, title, location, url, status, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                result.company,
                result.title,
                result.location,
                result.url,
                result.status,
                result.reason,
            ),
        )
        if result.status == "applied":
            conn.execute(
                """
                INSERT OR REPLACE INTO applied_jobs
                (applied_at, company, title, location, salary, url, source, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now().isoformat(timespec="seconds"),
                    result.company or "Unknown",
                    result.title or "Java Developer",
                    result.location,
                    "",
                    result.url,
                    "playwright_bot",
                    result.reason,
                ),
            )
        conn.commit()


def require_playwright() -> None:
    try:
        import playwright.async_api  # noqa: F401
    except ImportError:
        print("Playwright is not installed. Run: powershell -ExecutionPolicy Bypass -File .\\install_apply_bot.ps1")
        raise SystemExit(1)


def text_matches_targets(text: str, cfg: dict) -> bool:
    normalized = text.lower()
    role_hit = any(role.lower() in normalized for role in cfg["targets"]["roles"])
    location_hit = any(loc.lower() in normalized for loc in cfg["targets"]["locations"])
    fresher_hit = any(term in normalized for term in ["fresher", "entry", "0-1", "graduate", "associate", "trainee"])
    if cfg["safety"].get("require_matching_role", True):
        return role_hit and (location_hit or fresher_hit or "remote" in normalized)
    return role_hit


def answer_for_label(label: str, cfg: dict) -> str | None:
    candidate = cfg["candidate"]
    answers = cfg["answers"]
    label_l = label.lower()
    mapping = [
        (["first name", "given name"], candidate["first_name"]),
        (["last name", "surname", "family name"], candidate["last_name"]),
        (["full name", "name"], candidate["name"]),
        (["email", "e-mail"], candidate["email"]),
        (["phone", "mobile", "contact number"], candidate["phone"]),
        (["linkedin"], candidate["linkedin"]),
        (["github"], candidate["github"]),
        (["notice"], answers["notice_period"]),
        (["current ctc", "current salary"], answers["current_ctc"]),
        (["expected ctc", "expected salary", "salary expectation"], answers["expected_ctc"]),
        (["relocate", "relocation"], answers["willing_to_relocate"]),
        (["work authorization", "authorized"], answers["work_authorization"]),
        (["experience", "years"], answers["years_of_experience"]),
        (["work mode"], answers["work_mode"]),
    ]
    for keys, value in mapping:
        if any(key in label_l for key in keys):
            return value
    return None


async def safe_text(page) -> str:
    try:
        return await page.locator("body").inner_text(timeout=3000)
    except Exception:
        return ""


async def has_blocker(page) -> str | None:
    body = (await safe_text(page)).lower()
    for pattern in BLOCKER_PATTERNS:
        if pattern in body:
            return pattern
    return None


async def fill_by_label(page, label_pattern: str, value: str) -> bool:
    candidates = [
        page.get_by_label(re.compile(label_pattern, re.I)),
        page.get_by_placeholder(re.compile(label_pattern, re.I)),
    ]
    for locator in candidates:
        try:
            if await locator.count():
                await locator.first.fill(value, timeout=1500)
                return True
        except Exception:
            continue
    return False


async def fill_known_fields(page, cfg: dict) -> list[str]:
    unknown_required: list[str] = []
    candidate = cfg["candidate"]
    await fill_by_label(page, "first name|given name", candidate["first_name"])
    await fill_by_label(page, "last name|surname|family name", candidate["last_name"])
    await fill_by_label(page, "full name|name", candidate["name"])
    await fill_by_label(page, "email|e-mail", candidate["email"])
    await fill_by_label(page, "phone|mobile|contact", candidate["phone"])
    await fill_by_label(page, "linkedin", candidate["linkedin"])
    await fill_by_label(page, "github", candidate["github"])
    await fill_by_label(page, "notice", cfg["answers"]["notice_period"])
    await fill_by_label(page, "current ctc|current salary", cfg["answers"]["current_ctc"])
    await fill_by_label(page, "expected ctc|expected salary|salary expectation", cfg["answers"]["expected_ctc"])
    await fill_by_label(page, "experience|years", cfg["answers"]["years_of_experience"])

    resume_path = Path(candidate["resume_path"])
    if resume_path.exists():
        for selector in ["input[type='file']", "input[accept*='pdf']", "input[accept*='doc']"]:
            try:
                file_inputs = page.locator(selector)
                count = await file_inputs.count()
                for i in range(count):
                    await file_inputs.nth(i).set_input_files(str(resume_path), timeout=1500)
            except Exception:
                pass

    required_inputs = page.locator("input[required], textarea[required], select[required]")
    for i in range(await required_inputs.count()):
        field = required_inputs.nth(i)
        try:
            value = await field.input_value(timeout=500)
            if value.strip():
                continue
        except Exception:
            pass
        label = ""
        try:
            field_id = await field.get_attribute("id")
            if field_id:
                label = await page.locator(f"label[for='{field_id}']").inner_text(timeout=500)
        except Exception:
            pass
        answer = answer_for_label(label, cfg) if label else None
        if answer:
            try:
                await field.fill(answer, timeout=1000)
                continue
            except Exception:
                pass
        unknown_required.append(label or "unknown required field")
    return unknown_required


async def click_first(page, patterns: list[str]) -> bool:
    for pattern in patterns:
        locators = [
            page.get_by_role("button", name=re.compile(pattern, re.I)),
            page.get_by_role("link", name=re.compile(pattern, re.I)),
            page.locator(f"text=/{pattern}/i"),
        ]
        for locator in locators:
            try:
                if await locator.count():
                    await locator.first.click(timeout=2500)
                    return True
            except Exception:
                continue
    return False


async def try_apply_current_page(page, cfg: dict, company: str, auto_submit: bool) -> ApplyResult:
    title = ""
    location = ""
    try:
        title = (await page.locator("h1").first.inner_text(timeout=1500)).strip()
    except Exception:
        title = "Java Developer"
    page_text = await safe_text(page)

    if not text_matches_targets(f"{title}\n{page_text}", cfg):
        return ApplyResult(company, title, location, page.url, "skipped", "Role/location did not match target rules")

    blocker = await has_blocker(page)
    if blocker:
        return ApplyResult(company, title, location, page.url, "blocked", f"Stopped for {blocker}")

    await click_first(page, ["easy apply", "apply now", "apply", "submit application"])
    await page.wait_for_timeout(1500)

    blocker = await has_blocker(page)
    if blocker:
        return ApplyResult(company, title, location, page.url, "blocked", f"Stopped for {blocker}")

    unknown = await fill_known_fields(page, cfg)
    if unknown and cfg["safety"].get("stop_for_unknown_required_questions", True):
        return ApplyResult(company, title, location, page.url, "blocked", "Unknown required fields: " + "; ".join(unknown[:5]))

    if not auto_submit:
        return ApplyResult(company, title, location, page.url, "ready", "Filled known fields; submit disabled")

    final_clicked = await click_first(page, ["submit application", "submit", "send application", "apply"])
    await page.wait_for_timeout(1500)
    if not final_clicked:
        return ApplyResult(company, title, location, page.url, "ready", "Could not find submit button")

    blocker = await has_blocker(page)
    if blocker:
        return ApplyResult(company, title, location, page.url, "blocked", f"Stopped after submit click for {blocker}")

    return ApplyResult(company, title, location, page.url, "applied", "Submitted by Playwright bot")


async def open_search_pages(page, cfg: dict) -> None:
    for portal in cfg.get("portals", []):
        print(f"Opening {portal['name']}: {portal['url']}")
        await page.goto(portal["url"], wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(1500)

    query = quote_plus(" ".join(cfg["targets"]["roles"][:2]))
    for company in cfg.get("companies", []):
        url = company["url"]
        print(f"Opening {company['name']}: {url}")
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(1500)
        await fill_by_label(page, "search|keyword|job title", query)
        await fill_by_label(page, "location", "India")
        await click_first(page, ["search", "find jobs"])
        await page.wait_for_timeout(2000)


async def run_bot(args: argparse.Namespace) -> None:
    require_playwright()
    from playwright.async_api import async_playwright

    cfg = load_config(Path(args.config))
    ensure_db()
    DATA_DIR.mkdir(exist_ok=True)

    def wait_for_enter(message: str) -> None:
        try:
            input(message)
        except EOFError:
            print("Non-interactive shell detected; continuing without waiting for Enter.")

    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            str(BROWSER_PROFILE),
            headless=False,
            slow_mo=args.slow_mo,
            viewport={"width": 1366, "height": 850},
        )
        page = context.pages[0] if context.pages else await context.new_page()

        if args.mode == "login":
            print("Opening login pages. Log in manually once, then close the browser.")
            for portal in cfg.get("portals", []):
                await page.goto(portal["url"], wait_until="domcontentloaded", timeout=60000)
                await page.wait_for_timeout(2000)
            wait_for_enter("Press Enter here after you finish logging in...")
            await context.close()
            return

        if args.mode == "search":
            await open_search_pages(page, cfg)
            wait_for_enter("Search pages opened. Press Enter to close...")
            await context.close()
            return

        targets = args.urls or []
        if not targets:
            targets = [company["url"] for company in cfg.get("companies", [])] + [portal["url"] for portal in cfg.get("portals", [])]

        max_apps = args.max or int(cfg["targets"].get("max_applications_per_run", 20))
        applied_count = 0
        for url in targets:
            if applied_count >= max_apps:
                break
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=60000)
                await page.wait_for_timeout(2000)
                company = next((c["name"] for c in cfg.get("companies", []) if c["url"] == url), "Unknown")
                result = await try_apply_current_page(page, cfg, company, auto_submit=args.submit or cfg["safety"].get("auto_submit", False))
                log_event(result)
                print(json.dumps(result.__dict__, indent=2))
                if result.status == "applied":
                    applied_count += 1
            except Exception as exc:
                result = ApplyResult("Unknown", "Unknown", "", url, "error", str(exc))
                log_event(result)
                print(json.dumps(result.__dict__, indent=2))
        wait_for_enter("Run complete. Press Enter to close browser...")
        await context.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Local Playwright job apply bot")
    parser.add_argument("--config", default=str(CONFIG_PATH))
    parser.add_argument("--mode", choices=["login", "search", "apply"], default="apply")
    parser.add_argument("--submit", action="store_true", help="Allow final submit when all known checks pass")
    parser.add_argument("--max", type=int, default=None)
    parser.add_argument("--slow-mo", type=int, default=250)
    parser.add_argument("urls", nargs="*")
    args = parser.parse_args()

    import asyncio

    asyncio.run(run_bot(args))


if __name__ == "__main__":
    main()
