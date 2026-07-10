"""
Big Five (ビッグファイブ) 性格診断 Web アプリ
----------------------------------------------
- 尺度: IPIP-50 (International Personality Item Pool, Goldberg 1992)
  50項目・パブリックドメイン。誰でも自由に利用できます。
- 各因子 10 項目・5 件法 (1:まったく違う 〜 5:とても当てはまる)
- 逆転項目は採点時に自動反転します。

Streamlit Community Cloud で公開できます (README.md 参照)。
"""

import io
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# 日本語フォント（Streamlit Cloud でも文字化けしないように）。
# 無い環境では英語ラベルにフォールバックする。
try:
    import japanize_matplotlib  # noqa: F401

    _JP_FONT = True
except Exception:
    _JP_FONT = False

# --------------------------------------------------------------------------
# 因子の定義
# --------------------------------------------------------------------------
FACTORS = {
    "E": {"name_ja": "外向性", "name_en": "Extraversion"},
    "A": {"name_ja": "協調性", "name_en": "Agreeableness"},
    "C": {"name_ja": "誠実性", "name_en": "Conscientiousness"},
    "N": {"name_ja": "神経症傾向", "name_en": "Neuroticism"},
    "O": {"name_ja": "開放性", "name_en": "Openness"},
}

# --------------------------------------------------------------------------
# 質問項目 (IPIP-50)
#   (因子, 符号, 日本語, 英語原文)
#   符号 +1: 高いほどその因子が強い / -1: 逆転項目
# --------------------------------------------------------------------------
ITEMS = [
    ("E", +1, "パーティーでは場を盛り上げる方だ", "Am the life of the party."),
    ("A", -1, "他人のことをあまり気にかけない", "Feel little concern for others."),
    ("C", +1, "いつも準備を整えている", "Am always prepared."),
    ("N", +1, "すぐにストレスを感じる", "Get stressed out easily."),
    ("O", +1, "語彙が豊富だ", "Have a rich vocabulary."),
    ("E", -1, "あまり話さない", "Don't talk a lot."),
    ("A", +1, "人に興味がある", "Am interested in people."),
    ("C", -1, "持ち物を置きっぱなしにする", "Leave my belongings around."),
    ("N", -1, "たいていリラックスしている", "Am relaxed most of the time."),
    ("O", -1, "抽象的な考えを理解するのが苦手だ", "Have difficulty understanding abstract ideas."),
    ("E", +1, "人といると心地よい", "Feel comfortable around people."),
    ("A", -1, "人を傷つけることを言う", "Insult people."),
    ("C", +1, "細部に注意を払う", "Pay attention to details."),
    ("N", +1, "物事を心配する", "Worry about things."),
    ("O", +1, "想像力が豊かだ", "Have a vivid imagination."),
    ("E", -1, "目立たないようにしている", "Keep in the background."),
    ("A", +1, "他人の気持ちに共感する", "Sympathize with others' feelings."),
    ("C", -1, "物事を散らかす", "Make a mess of things."),
    ("N", -1, "落ち込むことはめったにない", "Seldom feel blue."),
    ("O", -1, "抽象的な考えに興味がない", "Am not interested in abstract ideas."),
    ("E", +1, "自分から会話を始める", "Start conversations."),
    ("A", -1, "他人の問題に興味がない", "Am not interested in other people's problems."),
    ("C", +1, "用事をすぐに片付ける", "Get chores done right away."),
    ("N", +1, "些細なことで動揺しやすい", "Am easily disturbed."),
    ("O", +1, "すばらしいアイデアを思いつく", "Have excellent ideas."),
    ("E", -1, "話すことがあまりない", "Have little to say."),
    ("A", +1, "情に厚い", "Have a soft heart."),
    ("C", -1, "物を元の場所に戻し忘れることが多い", "Often forget to put things back in their proper place."),
    ("N", +1, "すぐに気が動転する", "Get upset easily."),
    ("O", -1, "想像力があまりない", "Do not have a good imagination."),
    ("E", +1, "パーティーでいろいろな人と話す", "Talk to a lot of different people at parties."),
    ("A", -1, "他人に本当は関心がない", "Am not really interested in others."),
    ("C", +1, "整理整頓が好きだ", "Like order."),
    ("N", +1, "気分がころころ変わる", "Change my mood a lot."),
    ("O", +1, "物事の理解が早い", "Am quick to understand things."),
    ("E", -1, "自分に注目が集まるのは好きではない", "Don't like to draw attention to myself."),
    ("A", +1, "他人のために時間を割く", "Take time out for others."),
    ("C", -1, "責任を果たさず怠ける", "Shirk my duties."),
    ("N", +1, "気分の浮き沈みが激しい", "Have frequent mood swings."),
    ("O", +1, "難しい言葉を使う", "Use difficult words."),
    ("E", +1, "注目の的になっても気にならない", "Don't mind being the center of attention."),
    ("A", +1, "他人の感情を感じ取る", "Feel others' emotions."),
    ("C", +1, "予定に従って行動する", "Follow a schedule."),
    ("N", +1, "すぐにイライラする", "Get irritated easily."),
    ("O", +1, "物事についてよく考える時間を持つ", "Spend time reflecting on things."),
    ("E", -1, "知らない人の前では静かになる", "Am quiet around strangers."),
    ("A", +1, "人を安心させる", "Make people feel at ease."),
    ("C", +1, "仕事は几帳面にこなす", "Am exacting in my work."),
    ("N", +1, "よく気分が落ち込む", "Often feel blue."),
    ("O", +1, "アイデアにあふれている", "Am full of ideas."),
]

