# Inkwell: Full-Stack Blog with DevOps CI/CD

A server-rendered blogging site (Flask + MySQL) deployed to AWS EC2 with Docker Compose, Nginx and a GitHub Actions pipeline. The focus is DevOps, so the frontend is plain HTML/CSS/Jinja2.

## Features
Register / login / logout, create / edit / delete your own posts, search, pagination, comments (delete your own), profile and "My posts" pages, `/health` endpoint.

## Architecture
```mermaid
flowchart LR
    U[Browser] --> N[Nginx :80]
    N --> F[Flask + Gunicorn :5000]
    F --> M[(MySQL :3306)]
    subgraph EC2 / Docker Compose network
    N
    F
    M
    end
```
```mermaid
flowchart LR
    Dev[git push main] --> GH[GitHub] --> GA[GitHub Actions]
    GA --> T[Test: pytest] --> B[Build: docker build] --> D[Deploy: SSH to EC2]
    D --> C[docker compose up -d --build] --> H[curl /health]
```
Only Nginx publishes a port (80). Flask is `expose`d to the Docker network only. MySQL publishes nothing.

## Tech stack
Python, Flask, Flask-SQLAlchemy, PyMySQL, Flask-Bcrypt, python-dotenv, Gunicorn, MySQL 8, pytest, Docker, Docker Compose, Nginx, GitHub Actions, AWS EC2, Linux, SSH.

## Folder structure
```
app/            __init__.py (factory, CSRF), config.py, models.py, auth.py, routes.py
templates/      Jinja2 pages          static/  css + js
tests/          pytest (auth, posts, comments, search)
nginx/nginx.conf   Dockerfile   docker-compose.yml   init_db.py   run.py
.github/workflows/ci-cd.yml
```

## Environment variables
Copy `.env.example` to `.env` and edit. **Never commit `.env`** (it is in `.gitignore`). `.env.example` holds placeholders only.

| Variable | Purpose |
|---|---|
| DB_HOST / DB_PORT / DB_NAME / DB_USER / DB_PASSWORD | MySQL connection. If `DB_HOST` is empty, the app uses a local SQLite file (handy for quick local dev). |
| DB_ROOT_PASSWORD | MySQL root password (used by the MySQL container) |
| SECRET_KEY | Signs session cookies. Generate: `python -c "import secrets; print(secrets.token_hex(32))"` |

## Local setup (Windows + VS Code)
1. Install: Python 3.12 (tick "Add to PATH"), Git, VS Code, Docker Desktop.
2. In PowerShell inside the project folder:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
copy .env.example .env              # then edit .env; for quick local dev leave DB_HOST empty
python run.py                       # http://127.0.0.1:5000
pytest -v                           # run the tests
```
Create the tables once for local dev: `python init_db.py` (run before `python run.py`).

## Docker setup
```powershell
copy .env.example .env      # edit passwords + SECRET_KEY, keep DB_HOST=mysql
docker compose up -d --build
docker ps                   # expect blog-mysql (healthy), blog-web (healthy), blog-nginx
docker compose logs -f      # Ctrl+C to stop following
curl http://localhost/health   # {"database":"up","status":"ok"}
docker compose down         # stop (data stays in the mysql_data volume)
docker compose down -v      # stop AND delete the database volume
```
Open http://localhost. Test: register, log in, write a post, edit it, comment, search, delete.

## Git workflow
```bash
git init && git branch -M main
git add . && git commit -m "Initial commit"
git checkout -b dev                      # integration branch
git checkout -b feature/comments         # one branch per feature
git add . && git commit -m "Add comments"
git checkout dev && git merge feature/comments
git checkout main && git merge dev
git remote add origin https://github.com/<you>/blog-devops-project.git
git push -u origin main && git push origin dev
git pull origin main                     # fetch + merge remote changes
git status ; git branch ; git log --oneline
```
Pull requests into `main`/`dev` run the tests and build only. Pushes to `main` also deploy.

## CI/CD workflow (`.github/workflows/ci-cd.yml`)
1. **test**: checkout, set up Python, install deps, `pytest`
2. **build**: `docker build` (proves the image builds)
3. **deploy** (push to `main` only): SSH to EC2, `git pull`, `docker compose up -d --build`, poll `/health`; the job fails (and prints logs) if the app does not come up.

GitHub repo, Settings, Secrets and variables, Actions, add:
`EC2_HOST` (public IP/DNS), `EC2_USERNAME` (`ec2-user` on Amazon Linux, `ubuntu` on Ubuntu), `EC2_SSH_KEY` (full contents of the `.pem` file, including BEGIN/END lines).

## AWS EC2 deployment (Amazon Linux 2023)
1. **Launch instance**: EC2, Launch instance, name `blog-server`, AMI *Amazon Linux 2023*, type `t2.micro`/`t3.micro` (free tier), create a key pair (RSA, `.pem`) and keep the file safe.
2. **Security group** inbound rules: SSH 22 (source: *My IP*), HTTP 80 (0.0.0.0/0). **Do not open 3306 or 5000.**
3. **Connect**:
```powershell
ssh -i C:\path\key.pem ec2-user@PUBLIC_IP
```
4. **Install tools on the server**:
```bash
sudo dnf update -y
sudo dnf install -y git docker
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user && exit      # log in again so the group applies
# Docker Compose plugin
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
docker --version && docker compose version
```
5. **Clone and configure** (public repo; for a private repo add a read-only deploy key):
```bash
git clone https://github.com/<you>/blog-devops-project.git
cd blog-devops-project
cp .env.example .env && nano .env      # strong passwords, new SECRET_KEY, DB_HOST=mysql
docker compose up -d --build
curl http://localhost/health
```
6. Browse to `http://PUBLIC_IP`. Nginx runs as a container (no separate install needed). From now on, every push to `main` redeploys automatically.

