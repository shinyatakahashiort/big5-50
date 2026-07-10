# 🧠 ビッグファイブ性格診断 (Big Five Web App)

Python + [Streamlit](https://streamlit.io/) で作った、ビッグファイブ（Big Five / 5因子）性格診断の Web アプリです。
公有尺度 **IPIP-50**（International Personality Item Pool, Goldberg 1992・パブリックドメイン）を使用しています。

- 50 項目・5 件法
- 外向性 / 協調性 / 誠実性 / 神経症傾向 / 開放性 の 5 因子をスコア化
- レーダーチャート表示・結果 CSV ダウンロード

> ⚠️ 教育・自己理解のための簡易ツールです。医療・臨床・採用等の判断には使用しないでください。

---

## ローカルで動かす

```bash
# 1. このフォルダに移動
cd big5

# 2. （任意）仮想環境を作成
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. 依存パッケージをインストール
pip install -r requirements.txt

# 4. 起動
streamlit run app.py
```

ブラウザで `http://localhost:8501` が開きます。

---

## GitHub に上げる

```bash
cd big5
git init
git add .
git commit -m "Add Big Five Streamlit app"
git branch -M main

# GitHub で空のリポジトリ (例: bigfive-app) を作成してから:
git remote add origin https://github.com/<あなたのユーザー名>/bigfive-app.git
git push -u origin main
```

---

## Streamlit Community Cloud で公開する（無料）

1. https://share.streamlit.io/ にアクセスし、GitHub アカウントでログイン
2. **「Create app」→「Deploy a public app from GitHub」** を選択
3. 次を指定:
   - **Repository**: `<あなたのユーザー名>/bigfive-app`
   - **Branch**: `main`
   - **Main file path**: `app.py`
4. **Deploy** をクリック

数分で `https://<アプリ名>.streamlit.app` の公開 URL が発行されます。
`main` ブランチに push するたびに自動で再デプロイされます。

---

## ファイル構成

```
big5/
├── app.py             # アプリ本体
├── requirements.txt   # 依存パッケージ
├── README.md          # このファイル
└── .gitignore
```

## 出典・ライセンス

- 尺度: IPIP-50, International Personality Item Pool ([ipip.ori.org](https://ipip.ori.org/)) — public domain
- アプリのコード: 自由に利用・改変可
