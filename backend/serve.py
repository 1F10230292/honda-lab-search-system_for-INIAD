"""サーバーを起動する。起動ファイル（.bat）から呼ばれる。

python serve.py           この PC だけで使う
python serve.py --shared  同じ無線 LAN の PC・スマホからも開ける
"""

import os
import socket
import sys
from pathlib import Path

# ほかのものが 8600 を使っているときは、THESIS_PORT で変えられる
PORT = int(os.environ.get("THESIS_PORT", "8600"))
DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist" / "index.html"


def lan_address() -> str:
    """この PC の、LAN の中での番号。分からなければ空。通信はしない（行き先を決めるだけ）。"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("192.0.2.1", 9))
            return str(probe.getsockname()[0])
    except OSError:
        return ""


def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def guide(shared: bool) -> str:
    here = f"http://localhost:{PORT}"
    lines = ["", "卒論検索チャットボットを起動しました。", ""]
    if shared:
        address = lan_address()
        there = (
            f"http://{address}:{PORT}" if address else "（この PC の IP アドレスが分かりません）"
        )
        lines += [
            f"  学生に伝える場所   {there}",
            f"  管理画面           {here}/admin  または  {there}/admin",
            "",
            "  ほかの PC から開けないときは、Windows のファイアウォールで",
            f"  ポート {PORT} を許可してください（設定は、ご自身で行ってください）。",
        ]
    else:
        lines += [f"  学生画面   {here}", f"  管理画面   {here}/admin"]
    lines += ["", "  止めるときは、この窓を閉じるか、Ctrl + C を押します。", ""]
    return "\n".join(lines)


def main() -> int:
    shared = "--shared" in sys.argv[1:]
    if not DIST.exists():
        print("画面がまだ作られていません。frontend フォルダで、次を実行してください。")
        print("  npm install")
        print("  npm run build")
        return 1
    if port_in_use(PORT):
        print(f"ポート {PORT} は、すでに使われています。")
        print("前に起動した窓が残っていないか、確かめてください。")
        return 1
    if shared:
        # ほかの PC からも開けるときは、この PC に保存したキーを使わせない
        os.environ["THESIS_SHARED"] = "1"
    os.environ["PYDANTIC_AI_NO_BANNER"] = "1"
    import uvicorn

    print(guide(shared), flush=True)
    host = "0.0.0.0" if shared else "127.0.0.1"
    uvicorn.run("app.main:app", host=host, port=PORT, log_level="warning")
    return 0


if __name__ == "__main__":
    sys.exit(main())
