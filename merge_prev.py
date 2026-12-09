import glob
import json
import os
import subprocess

TZ8 = 8 * 3600


def head_json(uid):
    try:
        raw = subprocess.check_output(
            ["git", "show", "HEAD:out/%s.json" % uid], stderr=subprocess.DEVNULL)
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None


def fix_ts():
    import time
    for fp in glob.glob(os.path.join("out", "*.json")):
        try:
            with open(fp, encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            continue
        if fp.endswith("index.json"):
            d["ts"] = time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() + TZ8))
        elif "ts" in d:
            d["ts"] = time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() + TZ8))
        else:
            continue
        with open(fp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    fix_ts()
