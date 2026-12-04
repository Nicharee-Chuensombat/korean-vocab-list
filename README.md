# Korean Vocabulary Extractor

สร้างลิสต์คำศัพท์จากบทอ่านภาษาเกาหลี พร้อมคำแปลภาษาไทยและภาษาอังกฤษ ชนิดของคำ ตัวอย่างประโยค และระดับความยากตามระดับ TOPIK

## Run locally
```
pip install -r requirements.txt
mkdir -p .streamlit && cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# แก้ GEMINI_API_KEY ใน secrets.toml
streamlit run app.py
```

## Deploy
Streamlit Community Cloud -> New app -> เลือก repo, branch, `app.py`
-> Advanced settings -> Secrets -> `GEMINI_API_KEY = "..."`