## SSH essentials
SSH gives an encrypted remote shell. You keep the **private key** (`.pem`); AWS places the matching **public key** on the instance. The username depends on the AMI: Amazon Linux `ec2-user`, Ubuntu `ubuntu`, Debian `admin`. Linux/macOS: `chmod 400 key.pem`.

| Error | Cause / fix |
|---|---|
| `Connection timed out` | Security group has no port 22 rule for your current IP, instance stopped, or wrong IP |
| `Permission denied (publickey)` | Wrong username, wrong key, or key pasted incorrectly into the secret |
| `UNPROTECTED PRIVATE KEY FILE` | `chmod 400 key.pem` (Windows: restrict file permissions to your user) |
| `Connection refused` | sshd not running or wrong port |

## Troubleshooting
| Symptom | Check |
|---|---|
| Site not loading | `docker ps`; `curl -i http://localhost`; security group has port 80; `sudo ss -tulpn \| grep :80` |
| Container stopped/restarting | `docker ps -a`; `docker compose logs --tail=100 web` |
| Nginx 502 Bad Gateway | Flask is down or unhealthy: `docker compose logs web`; `docker exec blog-nginx nginx -t` |
| Flask error | `docker compose logs -f web` shows the traceback |
| MySQL connection error | `.env` values match; `DB_HOST=mysql`; `docker compose logs mysql`; if you changed the password after first start run `docker compose down -v` (deletes data) |
| Port 80 in use | `sudo ss -tulpn \| grep :80`; stop the other service (`sudo systemctl stop httpd`) |
| Docker build failure | Read the failing layer in `docker compose build --no-cache`; check `requirements.txt` |
| Actions failure | Open the failed step in the Actions tab; for deploy, verify the three secrets and that the repo is cloned at `~/blog-devops-project` |

Useful Linux commands: `df -h` (disk), `free -h` (memory), `top` (CPU), `ps aux`, `ss -tulpn` (listening ports), `systemctl status docker`, `journalctl -u docker --since "10 min ago"`, `docker compose logs nginx`, `docker stats`.

## Security notes (Version 1)
bcrypt password hashing, secrets only in `.env`, SQLAlchemy parameterized queries, input validation, CSRF tokens on every POST, HttpOnly + SameSite session cookies, ownership checks (403) on edit/delete, non-root container user, MySQL and Flask not publicly exposed, restricted security group. Set `SESSION_COOKIE_SECURE=true` after enabling HTTPS.

## Screenshots
Add screenshots to `docs/` and link them here (home, post, my posts, Actions run, `docker ps` on EC2).

## Future improvements (Versions 2/3, not implemented)
HTTPS with Let's Encrypt, AWS RDS (managed MySQL), S3 (uploads), ECR (image registry), Terraform (infrastructure as code), Ansible (server config), CloudWatch / Prometheus / Grafana (monitoring), Trivy and SonarQube (security/code scanning), Jenkins or ArgoCD, Kubernetes/EKS.
