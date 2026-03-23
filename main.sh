uvicorn api.app:app --host 192.168.1.78 --port 3264

# 開啟前端
cd frontend
npm run dev -- --host 192.168.1.78 --port 3265