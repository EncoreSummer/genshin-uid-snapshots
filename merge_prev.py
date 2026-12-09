import glob
import json
import os
import subprocess
import time

SKIP = ("10000005", "10000007")
TZ8 = 8 * 3600


def local_ts():
    return time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() + TZ8))


def head_json(uid):
    try:
        raw = subprocess.check_output(
            ["git", "show", "HEAD:out/%s.json" % uid], stderr=subprocess.DEVNULL)
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None


def main():
    ts = local_ts()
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
        cur["ts"] = ts
        prev = head_json(uid)
        kept = 0
        if prev and prev.get("chars"):
            seen = {str(c.get("id")) for c in cur.get("chars", [])}
            for c in prev["chars"]:
                cid = str(c.get("id"))
                if cid in seen or cid in SKIP:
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
