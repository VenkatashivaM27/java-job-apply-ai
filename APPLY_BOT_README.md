# Playwright Apply Bot

This is the local automation bot. It runs on your laptop using a real browser profile.

## What It Can Do

- Open LinkedIn, Naukri, Indeed, Foundit, and company career pages.
- Search for Java fresher roles.
- Fill known form fields using saved truthful answers.
- Upload your resume when a standard file input is available.
- Save applied/blocked/skipped results into `data/job_assistant.db`.
- Stop when it sees OTP, CAPTCHA, payment, or unknown required questions.

## What It Cannot Safely Do

- Bypass OTP or CAPTCHA.
- Read OTP from your phone.
- Guarantee every company careers page can be submitted automatically.
- Submit forms that ask unknown truthful questions.
- Avoid account restrictions if a portal blocks automation.

## Install

```powershell
powershell -ExecutionPolicy Bypass -File .\install_apply_bot.ps1
```

## First Login

```powershell
powershell -ExecutionPolicy Bypass -File .\run_apply_bot_login.ps1
```

Log in manually to the portals in the opened browser. The browser profile is saved in:

`data/playwright-profile`

## Open Searches

```powershell
powershell -ExecutionPolicy Bypass -File .\run_apply_bot_search.ps1
```

## Apply

```powershell
powershell -ExecutionPolicy Bypass -File .\run_apply_bot_apply.ps1
```

The bot submits only when it can fill known fields and does not detect OTP/CAPTCHA/payment/unknown required questions.

## Configure

Edit:

`apply_bot_config.yaml`

Add or remove companies, portals, roles, locations, and saved answers.
