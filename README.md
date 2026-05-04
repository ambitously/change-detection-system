# 遥感变化检测系统 - Web版

## 环境准备

### 后端 (Python)
```bash
cd backend
pip install -r requirements.txt
python main.py
```

### 前端 (Node.js)
```bash
cd frontend
npm install
npm run dev
```

## 访问
- 前端: http://localhost:3029
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs

## 技术栈
- 前端: Vue3 + TypeScript + Element Plus + ECharts
- 后端: Python FastAPI
- 通信: REST API + WebSocket