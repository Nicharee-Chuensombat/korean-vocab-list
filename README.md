# Korean Vocabulary Extractor

วางบทอ่านภาษาเกาหลี แล้วได้ตารางคำศัพท์
พร้อมคำแปลไทย/อังกฤษ ชนิดของคำ ระดับความยาก TOPIK 1-6
และประโยคตัวอย่าง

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