# 短縮版（各因子 2 項目・計 10 項目）。ITEMS から代表的なマーカーを抜粋。
# 各因子で「順方向 + 逆転」の 1 組にして偏りを抑えている。
ITEMS_10 = [
    ("E", +1, "パーティーでは場を盛り上げる方だ", "Am the life of the party."),
    ("A", +1, "他人の気持ちに共感する", "Sympathize with others' feelings."),
    ("C", +1, "いつも準備を整えている", "Am always prepared."),
    ("N", +1, "すぐにストレスを感じる", "Get stressed out easily."),
    ("O", +1, "想像力が豊かだ", "Have a vivid imagination."),
    ("E", -1, "あまり話さない", "Don't talk a lot."),
    ("A", -1, "他人のことをあまり気にかけない", "Feel little concern for others."),
    ("C", -1, "物を元の場所に戻し忘れることが多い", "Often forget to put things back in their proper place."),
    ("N", -1, "たいていリラックスしている", "Am relaxed most of the time."),
    ("O", -1, "抽象的な考えに興味がない", "Am not interested in abstract ideas."),
]

LIKERT = {
    1: "1: まったく当てはまらない",
    2: "2: あまり当てはまらない",
    3: "3: どちらとも言えない",
    4: "4: やや当てはまる",
    5: "5: とても当てはまる",
}

# 各因子の高得点・低得点の解説
INTERPRET = {
    "E": ("社交的で活動的。人と関わることからエネルギーを得やすい傾向。",
          "落ち着いて内省的。少人数や一人の時間を好む傾向。"),
    "A": ("思いやりがあり協力的。他者への信頼や共感が高い傾向。",
          "率直で独立志向。競争的・批判的になりやすい傾向。"),
    "C": ("計画的で responsable。目標に向けて着実に取り組む傾向。",
          "柔軟で自由。きっちりよりも臨機応変を好む傾向。"),
    "N": ("感情の起伏を感じやすく、ストレスに敏感な傾向。",
          "情緒が安定し、プレッシャー下でも落ち着きやすい傾向。"),
    "O": ("好奇心が強く創造的。新しい発想や経験を好む傾向。",
          "現実的で実務的。慣れ親しんだ確かなものを好む傾向。"),
}


def score_answers(answers: dict, items: list) -> dict:
    """回答(1-5)から各因子の合計点・パーセントを計算する。

    項目数に依存せず、各因子の項目数に応じて 0〜100 に正規化する。
    """
    raw = {f: 0 for f in FACTORS}
    count = {f: 0 for f in FACTORS}
    for idx, (factor, sign, *_rest) in enumerate(items):
        resp = answers[idx]
        raw[factor] += resp if sign > 0 else (6 - resp)
        count[factor] += 1
    # 各因子: 素点の範囲は count〜count*5 → 0〜100 に変換
    pct = {f: (raw[f] - count[f]) / (count[f] * 4) * 100 for f in FACTORS}
    return {"raw": raw, "pct": pct, "count": count}


def radar_chart(pct: dict) -> go.Figure:
    labels = [FACTORS[f]["name_ja"] for f in FACTORS]
    values = [pct[f] for f in FACTORS]
    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=values + [values[0]],
            theta=labels + [labels[0]],
            fill="toself",
            line=dict(color="#4C78A8"),
            name="あなた",
        )
    )
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=False,
        margin=dict(l=40, r=40, t=20, b=20),
        height=420,
    )
    return fig


