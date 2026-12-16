import glob
import json
import os
import subprocess
import time

TRAVELERS = ("10000005", "10000007")
TZ8 = 8 * 3600
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def local_ts():
    return time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() + TZ8))


def head_json(uid):
    try:
        raw = subprocess.check_output(
            ["git", "show", "HEAD:out/%s.json" % uid], stderr=subprocess.DEVNULL)
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None


def key_of(c):
    cid = str(c.get("id"))
    return cid + "#" + str(c.get("name", "")) if cid in TRAVELERS else cid


def fetched_ok():
    """本轮真正抓到数据的 UID；没抓到的保留原文件与时间戳。"""
    try:
        with open(os.path.join(OUT_DIR, "index.json"), encoding="utf-8") as f:
            return set(json.load(f).get("uids") or [])
    except Exception:
        return None


def main():
    ts = local_ts()
    ok = fetched_ok()
    for fp in glob.glob(os.path.join("out", "*.json")):
        uid = os.path.basename(fp)[:-5]
        try:
            with open(fp, encoding="utf-8") as f:
                cur = json.load(f)
        except Exception:
            continue
        if uid == "index":
            cur["ts"] = ts
            with open(fp, "w", encoding="utf-8") as f:
                json.dump(cur, f, ensure_ascii=False, separators=(",", ":"))
            continue
        if not uid.isdigit():
            continue
        if ok is not None and uid not in ok:
            continue                      # 本轮没抓到：原样保留，不把旧数据标成新时间
        cur["ts"] = ts
        prev = head_json(uid)
        kept = 0
        if prev and prev.get("chars"):
            seen = {key_of(c) for c in cur.get("chars", [])}
            for c in prev["chars"]:
                cid = key_of(c)
                if cid in seen:
                    continue
                c = dict(c)
                c["stale"] = True
                cur["chars"].append(c)
                seen.add(cid)
                kept += 1
        if kept:
            cur["fresh"] = len(cur["chars"]) - kept
            cur["stale"] = kept
        with open(fp, "w", encoding="utf-8") as f:
            json.dump(cur, f, ensure_ascii=False, separators=(",", ":"))
        if kept:
            print("merged", uid, kept, "stale")


if __name__ == "__main__":
    main()
