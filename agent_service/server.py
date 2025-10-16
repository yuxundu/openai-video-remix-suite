
import os
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from openai import OpenAI

# Load environment variables
load_dotenv()

app = FastAPI(title="OpenAI Video Remix Agent")
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL")
)

class TextIn(BaseModel):
    text: str

@app.post("/transcribe/text", response_class=PlainTextResponse)
async def transcribe_text(file: UploadFile = File(...)):
    data = await file.read()
    with open("tmp.bin","wb") as f: f.write(data)
    with open("tmp.bin","rb") as f:
        r = client.audio.transcriptions.create(model="gpt-4o-mini-transcribe", file=f, response_format="text")
    return r.text

@app.post("/transcribe/srt", response_class=PlainTextResponse)
async def transcribe_srt(file: UploadFile = File(...)):
    data = await file.read()
    with open("tmp.bin","wb") as f: f.write(data)
    with open("tmp.bin","rb") as f:
        r = client.audio.transcriptions.create(model="whisper-1", file=f, response_format="srt")
    return r.text

@app.post("/to_srt", response_class=PlainTextResponse)
async def to_srt(body: TextIn):
    sys = "你是字幕排版器。输出合法 SRT。"
    usr = "将下述文本排版为英文 SRT：\n" + body.text
    r = client.chat.completions.create(model="gpt-4.1", temperature=0.2,
                                       messages=[{"role":"system","content":sys},{"role":"user","content":usr}])
    return r.choices[0].message.content

@app.post("/highlights_csv", response_class=PlainTextResponse)
async def highlights_csv(body: TextIn):
    prompt = f"将下面内容转为高光 CSV（start_sec,end_sec,hook_or_point,quote_or_summary,broll_ideas）：\n{body.text}"
    r = client.chat.completions.create(model="gpt-4.1", temperature=0.2, messages=[{"role":"user","content":prompt}])
    return r.choices[0].message.content

@app.post("/bilingual_srt", response_class=PlainTextResponse)
async def bilingual_srt(body: TextIn):
    sys = "你是字幕翻译器，保持编号与时间轴不变。每段英文下面添加一行中文。"
    usr = "将下方英文 SRT 转为中英双语：\n" + body.text
    r = client.chat.completions.create(model="gpt-4.1", temperature=0.2,
                                       messages=[{"role":"system","content":sys},{"role":"user","content":usr}])
    return r.choices[0].message.content

@app.post("/wechat_elements", response_class=PlainTextResponse)
async def wechat_elements(body: TextIn):
    prompt = f"""
生成视频号上传元素：
1) 标题x5（<=22字）
2) 简介（120–300字，含“我要模板”CTA）
3) 话题（#开头，3–6个）
4) 首评置顶
5) 1080x1920封面主标题（文本）
内容：{body.text}
"""
    r = client.chat.completions.create(model="gpt-4.1", temperature=0.9, messages=[{"role":"user","content":prompt}])
    return r.choices[0].message.content
