
import os, io, tempfile, datetime, zipfile
import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="All-OpenAI Video Remix", page_icon="🎬", layout="wide")
st.title("🎬 全 OpenAI：视频二创工具")

api_key = os.getenv("OPENAI_API_KEY", "")
base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
if not api_key:
    st.warning("未检测到 OPENAI_API_KEY", icon="⚠️")
with st.expander("Set OpenAI Configuration", expanded=(not api_key)):
    api_key = st.text_input("OPENAI_API_KEY", type="password", value=api_key)
    base_url = st.text_input("OPENAI_BASE_URL", value=base_url)
client = OpenAI(api_key=api_key, base_url=base_url) if api_key else None

if "video_path" not in st.session_state:
    st.session_state.video_path = None
if "transcript_txt" not in st.session_state:
    st.session_state.transcript_txt = ""
if "srt_en" not in st.session_state:
    st.session_state.srt_en = ""
if "srt_bi" not in st.session_state:
    st.session_state.srt_bi = ""
if "highlights_csv" not in st.session_state:
    st.session_state.highlights_csv = ""

st.header("1) 上传视频")
vf = st.file_uploader("选择视频", type=["mp4","mov","mkv","m4v"])
if vf:
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix="."+vf.name.split(".")[-1])
    tmp.write(vf.read()); tmp.flush()
    st.session_state.video_path = tmp.name
    st.success(f"已上传：{vf.name}")
    st.video(tmp.name)

st.header("2) 语音转写（OpenAI）")
colA, colB = st.columns(2)
with colA:
    st.subheader("A: gpt-4o-mini-transcribe → text")
    if st.button("转写为 text"):
        if not client or not st.session_state.video_path:
            st.error("请先设置 API Key 并上传视频"); st.stop()
        with open(st.session_state.video_path, "rb") as f:
            r = client.audio.transcriptions.create(model="gpt-4o-mini-transcribe", file=f, response_format="text")
        st.session_state.transcript_txt = r.text.strip()
        st.text_area("转写文本", st.session_state.transcript_txt, height=200)
with colB:
    st.subheader("B: whisper-1 → srt")
    if st.button("转写为 SRT"):
        if not client or not st.session_state.video_path:
            st.error("请先设置 API Key 并上传视频"); st.stop()
        with open(st.session_state.video_path, "rb") as f:
            r = client.audio.transcriptions.create(model="whisper-1", file=f, response_format="srt")
        st.session_state.srt_en = r.text
        st.text_area("英文 SRT", st.session_state.srt_en, height=200)

st.header("3) 文本 → 英文 SRT（用 GPT 排版）")
if st.button("从 text 生成 SRT"):
    if not client or not st.session_state.transcript_txt:
        st.error("需要转写文本"); st.stop()
    sys = "你是字幕排版器。输出合法 SRT（编号/时间轴/文本）。"
    usr = "将下述文本排版为英文 SRT：\n" + st.session_state.transcript_txt
    r = client.chat.completions.create(model="gpt-4.1", temperature=0.2,
                                       messages=[{"role":"system","content":sys},{"role":"user","content":usr}])
    st.session_state.srt_en = r.choices[0].message.content
st.text_area("英文 SRT 预览", st.session_state.srt_en, height=200)

st.header("4) 高光（Highlights）")
summary = st.text_area("粘贴摘要或带时间轴的高光文本", height=160)
if st.button("生成 highlights.csv"):
    if not client or not summary.strip():
        st.error("请粘贴高光文本"); st.stop()
    prompt = f"""将下面文本转为高光 CSV：列 start_sec,end_sec,hook_or_point,quote_or_summary,broll_ideas。
只输出 CSV：\n{summary}"""
    r = client.chat.completions.create(model="gpt-4.1", temperature=0.2, messages=[{"role":"user","content":prompt}])
    st.session_state.highlights_csv = r.choices[0].message.content
st.code(st.session_state.highlights_csv or "", language="csv")

st.header("5) 英文 SRT → 中英双语 SRT")
if st.button("生成双语 SRT"):
    if not client or not st.session_state.srt_en.strip():
        st.error("先提供英文 SRT"); st.stop()
    sys = "你是字幕翻译器，保持编号与时间轴不变。每段英文下面添加一行中文。"
    usr = "将下方英文 SRT 转为中英双语：\n" + st.session_state.srt_en
    r = client.chat.completions.create(model="gpt-4.1", temperature=0.2,
                                       messages=[{"role":"system","content":sys},{"role":"user","content":usr}])
    st.session_state.srt_bi = r.choices[0].message.content
st.text_area("双语 SRT", st.session_state.srt_bi, height=200)

st.header("6) 生成：视频号上传包（标题/简介/话题/首评/封面文案）")
context = st.text_area("粘贴高光 CSV 或 旁白/摘要", height=140)
if st.button("生成上传包 ZIP"):
    if not client:
        st.error("请设置 API Key"); st.stop()
    prompt = f"""
基于下述视频内容生成：
1) 标题x5（<=22字，爆款口语）；
2) 简介（120–300字，含CTA“我要模板”）；
3) 话题（#开头，3–6个）；
4) 首评置顶文案；
5) 1080x1920 封面主标题（文本）。
内容：{context}
"""
    r = client.chat.completions.create(model="gpt-4.1", temperature=0.9, messages=[{"role":"user","content":prompt}])
    elements_text = r.choices[0].message.content

    # 简单封面（ASCII-only）
    title_line = (elements_text.splitlines()[0] or "AI Video Remix").strip()[:18]
    cover_svg = f"""<?xml version='1.0' encoding='UTF-8'?>
<svg width='1080' height='1920' viewBox='0 0 1080 1920' xmlns='http://www.w3.org/2000/svg'>
  <rect width='1080' height='1920' fill='#0b0f1a'/>
  <rect x='80' y='220' width='920' height='4' fill='#5eead4' opacity='0.85'/>
  <text x='90' y='400' font-size='80' font-weight='800' fill='#ffffff'>{title_line}</text>
  <text x='90' y='520' font-size='46' font-weight='700' fill='#ffffff' opacity='0.9'>No face • Fast pace • Replicable</text>
</svg>"""

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("elements.txt", elements_text)
        z.writestr("cover_text_1080x1920.svg", cover_svg)
        if st.session_state.highlights_csv: z.writestr("highlights.csv", st.session_state.highlights_csv)
        if st.session_state.srt_bi: z.writestr("captions_bilingual.srt", st.session_state.srt_bi)
        elif st.session_state.srt_en: z.writestr("captions_en.srt", st.session_state.srt_en)
    st.download_button("下载 ZIP（视频号上传包）", data=buf.getvalue(), file_name="wechat_upload_kit.zip", mime="application/zip")

st.caption("说明：本应用所有步骤均调用 OpenAI API；最终成片请接你的剪辑/合成管线。")
