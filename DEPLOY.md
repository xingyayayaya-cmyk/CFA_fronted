# CFA 金融宝典 · 部署指南（方案 A：FastAPI 一体托管）

目标：把「前端单页 + FastAPI 后端」作为一个整体，跑在一台有公网 IP 的 Linux 服务器上，
用 Caddy 反代到你的域名并自动配置 HTTPS，所有人通过域名访问。

---

## 一、准备工作（你需要提供的）

1. **一台 Linux 服务器**（推荐 Ubuntu 22.04+，1核2G 起步）。
   - 阿里云 / 腾讯云 / 华为云 / 国外 VPS 均可。
   - 记下它的 **公网 IP**。
2. **一个域名**（你已有），并把域名的 **A 记录**指向服务器公网 IP。
3. **Gitee 仓库**已存在：`gitee.com:xxyzxm/cfa-frontend.git`（本仓库）。
4. **DeepSeek 密钥**（已在本地 .env，服务器上重新填一份）。

> 如果你不想买服务器，也可以走 PaaS（Render / Railway）：它们会自动给 HTTPS 域名，
> 只需把仓库连上去、设置启动命令 `uvicorn app.main:app --host 0.0.0.0 --port $PORT`，
> 并在平台环境变量里填 LLM_*。详见文末「PaaS 备选」。

---

## 二、本地：整理代码并推送到 Gitee（由助手执行）

仓库内已包含：
- 后端 `app/`、脚本 `ai/`
- 前端 `frontend/index.html`（单文件应用，已恢复）
- 题库 `data/questions/*.jsonl`、`data/knowledge/core_cards.json`（已在 git）
- 部署文件：`Dockerfile`、`docker-compose.yml`、`Caddyfile`、`cfa.service`、`.env.example`

**不会被提交**：`.venv/`（虚拟环境）、`.env`（含密钥）、`*.db`（数据库，运行时自动建）、
`frontend/dist/`（Vue 残留，已 gitignore）、`gen_bat.py` / `gen_vbs.py`（本地辅助脚本）。

推送命令（助手在确认后执行）：
```bash
git add -A
git commit -m "feat: 方案A 部署脚手架 + 恢复前端单页应用"
git push origin master   # 或 main，视仓库默认分支
```

---

## 三、服务器：拉代码 + 起服务（在服务器上执行）

### 方式 1：Docker（推荐，环境一致）

```bash
# 1) 装 Docker（若未装）
curl -fsSL https://get.daocloud.io/docker | bash   # 国内镜像
# 或官方：curl -fsSL https://get.docker.com | sh
sudo systemctl enable --now docker

# 2) 拉代码
git clone git@gitee.com:xxyzxm/cfa-frontend.git /opt/cfa-bible
cd /opt/cfa-bible

# 3) 建 .env（复制模板后填入真实 DeepSeek 密钥）
cp .env.example .env
nano .env        # 把 LLM_API_KEY 改成真实值，其余保持默认

# 4) 起服务
docker compose up -d --build

# 5) 验证
curl http://127.0.0.1:8000/api/health
```

### 方式 2：直接跑（不用 Docker）

```bash
git clone git@gitee.com:xxyzxm/cfa-frontend.git /opt/cfa-bible
cd /opt/cfa-bible
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env && nano .env
sudo cp cfa.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now cfa
```

---

## 四、服务器：装 Caddy 并反代到域名

```bash
# 安装 Caddy（Ubuntu）
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update && sudo apt install -y caddy

# 写入配置（把域名换成你的）
cp Caddyfile /etc/caddy/Caddyfile
nano /etc/caddy/Caddyfile      # 改 your-domain.com 为真实域名
sudo systemctl reload caddy
```

Caddy 会自动向 Let's Encrypt 申请证书，访问 `https://你的域名` 即是 HTTPS。

---

## 五、DNS 设置（在你的域名控制台）

添加一条记录：
- 类型：`A`
- 主机名：`@`（或 `www`，看你想要哪个）
- 值：服务器公网 IP

等几分钟生效，浏览器打开 `https://你的域名` 即可。

---

## 六、PaaS 备选（不想管服务器）

以 Render 为例：
1. 登录 Render → New → Web Service → 连接 Gitee 仓库。
2. Build Command：`pip install -r requirements.txt`
3. Start Command：`uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. 在 Environment 里加 `LLM_PROVIDER` / `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL`。
5. Render 会给你一个 `xxx.onrender.com` 的 HTTPS 地址（也可在 Settings 里绑自己的域名）。

---

## 七、日常运维

- 更新代码：`git pull && docker compose up -d --build`（Docker）或 `git pull && sudo systemctl restart cfa`
- 看日志：`docker compose logs -f`（Docker）或 `journalctl -u cfa -f`
- 停止：`docker compose down` / `sudo systemctl stop cfa`
