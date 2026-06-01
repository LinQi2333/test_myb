# 鸣潮抽卡欧非分析系统

一个前后端分离的抽卡记录分析系统：

- 后端：Django + Django REST Framework
- 前端：Vue 3 + TypeScript + Vite
- 用户系统：注册、登录、当前用户信息
- 游戏账号：每个用户可绑定多个《鸣潮》游戏账号
- 抽卡分析：按游戏账号统计总抽数、五星/四星数量、五星平均抽数、保底进度、欧非评级、卡池分布

## 目录

```text
backend/                 Django API 服务
  config/                Django 项目配置
  apps/
    accounts/            用户认证模块
    gacha/               游戏账号、抽卡记录和欧非分析模块
frontend/                Vue + TypeScript 前端
  src/                   前端源码
```

## 后端启动

项目版本要求：Python 3.11.15、Django 5.2.14、Django REST Framework 3.17.1。

如果系统 PATH 中没有 `python`，直接使用项目根目录下的 `.venv\Scripts\python.exe`。

```powershell
cd backend
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

## 前端启动

需要 Node.js 20+。

```powershell
cd frontend
npm install
npm run dev
```

默认前端地址：`http://127.0.0.1:5173`

默认 API 地址：`http://127.0.0.1:8000/api`

如需修改 API 地址，在 `frontend/.env` 中设置：

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

## 自动同步抽卡记录

1. 登录系统并绑定游戏账号。
2. 在《鸣潮》游戏内打开对应卡池的“唤取记录”页面。
3. 复制游戏内打开的抽卡记录页面链接，通常包含 `player_id`、`svr_id`、`resources_id`、`gacha_type`、`record_id` 等参数。
4. 回到系统，在账号详情里的“自动同步抽卡记录”输入框粘贴链接并同步。

说明：该同步依赖游戏内抽卡记录页使用的临时链接。链接过期或游戏接口调整时，同步可能失败，需要重新从游戏内获取新的记录链接。
