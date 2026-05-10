# Host The Streamlit App

## What You Need

- A GitHub account
- A Streamlit Community Cloud account
- This project uploaded to a GitHub repository

## Files To Upload

Upload the project files, but do not upload generated/local files ignored by `.gitignore`.

Important files:

- `app.py`
- `job_agent.py`
- `config.yaml`
- `requirements.txt`
- `.streamlit/config.toml`
- `README.md`
- `DEPLOYMENT.md`

## Steps

1. Create a new GitHub repository.
2. Upload this project folder to GitHub.
3. Go to `https://share.streamlit.io/`.
4. Sign in with GitHub.
5. Click **New app**.
6. Select your repository and branch.
7. Set main file path:

   `app.py`

8. Click **Deploy**.
9. Copy the final app URL, for example:

   `https://your-app-name.streamlit.app`

## Rebuild Android APK With Hosted URL

After you have the Streamlit URL, run:

```powershell
cd "C:\Users\venka\Downloads\New folder"
.\update_mobile_url_and_build.ps1 -AppUrl "https://your-app-name.streamlit.app"
```

The APK will be created at:

`mobile\android-webview\app\build\outputs\apk\debug\app-debug.apk`
