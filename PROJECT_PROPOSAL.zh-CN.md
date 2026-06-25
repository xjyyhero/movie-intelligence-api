# CineQuest 项目书

## 1. 项目概述

CineQuest 是一个面向 NAS、家庭服务器和个人电脑的自托管私人影库系统。项目以本地电影库管理为基础，结合电影元数据同步、个性化推荐、观影记录和游戏化成就系统，帮助用户管理自己的电影收藏，并更有趣地记录和探索观影过程。

项目目标不是重新实现一个播放器，也不是做一个 IMDb 克隆，而是提供一个可以部署在个人设备上的电影库管理和推荐中心：

- 管理本地电影文件和元数据
- 记录用户看过、想看、收藏和评分的电影
- 根据用户偏好推荐下一部适合观看的电影
- 用成就系统激励用户探索不同类型、导演、演员、年代和国家的电影
- 保护用户隐私，数据默认保存在本地

## 2. 项目背景

很多用户会在 NAS、移动硬盘或家庭服务器中保存大量电影资源，但这些资源通常存在几个问题：

- 文件散落在目录中，缺少统一管理界面
- 文件名不规范，难以快速查找和筛选
- 缺少海报、简介、演员、导演、类型等元数据
- 用户不知道今晚该看什么
- 观影记录分散，无法形成长期统计
- 传统媒体库工具更偏播放和刮削，缺少个性化推荐和游戏化体验

与此同时，推荐系统项目通常停留在算法演示层面，缺少真实使用场景。CineQuest 希望把推荐系统和私人影库结合起来，让推荐算法服务于用户自己的电影收藏。

## 3. 项目定位

一句话定位：

> 一个带有个性化推荐和游戏成就系统的自托管私人电影库。

目标用户：

- NAS 用户
- 家庭影音库用户
- 喜欢整理电影收藏的人
- 想记录观影历史的人
- 想学习推荐系统和全栈项目开发的开发者
- 希望部署开源自托管应用的用户

项目关键词：

- Self-hosted
- NAS friendly
- Movie library
- Recommendation system
- Watch history
- Achievement system
- Privacy first
- Docker deployable

## 4. 核心功能

### 4.1 私人影库管理

系统可以扫描用户配置的本地电影目录，建立私人影库。

主要功能：

- 配置一个或多个电影目录
- 扫描本地视频文件
- 解析文件名中的电影标题、年份、清晰度等信息
- 生成本地电影条目
- 支持手动编辑和重新匹配
- 支持按标题、年份、类型、演员、导演搜索
- 支持收藏、想看、已看、评分等状态

### 4.2 电影元数据同步

系统可以通过公开数据源补充电影信息。

可选数据源：

- TMDB API：海报、简介、演员、导演、剧照、流行度
- IMDb Non-Commercial Datasets：标题、年份、类型、评分、演职员基础信息
- MovieLens：推荐系统训练和算法演示数据
- 用户手动导入的 CSV 数据

设计原则：

- 不在 GitHub 仓库中直接打包大规模第三方数据
- 提供导入脚本和同步任务
- 外部 API key 通过 `.env` 配置
- 元数据本地缓存，减少重复请求
- 数据源更新采用手动同步和定时同步结合

### 4.3 观影记录系统

用户可以记录每次观影行为。

主要功能：

- 标记电影为已看
- 添加观影时间
- 添加个人评分
- 添加短评或备注
- 记录观看来源：本地库、推荐、播放列表等
- 支持重复观影记录
- 展示观影日历和年度统计

可统计内容：

- 已看电影总数
- 本月/今年观影数量
- 最常看的类型
- 最常看的导演和演员
- 不同年代电影占比
- 不同国家/地区电影占比
- 平均评分

### 4.4 个性化推荐系统

推荐系统分为库内推荐和库外推荐。

第一阶段重点做库内推荐，即从用户已有电影库中推荐下一部值得看的电影。

推荐类型：

