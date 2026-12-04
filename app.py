import json
import re

import pandas as pd
import streamlit as st
from google import genai
from google.genai import types

# ---------------------------------------------------------------
# ตั้งค่า
# ---------------------------------------------------------------
STUDENT_NAME = "ณิชารีย์ ชื่นสมบัติ"
STUDENT_ID = "6940092622"
MODEL = "gemini-3.5-flash-lite"

POS_LABELS = {
    "noun": "Noun (คำนาม)",
    "verb": "Verb (คำกริยา)",
    "adjective": "Adjective (คำคุณศัพท์)",
    "adverb": "Adverb (คำวิเศษณ์)",
    "other": "Other (อื่น ๆ)",
}

st.set_page_config(page_title="Korean Vocab Extractor", page_icon="🇰🇷", layout="wide")


# ---------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------
@st.cache_resource
def get_client():
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


def build_prompt(passage: str, max_words: int, min_level: int) -> str:
    return f"""
You are a Korean language teacher who teaches Korean to Thai students.

Read the Korean passage below and extract useful vocabulary for a learner.
Return ONLY a JSON array (no markdown fences, no commentary). Each element
must have exactly these keys:

- "word": the word exactly as it appears in the passage
- "base_form": dictionary form (verbs and adjectives must end in -다,
  e.g. 먹었어요 -> 먹다; nouns stay as is, remove particles)
- "romanization": Revised Romanization of base_form
- "pos": one of "noun", "verb", "adjective", "adverb", "other"
    * Korean descriptive verbs (e.g. 예쁘다, 크다, 좋다) are "adjective"
    * action verbs are "verb"
    * use "other" only for useful items like conjunctions or determiners
- "meaning_th": Thai meaning of base_form (short and natural)
- "meaning_en": English meaning of base_form (short)
- "level": difficulty as an integer from 1 to 6, aligned with TOPIK levels
  (1 = easiest beginner word, 6 = hardest advanced word)
- "example_ko": ONE new, simple example sentence using base_form
  (do not copy the sentence from the passage)
- "example_th": Thai translation of example_ko

Rules:
- Extract up to {max_words} distinct words (no duplicates by base_form).
- Skip particles (은/는/이/가/을/를/에/에서 ...), proper names, numbers, and
  extremely basic words such as 이, 그, 저, 것 unless they are important.
- Only include words with level >= {min_level}.
- Keep the words in their order of appearance in the passage (do not sort
  by difficulty).
- Make sure "pos" matches how the word functions in the passage.

PASSAGE:
\"\"\"
{passage}
\"\"\"
""".strip()


def call_gemini(prompt: str) -> list:
    client = get_client()
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )
    raw = response.text.strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.MULTILINE).strip()
    data = json.loads(raw)
    if isinstance(data, dict):  # เผื่อโมเดลห่อด้วย object
        data = next((v for v in data.values() if isinstance(v, list)), [])
    return data


def to_dataframe(items: list) -> pd.DataFrame:
    df = pd.DataFrame(items)
    expected = [
        "word", "base_form", "romanization", "pos", "meaning_th",
        "meaning_en", "level", "example_ko", "example_th",
    ]
    for col in expected:
        if col not in df.columns:
            df[col] = ""
    df = df[expected].copy()
    df["pos"] = df["pos"].str.lower().map(lambda p: p if p in POS_LABELS else "other")
    df["level"] = pd.to_numeric(df["level"], errors="coerce").fillna(3).astype(int).clip(1, 6)
    df = df.drop_duplicates(subset="base_form")
    df = df.reset_index(drop=True)
    df.insert(0, "ลำดับ", range(1, len(df) + 1))
    return df


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")  # ให้ Excel เปิดภาษาไทย/เกาหลีได้


# ---------------------------------------------------------------
# UI
# ---------------------------------------------------------------
st.title("🇰🇷 Korean Vocabulary Extractor")
st.caption(
    "สร้างลิสต์คำศัพท์จากบทอ่านภาษาเกาหลี พร้อมคำแปล ชนิดของคำ และระดับความยากตามระดับ TOPIK"
)
st.markdown(f"**จัดทำโดย:** {STUDENT_NAME} ({STUDENT_ID})")

