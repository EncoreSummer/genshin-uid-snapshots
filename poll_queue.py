"""从公开的 ntfy 队列里取网页提交的 UID，追加进 uids.txt。"""
import json
import os
import re
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(ROOT, "uids.txt")
TOPIC = os.getenv("QUEUE_TOPIC", "genshin-uid-queue-8f2c1a")
MAX_IDS = 80
UA = "Mozilla/5.0 (compatible; uid-snapshot-bot/1.0)"


def collect():
    url = "https://ntfy.sh/%s/json?poll=1&since=12h" % TOPIC
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode("utf-8", "ignore")
    ids = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line).get("message") or ""
        except Exception:
            msg = line
        ids += re.findall(r"(?<!\\d)(\\d{9})(?!\\d)", msg)
    return ids


def main():
    cur = []
    if os.path.exists(F):
        with open(F, encoding="utf-8") as f:
            cur = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    ids = [u for u in collect() if u not in cur]
    if len(cur) + len(ids) > MAX_IDS:
        ids = ids[:max(0, MAX_IDS - len(cur))]
        print("queue capped at", MAX_IDS)
    if not ids:
        print("queue empty")
        return
    with open(F, "w", encoding="utf-8") as f:
        f.write("# 一行一个 9 位 UID；改这个文件会触发一次抓取\n")
        f.write("\n".join(cur + ids) + "\n")
    print("queue added", ids)


if __name__ == "__main__":
    main()
