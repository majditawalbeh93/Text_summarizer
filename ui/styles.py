# ui/styles.py
import base64
from pathlib import Path
import streamlit as st


@st.cache_data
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
                    radial-gradient(circle at 20% 10%, rgba(56, 189, 248, 0.20), transparent 38%),
                    radial-gradient(circle at 80% 25%, rgba(139, 92, 246, 0.18), transparent 40%),
                    radial-gradient(circle at 50% 90%, rgba(16, 185, 129, 0.12), transparent 45%),
                    linear-gradient(135deg, rgba(6, 10, 24, 0.90), rgba(11, 17, 34, 0.94)),
                    url("data:image/{ext};base64,{b64}");
                background-size: cover;
                background-position: center;
                background-attachment: fixed;
            }}
            """
    return """
    .stApp {
        background:
            radial-gradient(circle at 20% 10%, rgba(56, 189, 248, 0.22), transparent 38%),
            radial-gradient(circle at 80% 20%, rgba(139, 92, 246, 0.20), transparent 40%),
            radial-gradient(circle at 50% 90%, rgba(16, 185, 129, 0.12), transparent 45%),
            linear-gradient(160deg, #050914 0%, #0b132b 55%, #070d1f 100%);
    }
    """


def inject_custom_css():
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap');

        {_load_bg_css()}

        /* إخفاء شريط GitHub و Fork وقائمة Streamlit ليظهر كموقع حقيقي مستقل */
        [data-testid="stToolbar"],
        [data-testid="stDecoration"],
        [data-testid="stStatusWidget"],
        .stAppDeployButton,
        #MainMenu,
        footer {{
            display: none !important;
            visibility: hidden !important;
        }}
        header[data-testid="stHeader"] {{
            background: transparent !important;
        }}

        html, body, [class*="css"] {{
            font-family: 'Cairo', sans-serif !important;
            direction: rtl;
            text-align: right;
            color: #e2e8f0;
        }}

        .block-container {{
            padding-top: 1.0rem;
            padding-bottom: 3rem;
            max-width: 1220px;
        }}

        ::-webkit-scrollbar {{ width: 8px; height: 8px; }}
        ::-webkit-scrollbar-track {{ background: #070c1a; }}
        ::-webkit-scrollbar-thumb {{ background: #1e3a5f; border-radius: 6px; }}
        ::-webkit-scrollbar-thumb:hover {{ background: #38bdf8; }}

        /* الهيرو المركزي الفخم */
        .hero-box {{
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.80), rgba(22, 33, 62, 0.74));
            backdrop-filter: blur(18px);
            border: 1px solid rgba(56, 189, 248, 0.35);
            box-shadow: 0 20px 60px rgba(2, 6, 23, 0.65), 0 0 40px rgba(56, 189, 248, 0.08);
            border-radius: 26px;
            padding: 34px 32px 28px 32px;
            margin-bottom: 24px;
            text-align: center;
            position: relative;
            overflow: hidden;
        }}
        .hero-box::before {{
            content: "";
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 3px;
            background: linear-gradient(90deg, transparent, #38bdf8, #818cf8, #34d399, transparent);
        }}
        .hero-badge {{
            display: inline-block;
            background: linear-gradient(90deg, rgba(14, 165, 233, 0.18), rgba(139, 92, 246, 0.18));
            border: 1px solid rgba(56, 189, 248, 0.45);
            color: #bae6fd;
            font-size: 0.84rem;
            font-weight: 800;
            padding: 5px 16px;
            border-radius: 999px;
            margin-bottom: 14px;
        }}
        .hero-title {{
            font-size: 2.85rem;
            font-weight: 900;
            background: linear-gradient(90deg, #ffffff 0%, #38bdf8 48%, #a78bfa 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0 0 10px 0;
            line-height: 1.25;
            filter: drop-shadow(0 4px 20px rgba(56, 189, 248, 0.25));
        }}
        .hero-sub {{
            font-size: 1.06rem;
            color: #cbd5e1;
            max-width: 820px;
            margin: 0 auto 18px auto;
            line-height: 1.8;
        }}
        .hero-pills {{
            display: flex;
            justify-content: center;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 8px;
        }}
        .hero-pill {{
            background: rgba(15, 23, 42, 0.72);
            border: 1px solid rgba(148, 163, 184, 0.25);
            color: #e2e8f0;
            font-size: 0.82rem;
            font-weight: 700;
            padding: 5px 14px;
            border-radius: 999px;
        }}

        /* بطاقات الميزات المضيئة */
        .feature-card {{
            background: linear-gradient(180deg, rgba(17, 25, 48, 0.82), rgba(11, 17, 34, 0.88));
            backdrop-filter: blur(12px);
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-top: 3px solid var(--accent, #38bdf8);
            border-radius: 18px;
            padding: 24px 18px;
            text-align: center;
            height: 100%;
            transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
        }}
        .feature-card:hover {{
            transform: translateY(-6px);
            border-color: var(--accent, #38bdf8);
            box-shadow: 0 14px 34px rgba(2, 6, 23, 0.65), 0 0 24px rgba(56, 189, 248, 0.16);
        }}
        .feature-icon-wrap {{
            width: 56px;
            height: 56px;
            margin: 0 auto 14px auto;
            border-radius: 16px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.7rem;
            background: rgba(56, 189, 248, 0.12);
            border: 1px solid rgba(56, 189, 248, 0.30);
        }}
        .feature-title {{
            font-size: 1.06rem;
            font-weight: 800;
            color: #f8fafc;
            margin-bottom: 8px;
        }}
        .feature-desc {{
            font-size: 0.88rem;
            color: #94a3b8;
            line-height: 1.65;
        }}

        /* صندوق رفع الملفات */
        div[data-testid="stFileUploader"] {{
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.80), rgba(22, 33, 62, 0.75)) !important;
            border: 1.5px dashed rgba(56, 189, 248, 0.55) !important;
            border-radius: 18px !important;
            padding: 18px 22px !important;
            box-shadow: 0 10px 30px rgba(2, 6, 23, 0.45);
            transition: all 0.25s ease;
        }}
        div[data-testid="stFileUploader"]:hover {{
            border-color: #38bdf8 !important;
            box-shadow: 0 0 26px rgba(56, 189, 248, 0.22);
        }}
        div[data-testid="stFileUploader"] section {{
            background: transparent !important;
            border: none !important;
        }}

        /* الشريط الجانبي + إصلاح إخفائه بالكامل عند الطي */
        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, rgba(7, 11, 24, 0.98) 0%, rgba(13, 21, 40, 0.97) 100%) !important;
            border-left: 1px solid rgba(56, 189, 248, 0.20);
            direction: rtl;
            text-align: right;
        }}
        section[data-testid="stSidebar"][aria-expanded="false"] {{
            width: 0px !important;
            min-width: 0px !important;
            max-width: 0px !important;
            overflow: hidden !important;
            border: none !important;
            padding: 0 !important;
        }}
        section[data-testid="stSidebar"][aria-expanded="false"] > div {{
            display: none !important;
        }}

        /* بطاقات الإحصائيات والتبويبات والأزرار */
        div[data-testid="stMetric"] {{
            background: rgba(15, 23, 42, 0.82);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(56, 189, 248, 0.25);
            border-radius: 16px;
            padding: 16px 18px;
        }}
        .stTabs [data-baseweb="tab-list"] {{
            gap: 8px;
            direction: rtl;
            background: rgba(15, 23, 42, 0.65);
            padding: 6px;
            border-radius: 14px;
            border: 1px solid rgba(148, 163, 184, 0.18);
        }}
        .stTabs [data-baseweb="tab"] {{
            background-color: transparent;
            border-radius: 10px;
            padding: 10px 16px;
            font-weight: 700;
            color: #94a3b8;
        }}
        .stTabs [aria-selected="true"] {{
            background: linear-gradient(135deg, rgba(14, 165, 233, 0.28), rgba(139, 92, 246, 0.28)) !important;
            color: #ffffff !important;
            border: 1px solid rgba(56, 189, 248, 0.50) !important;
        }}
        .stButton > button {{
            border-radius: 14px !important;
            padding: 0.6rem 1.2rem !important;
            font-weight: 800 !important;
            border: 1px solid rgba(56, 189, 248, 0.40) !important;
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.90), rgba(30, 41, 59, 0.90)) !important;
            color: #f8fafc !important;
            transition: all 0.22s ease !important;
        }}
        .stButton > button:hover {{
            border-color: #38bdf8 !important;
            box-shadow: 0 0 22px rgba(56, 189, 248, 0.30) !important;
            transform: translateY(-2px);
        }}
        .stButton > button[kind="primary"] {{
            background: linear-gradient(135deg, #0284c7 0%, #6366f1 100%) !important;
            border: none !important;
            color: #ffffff !important;
            box-shadow: 0 8px 24px rgba(56, 189, 248, 0.28) !important;
        }}
        div[data-testid="stChatMessage"] {{
            background: rgba(15, 23, 42, 0.82);
            border: 1px solid rgba(148, 163, 184, 0.20);
            border-radius: 16px;
            padding: 14px 18px;
            margin-bottom: 10px;
        }}
        .source-badge {{
            display: inline-block;
            background: rgba(14, 165, 233, 0.16);
            border: 1px solid rgba(56, 189, 248, 0.42);
            color: #7dd3fc;
            font-size: 0.8rem;
            font-weight: 700;
            padding: 4px 12px;
            border-radius: 999px;
            margin: 3px 0 3px 6px;
        }}
        .coverage-box {{
            background: rgba(15, 23, 42, 0.80);
            border: 1px solid rgba(56, 189, 248, 0.30);
            border-radius: 16px;
            padding: 14px 20px;
            margin: 14px 0 20px 0;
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
            background: linear-gradient(90deg, #0ea5e9, #818cf8, #34d399);
            border-radius: 999px;
            transition: width 0.5s ease;
        }}
        .geval-card {{
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.88), rgba(17, 24, 39, 0.92));
            border: 1px solid rgba(99, 102, 241, 0.42);
            border-radius: 18px;
            padding: 22px 24px;
            margin-top: 12px;
        }}
        .geval-row {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 10px;
            font-size: 0.92rem;
        }}

        /* بطاقة فريق العمل الأكاديمية مع شعار الجامعة */
        .credits-card {{
            margin-top: 34px;
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.84), rgba(24, 34, 64, 0.80));
            backdrop-filter: blur(14px);
            border: 1px solid rgba(56, 189, 248, 0.32);
            border-radius: 22px;
            padding: 26px 26px;
            text-align: center;
            box-shadow: 0 14px 40px rgba(2, 6, 23, 0.55);
        }}
        .uni-logo-wrap {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background: rgba(255, 255, 255, 0.96);
            padding: 8px 10px;
            border-radius: 18px;
            box-shadow: 0 0 24px rgba(56, 189, 248, 0.30);
            border: 2px solid rgba(56, 189, 248, 0.55);
            margin-bottom: 14px;
        }}
        .uni-logo-wrap img {{
            height: 76px;
            width: auto;
            display: block;
        }}
        .credits-header {{
            display: flex;
            justify-content: center;
            align-items: center;
            flex-wrap: wrap;
            gap: 12px;
            margin-bottom: 18px;
        }}
        .uni-badge {{
            background: linear-gradient(90deg, rgba(16, 185, 129, 0.22), rgba(56, 189, 248, 0.16));
            border: 1px solid rgba(52, 211, 153, 0.50);
            color: #d1fae5;
            font-size: 0.95rem;
            font-weight: 800;
            padding: 6px 18px;
            border-radius: 999px;
        }}
        .sup-badge {{
            background: linear-gradient(90deg, rgba(245, 158, 11, 0.20), rgba(251, 191, 36, 0.12));
            border: 1px solid rgba(251, 191, 36, 0.48);
            color: #fef3c7;
            font-size: 0.95rem;
            font-weight: 800;
            padding: 6px 18px;
            border-radius: 999px;
        }}
        .team-grid {{
            display: flex;
            justify-content: center;
            flex-wrap: wrap;
            gap: 12px;
        }}
        .member-chip {{
            background: rgba(15, 23, 42, 0.90);
            border: 1px solid rgba(129, 140, 248, 0.40);
            color: #f1f5f9;
            font-size: 0.92rem;
            font-weight: 700;
            padding: 8px 18px;
            border-radius: 14px;
            display: inline-flex;
            align-items: center;
            gap: 8px;
            transition: all 0.2s ease;
        }}
        .member-chip:hover {{
            border-color: #38bdf8;
            transform: translateY(-2px);
            box-shadow: 0 6px 18px rgba(56, 189, 248, 0.22);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )