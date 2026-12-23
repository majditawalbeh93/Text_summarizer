# ui/styles.py
import base64
from pathlib import Path
import streamlit as st


def _load_bg_css() -> str:
    for candidate in ("assets/bg.jpeg", "assetsbg.jpeg"):
        p = Path(candidate)
        if p.exists():
            ext = p.suffix.lower().replace(".", "")
            if ext == "jpg":
                ext = "jpeg"
            b64 = base64.b64encode(p.read_bytes()).decode()
            return f"""
            .stApp {{
                background-image:
                    radial-gradient(circle at 15% 15%, rgba(14, 165, 233, 0.14), transparent 40%),
                    radial-gradient(circle at 85% 80%, rgba(99, 102, 241, 0.14), transparent 40%),
                    linear-gradient(135deg, rgba(7, 11, 24, 0.88), rgba(13, 20, 38, 0.92)),
                    url("data:image/{ext};base64,{b64}");
                background-size: cover;
                background-position: center;
                background-attachment: fixed;
            }}
            """
    return """
    .stApp {
        background: radial-gradient(circle at 15% 15%, #0f2544 0%, #090e1c 50%, #0b1120 100%);
    }
    """


def inject_custom_css():
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap');

        {_load_bg_css()}

        html, body, [class*="css"] {{
            font-family: 'Cairo', sans-serif !important;
            direction: rtl;
            text-align: right;
            color: #e2e8f0;
        }}

        .block-container {{
            padding-top: 1.4rem;
            padding-bottom: 3.5rem;
            max-width: 1260px;
        }}

        /* شريط التمرير */
        ::-webkit-scrollbar {{ width: 8px; height: 8px; }}
        ::-webkit-scrollbar-track {{ background: #0b1120; }}
        ::-webkit-scrollbar-thumb {{ background: #1e3a5f; border-radius: 6px; }}
        ::-webkit-scrollbar-thumb:hover {{ background: #38bdf8; }}

        /* الهيرو الرئيسي */
        .hero-box {{
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.82), rgba(17, 29, 54, 0.78));
            backdrop-filter: blur(14px);
            border: 1px solid rgba(56, 189, 248, 0.30);
            box-shadow: 0 12px 40px rgba(2, 6, 23, 0.55), inset 0 1px 0 rgba(255,255,255,0.06);
            border-radius: 20px;
            padding: 26px 32px;
            margin-bottom: 22px;
            position: relative;
            overflow: hidden;
        }}
        .hero-badge {{
            display: inline-block;
            background: rgba(56, 189, 248, 0.14);
            border: 1px solid rgba(56, 189, 248, 0.40);
            color: #7dd3fc;
            font-size: 0.78rem;
            font-weight: 700;
            padding: 4px 12px;
            border-radius: 999px;
            margin-bottom: 10px;
        }}
        .hero-title {{
            font-size: 2.1rem;
            font-weight: 900;
            background: linear-gradient(90deg, #f8fafc 0%, #7dd3fc 55%, #a5b4fc 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0 0 8px 0;
            line-height: 1.3;
        }}
        .hero-sub {{
            font-size: 1.02rem;
            color: #cbd5e1;
            margin: 0;
            line-height: 1.75;
        }}

        /* بطاقات الميزات التفاعلية */
        .feature-card {{
            background: rgba(15, 23, 42, 0.72);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-radius: 16px;
            padding: 20px 18px;
            text-align: center;
            height: 100%;
            transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
        }}
        .feature-card:hover {{
            transform: translateY(-4px);
            border-color: rgba(56, 189, 248, 0.55);
            box-shadow: 0 10px 28px rgba(14, 165, 233, 0.16);
        }}
        .feature-icon {{
            font-size: 1.85rem;
            margin-bottom: 8px;
        }}
        .feature-title {{
            font-size: 1.02rem;
            font-weight: 800;
            color: #f8fafc;
            margin-bottom: 6px;
        }}
        .feature-desc {{
            font-size: 0.86rem;
            color: #94a3b8;
            line-height: 1.6;
        }}

        /* توحيد صندوق رفع الملفات مع الثيم الزجاجي */
        div[data-testid="stFileUploader"] {{
            background: rgba(15, 23, 42, 0.68) !important;
            border: 1.5px dashed rgba(56, 189, 248, 0.45) !important;
            border-radius: 16px !important;
            padding: 14px 18px !important;
            transition: border-color 0.2s ease, background 0.2s ease;
        }}
        div[data-testid="stFileUploader"]:hover {{
            border-color: #38bdf8 !important;
            background: rgba(15, 23, 42, 0.85) !important;
        }}
        div[data-testid="stFileUploader"] section {{
            background: transparent !important;
            border: none !important;
        }}

        /* الشريط الجانبي */
        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, rgba(9, 14, 28, 0.97) 0%, rgba(15, 23, 42, 0.96) 100%) !important;
            border-left: 1px solid rgba(56, 189, 248, 0.18);
            direction: rtl;
            text-align: right;
        }}
        /* إخفاء محتوى الشريط الجانبي بالكامل عند طيّه لمنع تقطع النص عمودياً */
        section[data-testid="stSidebar"][aria-expanded="false"] {{
            width: 0px !important;
            min-width: 0px !important;
            max-width: 0px !important;
            overflow: hidden !important;
            border: none !important;
        }}
        section[data-testid="stSidebar"][aria-expanded="false"] > div {{
            display: none !important;
        }}

        /* بطاقات الإحصائيات */
        div[data-testid="stMetric"] {{
            background: rgba(15, 23, 42, 0.76);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(56, 189, 248, 0.22);
            border-radius: 14px;
            padding: 14px 16px;
            transition: border-color 0.2s ease;
        }}
        div[data-testid="stMetric"]:hover {{
            border-color: rgba(56, 189, 248, 0.55);
        }}

        /* التبويبات الحديثة */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 8px;
            direction: rtl;
            background: rgba(15, 23, 42, 0.55);
            padding: 6px;
            border-radius: 14px;
            border: 1px solid rgba(148, 163, 184, 0.15);
        }}
        .stTabs [data-baseweb="tab"] {{
            background-color: transparent;
            border-radius: 10px;
            padding: 9px 16px;
            font-weight: 700;
            color: #94a3b8;
            transition: all 0.2s ease;
        }}
        .stTabs [aria-selected="true"] {{
            background: linear-gradient(135deg, rgba(14, 165, 233, 0.25), rgba(99, 102, 241, 0.25)) !important;
            color: #f8fafc !important;
            border: 1px solid rgba(56, 189, 248, 0.45) !important;
        }}

        /* الأزرار */
        .stButton > button {{
            border-radius: 12px !important;
            font-weight: 700 !important;
            border: 1px solid rgba(56, 189, 248, 0.35) !important;
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.88), rgba(30, 41, 59, 0.88)) !important;
            color: #f1f5f9 !important;
            transition: all 0.2s ease !important;
        }}
        .stButton > button:hover {{
            border-color: #38bdf8 !important;
            box-shadow: 0 0 18px rgba(56, 189, 248, 0.25) !important;
            transform: translateY(-1px);
        }}
        .stButton > button[kind="primary"] {{
            background: linear-gradient(135deg, #0284c7 0%, #4f46e5 100%) !important;
            border: none !important;
            color: #ffffff !important;
        }}

        /* رسائل الدردشة */
        div[data-testid="stChatMessage"] {{
            background: rgba(15, 23, 42, 0.78);
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-radius: 14px;
            padding: 12px 16px;
            margin-bottom: 10px;
        }}

        /* شارات المصادر */
        .source-badge {{
            display: inline-block;
            background: rgba(14, 165, 233, 0.14);
            border: 1px solid rgba(56, 189, 248, 0.38);
            color: #7dd3fc;
            font-size: 0.78rem;
            font-weight: 700;
            padding: 3px 10px;
            border-radius: 999px;
            margin: 3px 0 3px 6px;
        }}

        /* مؤشر التغطية */
        .coverage-box {{
            background: rgba(15, 23, 42, 0.76);
            border: 1px solid rgba(56, 189, 248, 0.28);
            border-radius: 14px;
            padding: 14px 18px;
            margin: 12px 0 18px 0;
        }}
        .bar-track {{
            width: 100%;
            height: 10px;
            background: rgba(148, 163, 184, 0.18);
            border-radius: 999px;
            overflow: hidden;
            margin-top: 8px;
        }}
        .bar-fill {{
            height: 100%;
            background: linear-gradient(90deg, #0ea5e9, #6366f1);
            border-radius: 999px;
            transition: width 0.5s ease;
        }}

        /* بطاقة G-EVAL */
        .geval-card {{
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.86), rgba(17, 24, 39, 0.88));
            border: 1px solid rgba(99, 102, 241, 0.38);
            border-radius: 18px;
            padding: 20px 24px;
            margin-top: 12px;
        }}
        .geval-row {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 10px;
            font-size: 0.92rem;
        }}

        /* بطاقة فريق العمل والتذييل */
        .team-box {{
            background: rgba(15, 23, 42, 0.72);
            border: 1px solid rgba(56, 189, 248, 0.32);
            border-radius: 14px;
            padding: 16px 20px;
            margin-top: 10px;
        }}
        .team-pill {{
            display: inline-block;
            background: rgba(99, 102, 241, 0.16);
            border: 1px solid rgba(129, 140, 248, 0.40);
            color: #e0e7ff;
            font-size: 0.88rem;
            font-weight: 700;
            padding: 5px 14px;
            border-radius: 999px;
            margin: 4px 0 4px 8px;
        }}
        .app-footer {{
            margin-top: 40px;
            padding: 16px 20px;
            border-top: 1px solid rgba(148, 163, 184, 0.18);
            text-align: center;
            color: #94a3b8;
            font-size: 0.85rem;
            line-height: 1.8;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )