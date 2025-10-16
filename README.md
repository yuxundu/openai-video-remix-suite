
# OpenAI Video Remix Suite (All-OpenAI)
包含：
- `streamlit_app/`：前端应用（全部用 OpenAI 完成：转写 / 高光 / 双语字幕 / 视频号元素）。
- `agent_service/`：AgentKit 外部服务（FastAPI + `openapi.json`）。

## 启动 Streamlit
```bash
cd streamlit_app
pip install -r requirements.txt
export OPENAI_API_KEY=sk-...
streamlit run app.py
```

## 启动 Agent 服务
```bash
cd agent_service
pip install -r requirements.txt
export OPENAI_API_KEY=sk-...
uvicorn server:app --host 0.0.0.0 --port 8000
```
将 `http://<host>:8000/openapi.json` 提供给 ChatGPT 作为工具，即可在对话中调用。