- 热门未看电影
- 高评分未看电影
- 根据收藏电影推荐相似电影
- 根据用户评分推荐相似类型
- 根据导演、演员、类型、关键词推荐
- 根据观影时长推荐
- 根据成就进度推荐

推荐解释示例：

- 因为你喜欢《Inception》，所以推荐这部同类型科幻片
- 这部电影可以推进“科幻入门”和“诺兰宇宙”两个成就
- 你最近常看 1990s 犯罪片，这部电影符合你的偏好
- 这是一部你库中未看的高评分电影

推荐算法演进：

1. 规则推荐
2. 基于内容的相似推荐
3. 用户画像推荐
4. 混合推荐
5. 可选向量检索和自然语言推荐

### 4.5 成就系统

成就系统是项目的重要特色。系统会根据用户的观影记录、影库整理进度和推荐使用情况自动解锁成就。

成就类型：

- 观影数量成就
- 类型探索成就
- 导演/演员成就
- 年代成就
- 国家/地区成就
- 影库整理成就
- 推荐系统成就
- 隐藏成就

成就示例：

- 第一部电影：记录第一部已看电影
- 百片达成：看完 100 部电影
- 科幻入门：看完 10 部科幻电影
- 恐怖片幸存者：看完 10 部恐怖电影
- 诺兰宇宙：看完 5 部 Christopher Nolan 电影
- 世界电影旅行者：看过 10 个国家/地区的电影
- 80 年代回溯：看完 10 部 1980s 电影
- 听劝一次：看完一部系统推荐的电影
- 推荐信任度：看完 10 部系统推荐的电影
- 整理大师：影库中 95% 以上电影拥有完整元数据

成就系统设计原则：

- 成就规则尽量配置化
- 用户可以查看未解锁成就进度
- 支持隐藏成就
- 支持成就稀有度
- 推荐系统可以结合成就进度生成推荐理由

## 5. 技术方案

### 5.1 当前基础

现有项目已经具备以下基础：

- Flask REST API
- Flask-RESTX Swagger 文档
- SQLAlchemy 数据模型
- SQLite 本地数据库
- JWT 登录认证
- 管理员和普通用户角色
- CSV 电影数据导入
- 电影、演员、工作人员搜索
- 私人播放列表
- API 使用统计
- React + Vite 前端 Dashboard
- Pytest 自动化测试

这些能力可以作为 CineQuest 的 v0.1 基础。

### 5.2 后端技术栈

推荐技术栈：

- Python
- Flask
- Flask-RESTX
- SQLAlchemy
- SQLite
- APScheduler 或 Celery/RQ
- Pandas
- RapidFuzz
- scikit-learn
- Pytest

SQLite 适合个人部署和 NAS 场景。后续可以保留 PostgreSQL 作为可选高级部署方式。

### 5.3 前端技术栈

推荐技术栈：

- React
- TypeScript
- Vite
- 原生 CSS 或轻量 UI 组件
- 图表库可选 Recharts / ECharts

前端页面应偏向工具型后台和媒体库体验，重点是高效浏览、筛选、搜索和记录。

### 5.4 部署方案

项目应优先支持 Docker Compose。

目标部署方式：

```bash
docker compose up -d
```

典型目录结构：

```text
cinquest/
├── docker-compose.yml
├── .env
├── data/
│   ├── app.db
│   ├── metadata/
│   └── posters/
└── media/
    └── movies/
```

环境变量示例：

```env
JWT_SECRET_KEY=change-me
DATABASE_URL=sqlite:////app/data/app.db
MEDIA_ROOT=/media/movies
TMDB_API_KEY=
SYNC_SCHEDULE=0 3 * * *
```

## 6. 数据模型设计

核心表设计：

