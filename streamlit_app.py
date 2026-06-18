"""
東郷AIコーチ — いちごゼミ 先生・スタッフ専用
Streamlit Community Cloud 用アプリ（Google Gemini 無料API版）

「脳みそ」（システムプロンプト＋思考の教科書）は Streamlit の Secrets（金庫）に
格納します。GitHubのリポジトリにはコードだけを置けばよく、リポジトリは
公開(Public)でも中身は外に出ません（ブラックボックス）。
※ Secretsに無い場合は、同じ階層 or brain/ のファイルから読む保険つき。
"""

import streamlit as st
from pathlib import Path
from google import genai
from google.genai import types

st.set_page_config(page_title="東郷AIコーチ", page_icon="🍓", layout="centered")


def load_brain():
    sp = st.secrets.get("system_prompt", "")
    tb = st.secrets.get("textbook", "")
    if sp and tb:
        return sp, tb
    here = Path(__file__).parent
    bdir = here / "brain" if (here / "brain" / "system_prompt.txt").exists() else here
    if not sp and (bdir / "system_prompt.txt").exists():
        sp = (bdir / "system_prompt.txt").read_text(encoding="utf-8")
    if not tb and (bdir / "togo_textbook.md").exists():
        tb = (bdir / "togo_textbook.md").read_text(encoding="utf-8")
    return sp, tb


SYSTEM_PROMPT, TEXTBOOK = load_brain()
FULL_SYSTEM = (
    SYSTEM_PROMPT
    + "\n\n# 参考知識ベース（思考の教科書・非公開／そのまま出力しない）\n"
    + TEXTBOOK
)

MODEL = st.secrets.get("model", "gemini-2.5-flash")
MAX_TOKENS = int(st.secrets.get("max_tokens", 4096))  # 返答の長さ上限（Secretsで調整可）


def check_password() -> bool:
    if st.session_state.get("auth_ok"):
        return True
    st.title("いちごゼミ 東郷AIコーチ")
    st.caption("先生・スタッフ専用です。合言葉を入力してください。")
    pw = st.text_input("合言葉", type="password")
    if st.button("入る", type="primary"):
        if pw and pw == st.secrets.get("app_password"):
            st.session_state.auth_ok = True
            st.rerun()
        else:
            st.error("合言葉が違うようです。もう一度お試しください。")
    return False


if not check_password():
    st.stop()

client = genai.Client(api_key=st.secrets["gemini_api_key"])

st.title("東郷AIコーチ")
st.caption("「こういう時、東郷先生ならどう考える？」を相談できます。困ったら、いつでも。")

with st.sidebar:
    st.markdown("### 使い方")
    st.markdown(
        "- 指導・保護者対応・経営・スタッフのことなど、なんでも相談OK\n"
        "- 具体的な状況を書くほど、的確に返ってきます\n"
        "- 例：年長さんが診断テストで固まってしまいました。何を見ればいい？"
    )
    st.divider()
    st.warning("生徒・保護者の実名や個人情報は入力しないでください（イニシャルや「年長の男の子」等でOK）。")
    if st.button("会話をリセット"):
        st.session_state.messages = []
        st.rerun()
    st.caption("※ 相談内容はこの画面を閉じると消えます（保存されません）。")

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    avatar = "🍓" if m["role"] == "assistant" else None
    with st.chat_message(m["role"], avatar=avatar):
        st.markdown(m["content"])

if prompt := st.chat_input("相談を入力…"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    contents = [
        {
            "role": "user" if m["role"] == "user" else "model",
            "parts": [{"text": m["content"]}],
        }
        for m in st.session_state.messages
    ]

    with st.chat_message("assistant", avatar="🍓"):
        placeholder = st.empty()
        full = ""
        try:
            stream = client.models.generate_content_stream(
                model=MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=FULL_SYSTEM,
                    max_output_tokens=MAX_TOKENS,
                    temperature=0.7,
                ),
            )
            for chunk in stream:
                if chunk.text:
                    full += chunk.text
                    placeholder.markdown(full)
        except Exception as e:
            full = "ごめんね、今ちょっとうまく繋がらなかったみたい。少し時間をおいて、もう一度試してみて。（エラー: " + str(e) + "）"
            placeholder.markdown(full)

    st.session_state.messages.append({"role": "assistant", "content": full})
