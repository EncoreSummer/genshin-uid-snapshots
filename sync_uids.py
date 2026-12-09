"""把 issue / 手动输入的 UID 追加进 uids.txt（去重）。"""
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(ROOT, "uids.txt")


def add(uid):
    if not re.fullmatch(r"\d{9}", uid or ""):
        return False
    cur = []
    if os.path.exists(F):
        with open(F, encoding="utf-8") as f:
            cur = [line.strip() for line in f if line.strip()]
    if uid in cur:
        return False
    cur.append(uid)
    with open(F, "w", encoding="utf-8") as f:
        f.write("\n".join(cur) + "\n")
    print("added", uid)
    return True


def main():
    ids = []
    for text in (os.getenv("INPUT_UID"), os.getenv("ISSUE_TITLE"), os.getenv("ISSUE_BODY")):
        ids += re.findall(r"(?<!\d)(\d{9})(?!\d)", text or "")
    for uid in ids:
        add(uid)


if __name__ == "__main__":
    main()
