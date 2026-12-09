"""把上一版快照里的角色并入当前快照：这轮不在展柜的标 stale。

展柜只有 12 人，换下角色后 enka 就查不到它了；从 git HEAD 的旧
out/<uid>.json 里补齐，按 id 去重，保证不会重复也不会丢人。
"""
import glob
import json
import os
import subprocess

SKIP = ("10000005", "10000007")  # 旅行者由元素名区分，不按 id 去重


def head_json(uid):
    try:
        raw = subprocess.check_output(
            ["git", "show", "HEAD:out/%s.json" % uid], stderr=subprocess.DEVNULL)
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None


def main():
    for fp in glob.glob(os.path.join("out", "*.json")):
        uid = os.path.basename(fp)[:-5]
        if not uid.isdigit():
            continue
        try:
            with open(fp, encoding="utf-8") as f:
                cur = json.load(f)
        except Exception:
            continue
        prev = head_json(uid)
        if not prev or not prev.get("chars"):
            continue
        seen = {str(c.get("id")) for c in cur.get("chars", [])}
        kept = 0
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
            print("merged", uid, kept, "stale")


if __name__ == "__main__":
    main()