```text
users
- id
- username
- password_hash
- role
- is_active
- created_at

movies
- id
- title
- original_title
- year
- overview
- runtime
- genres
- poster_path
- tmdb_id
- imdb_id
- vote_average
- metadata_status
- created_at
- updated_at

media_files
- id
- movie_id
- file_path
- file_name
- file_size
- resolution
- video_codec
- audio_codec
- detected_title
- detected_year
- scan_status
- created_at

watch_events
- id
- user_id
- movie_id
- watched_at
- rating
- note
- source
- created_at

playlists
- id
- user_id
- name
- created_at

playlist_movies
- playlist_id
- movie_id

achievements
- id
- code
- title
- description
- category
- icon
- rule_type
- threshold
- is_hidden

user_achievements
- id
- user_id
- achievement_id
- progress
- is_unlocked
- unlocked_at

recommendation_events
- id
- user_id
- movie_id
- reason
- score
- algorithm
- accepted
- created_at

sync_jobs
- id
- source
- status
- started_at
- finished_at
- records_added
- records_updated
- error_message
```

## 7. 系统架构

```text
React Dashboard
        |
        v
Flask REST API
        |
        +--> SQLite Database
        |
        +--> Media Scanner
        |
        +--> Metadata Sync Worker
        |
        +--> Recommendation Engine
        |
        +--> Achievement Engine
        |
        +--> Local Poster Cache
```

模块说明：

- API Server：提供认证、影库、推荐、成就、同步任务接口
- Media Scanner：扫描本地电影文件
- Metadata Sync Worker：同步 TMDB / IMDb 等元数据
- Recommendation Engine：生成推荐结果和推荐理由
- Achievement Engine：计算成就进度和解锁状态
- Frontend Dashboard：提供用户操作界面

## 8. 开发路线图

### v0.1 当前项目整理

目标：把现有项目整理成可继续扩展的基础版本。

任务：

- 修复配置硬编码问题
- 使用 `.env` 管理配置
- 整理 README
- 补充 Dockerfile 和 docker-compose
- 确保后端测试通过
- 确保前端可以 build
- 增加项目截图和开源说明

### v0.2 私人影库

目标：支持管理本地电影文件。

任务：

- 增加媒体目录配置
- 增加本地文件扫描
- 增加文件名解析
- 增加 `media_files` 表
- 增加电影库页面
- 支持手动匹配和编辑电影

### v0.3 元数据增强

目标：让电影库有完整海报和详情。

任务：

- 接入 TMDB API
- 增加元数据同步任务
- 缓存海报和详情
- 支持同步状态展示
- 支持失败重试

### v0.4 观影记录

目标：支持用户长期记录观影历史。

任务：

- 增加已看、想看、收藏、评分
- 增加观影事件
- 增加观影日历
- 增加个人统计页面
- 支持导出观影记录

### v0.5 推荐系统

目标：提供可解释的个性化推荐。

任务：

- 增加推荐 API
- 实现热门未看推荐
- 实现内容相似推荐
- 实现用户画像推荐
- 增加推荐解释
- 增加推荐反馈记录

### v0.6 成就系统

目标：加入游戏化长期激励。

任务：

- 增加成就定义
- 增加成就计算引擎
- 增加成就墙页面
- 增加成就进度条
- 增加隐藏成就
- 推荐系统结合成就进度

### v1.0 开源稳定版

目标：形成可公开发布的第一个稳定版本。

任务：

- 完善部署文档
- 完善测试覆盖
- 添加 GitHub Actions
- 添加 License
- 添加贡献指南
- 添加示例数据
- 添加项目截图
- 发布 v1.0 tag

## 9. API 设计草案

认证：

```text
POST /api/auth/login
GET  /api/auth/users
POST /api/auth/users
```

影库：

```text
GET  /api/library/movies
GET  /api/library/movies/{id}
PATCH /api/library/movies/{id}
POST /api/library/scan
GET  /api/library/files
```

元数据：

```text
POST /api/metadata/sync
GET  /api/metadata/jobs
POST /api/metadata/match/{movie_id}
```

观影记录：

