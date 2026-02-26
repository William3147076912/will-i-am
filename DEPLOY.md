# Deploy Guide

## Free Option (Recommended): Streamlit Community Cloud

### 1) Push this project to GitHub

```bash
git init
git add .
git commit -m "init streamlit dashboard"
git branch -M main
git remote add origin <YOUR_GITHUB_REPO_URL>
git push -u origin main
```

### 2) Create app on Streamlit Cloud

1. Open `https://share.streamlit.io/`
2. Sign in with GitHub
3. Click `New app`
4. Set:
   - Repository: your repo
   - Branch: `main`
   - Main file path: `app.py`
5. Click `Deploy`

After deploy, you will get a public URL.

### 3) Update app later

```bash
git add .
git commit -m "update dashboard"
git push
```

Streamlit Cloud will redeploy automatically.

## Local Windows Start

- Double-click `start.bat`
- Or run:

```powershell
.\start.ps1
```

Open: `http://localhost:8501`

## Docker Deploy

```bash
docker build -t will-i-am-dashboard .
docker run -d --name will-i-am -p 8501:8501 will-i-am-dashboard
```

Open: `http://<SERVER_IP>:8501`

