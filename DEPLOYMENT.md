# Free Hosting

The easiest free host for this app is Streamlit Community Cloud.

## Prepare

1. Create a GitHub repository.
2. Upload these project files:
   - `app.py`
   - `job_agent.py`
   - `config.yaml`
   - `requirements.txt`
   - `.streamlit/config.toml`
   - `README.md`
3. Do not upload passwords.
4. Do not upload private resumes unless the GitHub repository is private.

## Deploy On Streamlit Community Cloud

1. Go to `https://share.streamlit.io/`
2. Sign in with GitHub.
3. Choose **New app**.
4. Select your repository and branch.
5. Set main file path to `app.py`.
6. Click **Deploy**.

Streamlit Community Cloud deploys apps from GitHub and reads dependencies from `requirements.txt`.

## Important Hosting Note

The hosted app will not have access to files on your laptop, including:

`C:\Users\venka\OneDrive\Desktop\Resume\Venkata Shiva M (2).pdf`

For a hosted version, either:

- keep resume extraction local, or
- add a secure resume upload field later, or
- deploy with a private repository and private data handling.
