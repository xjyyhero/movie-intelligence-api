# CineQuest

中文 | [English](./README.md)

CineQuest v0.1 是一个自托管电影智能原型：包含 Flask API 和 React 仪表盘，支持 CSV 电影数据导入、模糊搜索、私人播放列表、本地账号管理和 API 使用统计。

## 功能

- JWT 身份认证，内置管理员和普通用户种子账号
- 登录后的本地用户可以管理账号和数据导入
- 支持导入电影和演职员 CSV 数据集
- 电影、演员和工作人员查询 API
- 支持按电影标题、演员姓名和工作人员姓名进行模糊搜索
- 面向登录用户的私有播放列表管理
- API 使用日志记录，并支持导出 CSV 和 PNG 分析结果
- 通过 Flask-RESTX 提供 Swagger 接口文档
- 自动化 API 测试，覆盖认证、导入、搜索、播放列表和报表功能

## 技术栈

后端：Python、Flask、Flask-RESTX、SQLAlchemy、SQLite、RapidFuzz、Matplotlib、Pytest。

前端：React、Vite、TypeScript、原生 CSS。

## 项目结构

```text
movie-intelligence-api/
├── src/
│   ├── app.py
│   ├── auth.py
│   ├── config.py
│   ├── helper.py
│   ├── middleware.py
│   ├── models.py
│   ├── movies.py
│   ├── playlist.py
│   ├── seed.py
│   └── state.py
├── tests/
│   └── test_api.py
├── data/
│   ├── movies.csv
│   └── credits.csv
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.ts
├── run.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 快速开始

创建本地配置：

```bash
cp .env.example .env
```

启动 Flask API：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

打开 `http://localhost:5000/` 查看 Swagger API 文档。

在另一个终端启动 React 仪表盘：

```bash
cd frontend
npm install
npm run dev
```

打开 `http://127.0.0.1:5173/` 使用 Movie Intelligence Dashboard。Vite 会把 `/api` 请求代理到 `http://127.0.0.1:5000`，因此 Flask API 必须保持运行。

## Docker Compose

```bash
cp .env.example .env
docker compose up -d
```

- API 文档：`http://127.0.0.1:5000/`
- 仪表盘：`http://127.0.0.1:5173/`
- SQLite 数据：`./data/app.db`

开发环境种子账号：

- 管理员：`admin` / `admin`
- 用户：`user` / `user`

仪表盘支持 JWT 登录、按电影标题/演员/工作人员搜索、查看电影详情、管理私有播放列表、查看并导出 PNG/CSV 使用分析，以及本地用户管理和数据导入流程。

## 测试

```bash
python -m pytest -q
```

API 测试套件覆盖身份认证、本地账号管理、电影导入、模糊搜索、播放列表管理和分析结果导出。

前端构建：

```bash
cd frontend
npm install
npm run build
```

## 路线图

- v0.1：项目整理、环境变量配置、Docker Compose、后端测试、前端构建
- v0.2：本地媒体目录扫描和 `media_files`
- v0.3：元数据同步
- v0.4：观影记录
- v0.5：推荐系统
- v0.6：成就系统
