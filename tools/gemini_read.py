#!/usr/bin/env python3
"""動画・画像・PDFを Gemini（無料枠）に読ませて、日本語で中身をまとめる。

使い方:
  python3 tools/gemini_read.py https://www.youtube.com/watch?v=XXXX
  python3 tools/gemini_read.py 画面録画.mp4
  python3 tools/gemini_read.py スクショ.jpg "この広告の型だけ教えて"

・APIキーはここに書かない。クラウド環境の「ネットワークの鍵」が自動で付く。
  （自分のパソコンで使うときだけ、環境変数 GEMINI_API_KEY を見る）
・インスタのURLは読めない。スマホで画面録画したファイルを渡す。
・無料枠に送った中身は Google の改善に使われることがある。
  お客様の名前・電話・車のナンバーが写ったものは送らない。
"""
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request

HOST = "https://generativelanguage.googleapis.com"
MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-latest")
INLINE_MAX = 14 * 1024 * 1024

PROMPT = """この投稿を、地元の小さなお店（レンタカー・車のガラス修理・中古車・雑貨店）の集客の手本として調べてください。
1. 最初の3秒：画面の文字と、話した言葉をそのまま
2. 流れ：秒数つきで1行ずつ
3. 話した言葉の全文
4. 最後のお願い（保存・送る・コメント・LINEなど）
5. 見える数字（再生・いいね・コメント・フォロワー）。見えない数字は「見えない」と書く
6. まねできる型を3つ
確かめた事実と、推測は分けて書いてください。推測には【推測】と付けてください。"""


def call(url, data=None, headers=None, raw=False):
    h = dict(headers or {})
    key = os.environ.get("GEMINI_API_KEY")
    if key:
        h["x-goog-api-key"] = key
    req = urllib.request.Request(url, data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read()
            return r.headers if raw else json.loads(body or b"{}")
    except urllib.error.HTTPError as e:
        sys.exit(f"Gemini エラー {e.code}: {e.read().decode('utf-8', 'replace')[:600]}")


def upload(path, mime):
    size = os.path.getsize(path)
    head = call(
        f"{HOST}/upload/v1beta/files",
        json.dumps({"file": {"display_name": "sns-study"}}).encode(),
        {
            "X-Goog-Upload-Protocol": "resumable",
            "X-Goog-Upload-Command": "start",
            "X-Goog-Upload-Header-Content-Length": str(size),
            "X-Goog-Upload-Header-Content-Type": mime,
            "Content-Type": "application/json",
        },
        raw=True,
    )
    with open(path, "rb") as f:
        info = call(
            head["X-Goog-Upload-URL"],
            f.read(),
            {"X-Goog-Upload-Offset": "0", "X-Goog-Upload-Command": "upload, finalize"},
        )["file"]
    for _ in range(60):
        if info.get("state") != "PROCESSING":
            break
        time.sleep(5)
        info = call(f"{HOST}/v1beta/{info['name']}")
    if info.get("state") != "ACTIVE":
        sys.exit(f"動画の準備ができませんでした: {info.get('state')}")
    return {"file_data": {"mime_type": mime, "file_uri": info["uri"]}}


def part(src):
    if src.startswith("http"):
        if "youtube.com" not in src and "youtu.be" not in src:
            sys.exit("URLで読めるのはYouTubeだけです。インスタは画面録画のファイルを渡してください。")
        return {"file_data": {"file_uri": src}}
    mime = mimetypes.guess_type(src)[0] or "application/octet-stream"
    if os.path.getsize(src) > INLINE_MAX:
        return upload(src, mime)
    import base64

    with open(src, "rb") as f:
        return {"inline_data": {"mime_type": mime, "data": base64.b64encode(f.read()).decode()}}


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    prompt = sys.argv[2] if len(sys.argv) > 2 else PROMPT
    body = {"contents": [{"parts": [part(sys.argv[1]), {"text": prompt}]}]}
    out = call(
        f"{HOST}/v1beta/models/{MODEL}:generateContent",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    cands = out.get("candidates") or []
    text = "".join(p.get("text", "") for c in cands[:1] for p in c.get("content", {}).get("parts", []))
    print(text or f"答えが空でした: {json.dumps(out, ensure_ascii=False)[:600]}")


if __name__ == "__main__":
    main()
