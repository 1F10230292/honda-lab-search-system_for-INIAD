"""研究用データの zip に入れる、列の説明。"""

README = """\
ラボ論文検索 研究用データ

4 つの表（CSV、UTF-8、先頭に BOM）が入っています。
API キー・氏名・学籍番号は、どの表にも入っていません。
卒論は番号（T001 など）で表します。式に見える値には、先頭に ' を付けてあります。

■ turns.csv … 質問 1 つが 1 行
time                 日時
conversation_id      会話の番号（1 つの相談のあいだ同じ）
turn_id              質問の番号
label                条件の名前（管理画面の「利用状況」で付けたもの）
version              システムの版
answer_mode          回答方式
retriever            検索器
question             質問の文
form_input           入口のフォームに入れた文
hit_count            入口で該当した件数
buttons_shown        分野ボタンを出したか（1／0）
selected_field       押した分野
n_searches           検索した回数
n_shown              カードで出した卒論の数
shown_ids            出した卒論の番号（空白区切り）
answered_with_text   文章で答えたか（1／0）
seconds              かかった時間（秒）
first_output_seconds 最初の文字までの時間（秒）
tokens               使ったトークン数
error                エラーの種類（無ければ空）
no_hit               探したのに、何も出せなかったか（1／0）
feedback             評価（good／bad。無ければ空）
reads                「論文を読む」を押した卒論の数
downloads            「ダウンロード」を押した卒論の数
chats                「AI と話す」を押した卒論の数

■ results.csv … 検索で取り出した卒論 1 件が 1 行
search_no            その質問の中で、何回目の検索か
query                検索語
rank                 順位（1 が最上位）
thesis_id            卒論の番号
score                点数
shown                カードで出したか（1／0）
read／downloaded／chatted  その卒論で、それぞれのボタンを押したか（1／0）
（time、turn_id、label、version、retriever は turns.csv と同じ）

■ actions.csv … 操作 1 つが 1 行
kind                 good／bad（評価）、read（論文を読む）、download、chat（AI と話す）
thesis_id            押した卒論の番号（評価のときは空）
card_position        そのカードの順番（0 が先頭）

■ summary.csv … 条件（label・version・answer_mode・retriever）ごとの集計
turns                質問の数
errors               エラーの数
no_hit               何も出せなかった質問の数
with_text            文章で答えた数
good／bad            評価の数
reads／downloads／chats  押された卒論の数
median_seconds       かかった時間の中央値（秒）
tokens               使ったトークン数の合計
"""
