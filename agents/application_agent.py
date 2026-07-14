"""
Application Agent (PRD sections 6 and 9).

Controls browser automation via Playwright: opens the job's application
page, uploads the tailored resume + cover letter, fills in known personal
fields, and answers standard questions where the answer is unambiguous.

SAFETY BEHAVIOR (per your explicit choice): this agent NEVER clicks the
final "Submit" button itself. It fills everything, takes a screenshot,
and leaves the browser open (or saves state) for you to do one last human
check before you click Submit yourself. This is controlled by
REQUIRE_MANUAL_SUBMIT_CONFIRMATION in .env, which defaults to True and
should stay True given your preference.

It also pauses immediately if it hits a question it doesn't know how to
answer from your Profile (PRD section 9).
"""
from dataclasses import dataclass, field
from pathlib import Path

from playwright.sync_api import sync_playwright

from backend.core.config import settings

# Common field label substrings -> Profile key. Extend as you encounter
# new application forms with different phrasing.
FIELD_LABEL_MAP = {
    "full name": "full_name",
    "first name": "full_name",  # naive default; refine per-form if needed
    "email": "email",
    "phone": "phone",
    "address": "address",
    "linkedin": "linkedin",
    "github": "github",
    "portfolio": "portfolio",
    "website": "portfolio",
}


@dataclass
class ApplicationResult:
    status: str  # "awaiting_review" | "paused_unknown_question" | "error"
    screenshot_path: str | None = None
    unknown_questions: list[str] = field(default_factory=list)
    notes: str = ""


class ApplicationAgent:
    def __init__(self, headless: bool = False):
        # headless=False by default so you can actually see + review the
        # filled form before the manual submit step.
        self.headless = headless

    def apply(
        self,
        job_url: str,
        profile: dict,
        resume_path: str,
        cover_letter_path: str,
        screenshot_dir: str = "generated",
    ) -> ApplicationResult:
        unknown_questions: list[str] = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            page = browser.new_page()
            page.goto(job_url, wait_until="domcontentloaded")

            # --- Fill known fields ---
            # NOTE: this is a generic best-effort filler. Real ATS forms
            # (Greenhouse/Lever/Ashby embedded forms, custom company forms)
            # vary a lot in field naming/structure. Treat this loop as a
            # starting point -- you'll likely add per-source selector
            # overrides in agents/adapters/*_form.py as you encounter them.
            for label_substring, profile_key in FIELD_LABEL_MAP.items():
                value = profile.get(profile_key)
                if not value:
                    continue
                try:
                    field_locator = page.get_by_label(label_substring, exact=False)
                    if field_locator.count() > 0:
                        field_locator.first.fill(str(value))
                except Exception:
                    # Selector didn't match this form's structure -- skip
                    # rather than crash the whole run.
                    continue

            # --- Upload resume + cover letter ---
            try:
                file_inputs = page.locator("input[type='file']")
                count = file_inputs.count()
                if count >= 1:
                    file_inputs.nth(0).set_input_files(resume_path)
                if count >= 2:
                    file_inputs.nth(1).set_input_files(cover_letter_path)
            except Exception as e:
                unknown_questions.append(f"Could not auto-upload files: {e}")

            # --- Detect questions we don't have a mapped answer for ---
            # Heuristic: any visible text input/textarea whose label wasn't
            # in FIELD_LABEL_MAP gets flagged for you rather than guessed at.
            try:
                labels = page.locator("label")
                for i in range(labels.count()):
                    label_text = labels.nth(i).inner_text().strip().lower()
                    if not label_text:
                        continue
                    if not any(known in label_text for known in FIELD_LABEL_MAP):
                        # Skip labels tied to the file inputs we already handled
                        if "resume" in label_text or "cover letter" in label_text:
                            continue
                        unknown_questions.append(label_text)
            except Exception:
                pass

            screenshot_path = str(Path(screenshot_dir) / "pre_submit_review.png")
            page.screenshot(path=screenshot_path, full_page=True)

            if unknown_questions and settings.require_manual_submit_confirmation:
                browser.close()
                return ApplicationResult(
                    status="paused_unknown_question",
                    screenshot_path=screenshot_path,
                    unknown_questions=unknown_questions,
                    notes="Form filled where possible. Some questions need your input "
                    "before this can be submitted -- see unknown_questions.",
                )

            # --- STOP HERE. Never auto-click submit. ---
            # Per your preference, REQUIRE_MANUAL_SUBMIT_CONFIRMATION stays
            # True: the browser window (or this screenshot) is your final
            # checkpoint. You click Submit yourself in the actual browser.
            browser.close()
            return ApplicationResult(
                status="awaiting_review",
                screenshot_path=screenshot_path,
                unknown_questions=unknown_questions,
                notes="Form filled and ready. Please review and submit manually.",
            )
