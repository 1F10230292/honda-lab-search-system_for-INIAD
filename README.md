# 卒論検索チャットボット（React 版）

研究室の過去の卒業論文を、話し言葉で探して読める Web システムです。
画面は React（TypeScript）、サーバーは Python（FastAPI）。AI は INIAD の AI-MOP を使います。

- 何を作るかは [要件定義書.md](要件定義書.md)、どこまで出来ているかは [進み具合.md](進み具合.md) にあります。

## 1. 最初の準備（1 回だけ）

必要なもの：Python 3.11 以上、Node.js。

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
cd ..\frontend
npm install
npm run build
```

- pip が証明書のエラーで止まる PC では、`pip install` に `--use-feature=truststore` を付けます。
- 画面を直したあとは、`frontend` で `npm run build` をやり直します。

### conda を使う場合

Python も Node.js も conda で入るので、ほかに入れるものはありません。「Anaconda Prompt」で、このフォルダに移動してから、上の手順の代わりに次を実行します。

```powershell
conda create -n thesis --override-channels -c conda-forge python=3.11 nodejs=22
conda activate thesis
cd backend
python -m pip install -r requirements.txt
cd ..\frontend
npm install
npm run build
```

- 起動は、下の「2. 起動する」の「conda を使う場合」を見てください（`.bat` は使えません）。
- 証明書のエラー（`CERTIFICATE_VERIFY_FAILED`）で止まる PC では、証明書の確認は切らずに、Windows の証明書を使わせます。conda は先に `conda config --set ssl_verify truststore` を実行し、pip は `--use-feature=truststore` を付けます。

### 卒論のデータについて

卒論のデータ（CSV・論文 PDF・データベース）は、このリポジトリに入っていません。最初は空なので、「3. 最初の設定」で登録します。

## 2. 起動する

フォルダの中の、どちらかをダブルクリックします。

| ファイル | 使う場面 |
|---|---|
| `起動（このPCだけ）.bat` | 自分の PC だけで使う・試す |
| `起動（研究室で共有）.bat` | 同じ無線 LAN の PC・スマホからも開けるようにする |

黒い窓に、学生に伝える場所（`http://…:8600`）と、管理画面の場所（`…/admin`）が出ます。
止めるときは、その窓を閉じます。

- ほかの PC から開けないときは、Windows のファイアウォールでポート 8600 を許可します。
- 8600 をほかのものが使っているときは、環境変数 `THESIS_PORT` で番号を変えられます。

### conda を使う場合

`.bat` は `backend\.venv` を探すので、conda では動きません。「Anaconda Prompt」で、このフォルダに移動してから、次を実行します。

```powershell
conda activate thesis
cd backend
python serve.py
```

研究室で共有するときは、最後を `python serve.py --shared` にします。

## 3. 最初の設定（管理者）

1. サーバーの PC で `http://localhost:8600/admin` を開き、管理者 ID とパスワードを決めます（この PC からだけ・1 回だけ）。
2. 管理用の API キー（AI-MOP）を入れます。キーは保存されません（ブラウザを閉じると消えます）。
3. 「卒論を登録」で、CSV → 内容の確認 → 論文 PDF → 公開、の順に進めます。
4. 「要点・索引」で、要点と索引を作ります（「やること」に出ます）。

学生は、伝えられた場所を開き、自分の API キーを入れて使います。キーなしでも、キーワード検索はできます。apiキーはシステムに保存されません。

## 4. データの場所とバックアップ

データは `backend/data/` にあります（管理画面の「設定」にも出ます）。次の 4 つをコピーすれば、バックアップになります。

- `theses.db`（卒論のデータと設定）
- `papers/`（論文の PDF）
- `index/`（索引）
- `logs/`（利用の記録。研究用データの元）

別の場所に置くときは、環境変数 `THESIS_DATA_DIR` で指定します。

## 5. 開発するとき

```powershell
# サーバー（backend で）
.\.venv\Scripts\python -m uvicorn app.main:app --port 8600 --reload
# 画面（frontend で。API は 8600 へ中継されます）
npm run dev
```

確認：`backend` で `ruff check .`・`mypy .`・`pytest`、`frontend` で `npm run typecheck`・`npm run lint`・`npm test`。
テストは本物の AI を呼びません。決まりごとは [CLAUDE.md](CLAUDE.md) にあります。
