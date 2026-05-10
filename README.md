# Java Fresher Job Application Assistant

Local assistant for finding, ranking, tracking, and preparing applications for Java fresher roles.

## Target

- Role: Java Developer / Backend Java / Spring Boot Developer
- Experience: Fresher / entry-level / 0-1 years
- Locations: Karnataka, Tamil Nadu, Andhra Pradesh
- Expected salary: 3-4 LPA
- Resume: `C:\Users\venka\OneDrive\Desktop\Resume\Venkata Shiva M (2).pdf`

## Quick Start

```powershell
python .\job_agent.py init
python .\job_agent.py profile
python .\job_agent.py searches
python .\job_agent.py draft --company "Company Name" --role "Java Developer Fresher"
python .\job_agent.py watch --minutes 120
```

## Run As An App

Windows:

```powershell
.\run_app.ps1
```

macOS/Linux:

```bash
sh ./run_app.sh
```

Or on any platform:

```bash
python -m streamlit run app.py
```

## Free Hosting

See [DEPLOYMENT.md](DEPLOYMENT.md) for Streamlit Community Cloud deployment steps.
See [STREAMLIT_HOSTING_STEPS.md](STREAMLIT_HOSTING_STEPS.md) for the exact hosting-to-APK flow.

## Mobile App

See [MOBILE_APP.md](MOBILE_APP.md) for the Android WebView app wrapper.

## What It Does

- Stores your job preferences in `config.yaml`
- Extracts a plain-text resume profile into `data/resume_profile.txt`
- Creates `data/applications.csv` for tracking jobs
- Opens targeted job-search URLs for Java fresher jobs
- Can keep reopening targeted searches on a schedule with `watch`
- Scores saved jobs by title, location, fresher keywords, Java/Spring Boot match, and salary
- Drafts a short cover letter from your resume

## Auto-Apply Boundary

This assistant can use your blanket instruction to apply to matching jobs, but real job portals still require logins, OTPs, CAPTCHAs, and truthful answers. It will not bypass security checks or invent answers. Add portal credentials only in your browser/password manager, not in this repo.

## Add a Job to the Tracker

```powershell
python .\job_agent.py add `
  --title "Java Developer Fresher" `
  --company "Example Tech" `
  --location "Bengaluru, Karnataka" `
  --salary "3-4 LPA" `
  --url "https://example.com/job"
```

## Rank Saved Jobs

```powershell
python .\job_agent.py rank
```

## Generate an Application Draft

```powershell
python .\job_agent.py draft --company "Example Tech" --role "Java Developer Fresher"
```

Generated drafts are saved in `drafts/`.

## Keep Searching

```powershell
python .\job_agent.py watch --minutes 120
```

This opens the targeted portal searches every 120 minutes. Keep yourself logged into your job portals in the browser. The assistant will still pause for CAPTCHA, OTP, missing truthful answers, or portal restrictions.