def result_image_jpeg(pct: dict, user_id: str = "") -> bytes:
    """結果（レーダーチャート＋スコア＋ID）を JPEG 画像のバイト列で返す。"""
    labels = [
        FACTORS[f]["name_ja"] if _JP_FONT else FACTORS[f]["name_en"] for f in FACTORS
    ]
    values = [pct[f] for f in FACTORS]
    n = len(labels)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
    ang = angles + angles[:1]
    vals = values + values[:1]

    fig = plt.figure(figsize=(6, 6.6))
    ax = fig.add_subplot(111, polar=True)
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_ylim(0, 100)
    ax.set_xticks(angles)
    ax.set_xticklabels(labels, fontsize=12)
    ax.set_yticks([20, 40, 60, 80, 100])
    ax.set_yticklabels(["20", "40", "60", "80", "100"], fontsize=8, color="gray")
    ax.plot(ang, vals, color="#4C78A8", linewidth=2)
    ax.fill(ang, vals, color="#4C78A8", alpha=0.25)

    title = "ビッグファイブ性格診断" if _JP_FONT else "Big Five Result"
    if user_id:
        title += f"   ID: {user_id}"
    ax.set_title(title, fontsize=14, pad=26)

    score_txt = "   ".join(f"{lab}: {v:.0f}" for lab, v in zip(labels, values))
    fig.text(0.5, 0.03, score_txt, ha="center", fontsize=9)

    buf = io.BytesIO()
    fig.savefig(buf, format="jpeg", dpi=150, bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue()


def safe_filename(user_id: str) -> str:
    """ファイル名に使えるようIDを整える。空なら 'result'。"""
    base = re.sub(r"[^\w\-]", "_", user_id.strip())
    return base or "result"


# --------------------------------------------------------------------------
# 画面
# --------------------------------------------------------------------------
st.set_page_config(page_title="ビッグファイブ性格診断", page_icon="🧠", layout="centered")

st.title("🧠 ビッグファイブ性格診断")
st.caption(
    "IPIP（パブリックドメイン尺度）による簡易診断です。"
    "各問に直感で回答してください。医療・臨床目的ではありません。"
)

# 診断の長さを選択（フォームの外に置くことで、切り替え時に質問が入れ替わる）
version = st.radio(
    "診断のボリューム",
    ["じっくり版（50問）", "かんたん版（10問）"],
    horizontal=True,
    help="かんたん版は各因子2問ずつの短縮版です。じっくり版ほど精度は高くありません。",
)
items = ITEMS if version.startswith("じっくり") else ITEMS_10
n_items = len(items)

with st.form("bigfive"):
    user_id = st.text_input(
        "ID（任意）",
        placeholder="例: 被験者番号やニックネーム",
        help="結果の画像・CSVのファイル名や見出しに使われます。空欄でも構いません。",
    )
    st.divider()
    answers = {}
    for idx, (factor, sign, ja, en) in enumerate(items):
        answers[idx] = st.radio(
            f"**Q{idx + 1}. {ja}**",
            options=list(LIKERT.keys()),
            format_func=lambda x: LIKERT[x],
            index=2,  # 既定は「どちらとも言えない」
            horizontal=True,
            key=f"q{n_items}_{idx}",  # 版ごとにキーを分ける
            help=en,
        )
    submitted = st.form_submit_button(
        f"結果を見る（{n_items}問）", use_container_width=True, type="primary"
    )

if submitted:
    result = score_answers(answers, items)
    pct = result["pct"]

    st.divider()
    st.subheader("あなたの結果")
    if user_id.strip():
        st.markdown(f"**ID: {user_id.strip()}**")

    col1, col2 = st.columns([1, 1])
    with col1:
        st.plotly_chart(radar_chart(pct), use_container_width=True)
    with col2:
        for f in FACTORS:
            st.metric(
                f"{FACTORS[f]['name_ja']} ({FACTORS[f]['name_en']})",
                f"{pct[f]:.0f} / 100",
            )
            st.progress(pct[f] / 100)

    st.divider()
    st.subheader("因子ごとの解説")
    for f in FACTORS:
        high, low = INTERPRET[f]
        text = high if pct[f] >= 50 else low
        level = "高め" if pct[f] >= 50 else "低め"
        st.markdown(
            f"**{FACTORS[f]['name_ja']}（{level}・{pct[f]:.0f}点）** — {text}"
        )

    # 結果をダウンロード
    per = n_items // len(FACTORS)  # 各因子あたりの項目数
    df = pd.DataFrame(
        {
            "ID": [user_id.strip()] * len(FACTORS),
            "因子": [FACTORS[f]["name_ja"] for f in FACTORS],
            "Factor": [FACTORS[f]["name_en"] for f in FACTORS],
            f"素点({per}-{per * 5})": [result["raw"][f] for f in FACTORS],
            "スコア(0-100)": [round(pct[f], 1) for f in FACTORS],
        }
    )
    st.divider()
    st.dataframe(df, hide_index=True, use_container_width=True)

    fname = safe_filename(user_id)
    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(
            "📄 結果を CSV でダウンロード",
            df.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"bigfive_{fname}.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with dl2:
        st.download_button(
            "🖼️ 結果を画像（JPEG）で保存",
            result_image_jpeg(pct, user_id.strip()),
            file_name=f"bigfive_{fname}.jpg",
            mime="image/jpeg",
            use_container_width=True,
        )

st.divider()
st.caption(
    "尺度: IPIP-50 (Goldberg, 1992), International Personality Item Pool — public domain. "
    "本アプリは教育・自己理解のための簡易ツールであり、診断・評価を保証するものではありません。"
)