```text
POST /api/watch-events
GET  /api/watch-events
GET  /api/watch-stats
```

推荐：

```text
GET  /api/recommendations
GET  /api/recommendations/similar/{movie_id}
POST /api/recommendations/{movie_id}/feedback
```

成就：

```text
GET  /api/achievements
GET  /api/achievements/me
POST /api/achievements/recalculate
```

## 10. 推荐算法设计

第一阶段可以采用简单但可解释的混合评分：

```text
final_score =
  content_similarity_score * 0.35
  + user_preference_score * 0.30
  + global_rating_score * 0.15
  + achievement_progress_score * 0.15
  + freshness_score * 0.05
```

评分维度：

- 内容相似度：类型、导演、演员、关键词、简介
- 用户偏好：历史评分、收藏、播放列表
- 全局质量：外部评分、本地评分
- 成就推进：是否能推进接近完成的成就
- 新鲜度：避免重复推荐同一批电影

推荐结果需要返回解释：

```json
{
  "movie_id": 123,
  "title": "Blade Runner",
  "score": 0.87,
  "reasons": [
    "Matches your interest in science fiction",
    "Shares director or genre patterns with movies you rated highly",
    "Progresses achievement: 80s Retrospective"
  ]
}
```

## 11. 成就规则设计

成就可以使用 YAML 配置，便于开源用户自定义。

示例：

```yaml
- code: first_watch
  title: First Screening
  description: Mark your first movie as watched.
  category: watch_count
  metric: watched_movies_total
  threshold: 1
  hidden: false

- code: sci_fi_10
  title: Sci-Fi Initiate
  description: Watch 10 science fiction movies.
  category: genre
  metric: watched_movies_by_genre
  params:
    genre: Science Fiction
  threshold: 10
  hidden: false

- code: recommendation_trust_10
  title: Recommendation Trust
  description: Watch 10 movies recommended by the system.
  category: recommendation
  metric: watched_recommended_movies
  threshold: 10
  hidden: false
```

## 12. 开源项目规划

GitHub 仓库需要具备：

- 清晰 README
- 项目截图
- Docker Compose 一键部署
- `.env.example`
- 示例数据
- 测试命令
- Roadmap
- License
- Contributing 指南
- Issue 模板

README 推荐结构：

```text
# CineQuest

Self-hosted movie library with personal recommendations and achievements.

## Features
## Screenshots
## Quick Start
## Configuration
## Data Sources
## Roadmap
## Development
## License
```

## 13. 风险与注意事项

### 数据版权

项目不应直接打包第三方大规模电影数据。应提供导入脚本，让用户自行下载符合许可的数据。

### API 限流

TMDB 等外部 API 存在限流，需要本地缓存和失败重试。

### 推荐质量

早期推荐不需要追求复杂模型，重点是可解释和稳定。

### NAS 性能

NAS 设备性能有限，应避免重型服务依赖。默认部署应保持轻量。

### 隐私

观影记录属于个人数据，应默认存储在本地，不主动上传。

## 14. 项目亮点

CineQuest 的独特价值在于把三个方向结合起来：

1. 自托管私人影库
2. 个性化电影推荐
3. 游戏化成就系统

相比普通媒体库工具，CineQuest 更关注用户的观影行为、长期记录和探索体验。

相比普通推荐系统项目，CineQuest 有真实使用场景，不只是算法 demo。

相比普通观影记录工具，CineQuest 可以和用户自己的本地电影库结合，并部署在 NAS 上。

## 15. 总结

CineQuest 适合作为一个长期维护的开源项目。它基于现有 Movie Intelligence API 项目继续演进，技术路线清晰，功能边界明确，也具备真实用户场景。

短期目标是把当前项目整理成可部署的自托管电影库原型。中期目标是加入本地媒体扫描、元数据同步和观影记录。长期目标是形成一个具有推荐系统和成就系统特色的 NAS 友好型私人电影库。