with st.sidebar:
    st.header("⚙️ ตั้งค่า")
    max_words = st.slider("จำนวนคำศัพท์สูงสุด", 5, 50, 20)
    min_level = st.slider("แสดงเฉพาะคำที่ระดับ TOPIK ตั้งแต่", 1, 6, 1)
    st.caption("ระดับ 1 = ง่ายสุด, 6 = ยากสุด")

tab_text, tab_file = st.tabs(["✍️ วางข้อความ", "📄 อัปโหลด CSV/Excel"])

passage = ""

with tab_text:
    text_input = st.text_area(
        "วางบทอ่านภาษาเกาหลีที่นี่",
        height=250,
        placeholder="예: 저는 지난 주말에 친구와 함께 한강 공원에 갔어요...",
    )
    if text_input.strip():
        passage = text_input.strip()

with tab_file:
    st.write("ไฟล์ต้องมีคอลัมน์ชื่อ `text` (หนึ่งแถว = หนึ่งบทอ่าน)")
    uploaded = st.file_uploader("เลือกไฟล์", type=["csv", "xlsx"])
    if uploaded:
        try:
            df_in = pd.read_csv(uploaded) if uploaded.name.endswith(".csv") else pd.read_excel(uploaded)
            if "text" not in df_in.columns:
                st.error("ไม่พบคอลัมน์ `text` ในไฟล์")
            else:
                st.dataframe(df_in, use_container_width=True)
                idx = st.number_input("เลือกแถวที่ต้องการ (เริ่มที่ 0)", 0, len(df_in) - 1, 0)
                passage = str(df_in.loc[int(idx), "text"])
        except Exception as e:
            st.error(f"อ่านไฟล์ไม่สำเร็จ: {e}")

st.divider()

if st.button("🚀 สกัดคำศัพท์", type="primary", disabled=not passage):
    if not re.search(r"[\uac00-\ud7a3]", passage):
        st.warning("ไม่พบตัวอักษรเกาหลี (ฮันกึล) ในข้อความ กรุณาตรวจสอบอีกครั้ง")
    else:
        try:
            with st.spinner("Gemini กำลังวิเคราะห์บทอ่าน..."):
                items = call_gemini(build_prompt(passage[:8000], max_words, min_level))
            st.session_state["vocab_df"] = to_dataframe(items)
        except json.JSONDecodeError:
            st.error("โมเดลตอบกลับในรูปแบบที่อ่านไม่ได้ ลองกดสร้างใหม่อีกครั้ง")
        except Exception as e:
            st.error(f"เกิดข้อผิดพลาด: {e}")

df = st.session_state.get("vocab_df")
if df is not None and not df.empty:
    st.subheader("📋 ตารางคำศัพท์ (เรียงตามลำดับในบทอ่าน)")

    # สถิติเร็ว ๆ
    cols = st.columns(len(POS_LABELS) + 1)
    cols[0].metric("ทั้งหมด", len(df))
    for c, (key, label) in zip(cols[1:], POS_LABELS.items()):
        c.metric(label.split(" ")[0], int((df["pos"] == key).sum()))

    # ตัวกรอง
    selected = st.multiselect(
        "กรองตามชนิดของคำ",
        options=list(POS_LABELS.keys()),
        default=list(POS_LABELS.keys()),
        format_func=lambda k: POS_LABELS[k],
    )
    view = df[df["pos"].isin(selected)].copy()
    view["pos"] = view["pos"].map(POS_LABELS)

    view = view.rename(
        columns={
            "word": "คำในบทอ่าน",
            "base_form": "รูปพื้นฐาน",
            "romanization": "คำอ่าน (Romanization)",
            "pos": "ชนิดของคำ",
            "meaning_th": "คำแปล (ไทย)",
            "meaning_en": "Meaning (EN)",
            "level": "ระดับ TOPIK",
            "example_ko": "ตัวอย่างประโยค (KO)",
            "example_th": "คำแปลประโยค (ไทย)",
        }
    )
    st.dataframe(
        view,
        use_container_width=True,
        hide_index=True,
        column_config={
            "ระดับ TOPIK": st.column_config.ProgressColumn(
                "ระดับ TOPIK", min_value=0, max_value=6, format="%d"
            )
        },
    )

    st.download_button(
        "⬇️ ดาวน์โหลดตารางคำศัพท์ (CSV)",
        to_csv_bytes(view),
        "korean_vocabulary.csv",
        "text/csv",
    )

st.divider()
st.caption(f"Made with Streamlit + Google Gemini • {STUDENT_NAME}")
