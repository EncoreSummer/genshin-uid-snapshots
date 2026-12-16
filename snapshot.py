"""抓取原神角色展柜快照，输出供网页直接读取的 JSON。
数据源：enka 展柜接口 + yatta 中文数据镜像（用于名字/武器/套装/天赋档位映射）。
输出：out/<uid>.json、out/index.json
"""
import json
import os
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "out")
UA = "Mozilla/5.0 (compatible; uid-snapshot-bot/1.0)"

PROP_ZH = {
    "FIGHT_PROP_HP": ("HP", "生命"),
    "FIGHT_PROP_ATTACK": ("ATK", "攻击"),
    "FIGHT_PROP_DEFENSE": ("DEF", "防御"),
    "FIGHT_PROP_HP_PERCENT": ("HP%", "生命"),
    "FIGHT_PROP_ATTACK_PERCENT": ("ATK%", "攻击"),
    "FIGHT_PROP_DEFENSE_PERCENT": ("DEF%", "防御"),
    "FIGHT_PROP_ELEMENT_MASTERY": ("EM", "精通"),
    "FIGHT_PROP_CHARGE_EFFICIENCY": ("ER", "充能"),
    "FIGHT_PROP_CRITICAL": ("CR", "暴击"),
    "FIGHT_PROP_CRITICAL_HURT": ("CD", "暴伤"),
    "FIGHT_PROP_HEAL_ADD": ("HEAL", "治疗"),
    "FIGHT_PROP_PHYSICAL_ADD_HURT": ("PHYS", "物伤"),
    "FIGHT_PROP_FIRE_ADD_HURT": ("PYRO", "火伤"),
    "FIGHT_PROP_WATER_ADD_HURT": ("HYDRO", "水伤"),
    "FIGHT_PROP_GRASS_ADD_HURT": ("DENDRO", "草伤"),
    "FIGHT_PROP_ELEC_ADD_HURT": ("ELECTRO", "雷伤"),
    "FIGHT_PROP_WIND_ADD_HURT": ("ANEMO", "风伤"),
    "FIGHT_PROP_ICE_ADD_HURT": ("CRYO", "冰伤"),
    "FIGHT_PROP_ROCK_ADD_HURT": ("GEO", "岩伤"),
}
SLOT = {"EQUIP_BRACER": "花", "EQUIP_NECKLACE": "羽", "EQUIP_SHOES": "沙",
        "EQUIP_RING": "杯", "EQUIP_DRESS": "冠"}
EL_ZH = {"Wind": "风", "Rock": "岩", "Electric": "雷", "Grass": "草",
         "Water": "水", "Fire": "火", "Ice": "冰"}
EL_EN = {"风": "anemo", "岩": "geo", "雷": "electro", "草": "dendro",
         "水": "hydro", "火": "pyro", "冰": "cryo"}
TRAVELER_IDS = {
    "风": {"100553", "10067", "10068", "721", "722", "751"},
    "岩": {"100555", "10077", "10078", "921", "922", "951"},
    "雷": {"100556", "10602", "10605", "1021", "1022", "1051"},
    "草": {"100557", "10117", "10118", "1121", "1122", "1151"},
    "水": {"100552", "10087", "10088", "621", "622", "651"},
    "火": {"100551", "10097", "10098", "521", "522", "551"},
    "冰": {"100554", "10127", "10128", "821", "822", "823"},
}


def prop(k):
    if k in PROP_ZH:
        return PROP_ZH[k]
    return (k.replace("FIGHT_PROP_", ""), k)


def get(url):
    """enka 对尚未缓存的 UID 返回 424：等几秒再取，而不是直接判失败。"""
    delay = 4
    for attempt in range(6):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code != 424 or attempt == 5:
                raise
        time.sleep(delay)
        delay = min(delay + 3, 12)
    raise RuntimeError("enka 迟迟未返回缓存：" + url)


def read_json(name, default):
    fp = os.path.join(ROOT, name)
    if os.path.exists(fp):
        with open(fp, encoding="utf-8") as f:
            return json.load(f)
    return default


def write_json(name, obj):
    with open(os.path.join(ROOT, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def build_names():
    items = get("https://gi.yatta.moe/api/v2/chs/avatar")["data"]["items"]
    m = {}
    for k, v in items.items():
        el = EL_ZH.get(v.get("element"))
        m[k] = ("旅行者·" + el) if str(v.get("id")).startswith(("10000005", "10000007")) and el \
            else v.get("name")
    return m


def build_weapons():
    items = get("https://gi.yatta.moe/api/v2/chs/weapon")["data"]["items"]
    return {str(k): {"n": v.get("name"), "r": v.get("rank"), "t": v.get("type")}
            for k, v in items.items()}


def build_relics():
    items = get("https://gi.yatta.moe/api/v2/chs/reliquary")["data"]["items"]
    return {str(k): v.get("name") for k, v in items.items()}


def talent_ids(key):
    d = get("https://gi.yatta.moe/api/v2/chs/avatar/%s" % key)["data"]
    act, burst = [], None
    for k, t in (d.get("talent") or {}).items():
        sid = t.get("skillId")
        if not sid or not t.get("promote"):
            continue
        if t.get("type") == 1:
            burst = str(sid)
        elif t.get("type") == 0:
            act.append((int(k), str(sid)))
    out = {}
    if act:
        out["a"] = act[0][1]
        rest = [x for _, x in act[1:] if x != burst]
        if rest:
            out["e"] = rest[0]
    if burst:
        out["q"] = burst
    return out


def char_of(a, names, talents, weapons, relics):
    aid = str(a["avatarId"])
    smap = {str(k): int(v) for k, v in (a.get("skillLevelMap") or {}).items()}
    name = names.get(aid, "未知角色")
    key = aid
    if aid in ("10000005", "10000007"):
        el = None
        for e, ids in TRAVELER_IDS.items():
            if len(set(smap) & ids) >= 2:
                el = e
                break
        if el:
            name, key = "旅行者·" + el, aid + "-" + EL_EN[el]
    if key not in talents:
        try:
            talents[key] = talent_ids(key)
        except Exception as e:
            print("talent fail", key, e)
            talents[key] = {}

    lvl = int(((a.get("propMap") or {}).get("4001") or {}).get("ival", 0) or 0)
    cons = len(a.get("talentIdList") or [])
    tal = {"a": 0, "e": 0, "q": 0}
    for slot, sid in (talents.get(key) or {}).items():
        if sid in smap:
            tal[slot] = smap[sid]

    weapon, pieces = None, []
    for e in a.get("equipList") or []:
        flat = e.get("flat") or {}
        it = flat.get("itemType")
        if it == "ITEM_WEAPON":
            wid = str(e.get("itemId"))
            meta = weapons.get(wid) or {}
            w = e.get("weapon") or {}
            sub = None
            for st in flat.get("weaponStats") or []:
                if st.get("appendPropId") != "FIGHT_PROP_BASE_ATTACK":
                    sub = {"k": prop(st["appendPropId"])[0], "v": st.get("statValue")}
            weapon = {
                "n": meta.get("n", "ID" + wid), "r": flat.get("rankLevel", 0),
                "lv": w.get("level", 0),
                "ref": max(list((w.get("affixMap") or {"0": 0}).values()) or [0]) + 1,
                "atk": next((st.get("statValue") for st in flat.get("weaponStats") or []
                             if st.get("appendPropId") == "FIGHT_PROP_BASE_ATTACK"), 0),
                "sub": sub,
            }
        elif it == "ITEM_RELIQUARY":
            main = flat.get("reliquaryMainstat") or {}
            mk, mz = prop(main.get("mainPropId", ""))
            subs = [{"k": prop(s["appendPropId"])[0], "v": s.get("statValue")}
                    for s in flat.get("reliquarySubstats") or []]
            pieces.append({
                "slot": SLOT.get(flat.get("equipType"), "?"),
                "set": relics.get(str(flat.get("setId")), "未知套装"),
                "main": {"k": mk, "z": mz, "v": main.get("statValue")},
                "subs": subs, "rank": flat.get("rankLevel", 0),
                "lv": (e.get("reliquary") or {}).get("level", 0),
                "setId": flat.get("setId"),
            })

    counts = {}
    for p in pieces:
        counts[p["set"]] = counts.get(p["set"], 0) + 1
    sets = sorted(({"n": k, "c": v} for k, v in counts.items()), key=lambda x: -x["c"])
    arts = {
        "n": len(pieces),
        "five": sum(1 for p in pieces if p["rank"] == 5),
        "low": sum(1 for p in pieces if p["rank"] < 5 or p["lv"] < 20),
        "done": sum(1 for p in pieces if p["rank"] == 5 and p["lv"] >= 20),
        "sets": sets, "pieces": pieces,
    }
    return {"id": aid, "name": name, "lvl": lvl, "cons": cons, "tal": tal,
            "weapon": weapon, "arts": arts, "stale": False}


def snapshot(uid, names, talents, weapons, relics):
    raw = get("https://enka.network/api/uid/%s/" % uid)
    if not raw.get("avatarInfoList"):
        raise RuntimeError("展柜为空或未公开，保留上一次的快照")
    p = raw.get("playerInfo") or {}
    ts = time.strftime("%Y-%m-%d %H:%M")
    chars = [char_of(a, names, talents, weapons, relics) for a in (raw.get("avatarInfoList") or [])]
    return {
        "uid": str(raw.get("uid") or uid), "region": raw.get("region"),
        "ar": p.get("level"), "wl": p.get("worldLevel"),
        "abyss": "%s-%s" % (p.get("towerFloorIndex", 0), p.get("towerLevelIndex", 0)),
        "ach": p.get("finishAchievementNum"), "fet": p.get("fetterCount"),
        "ts": ts, "chars": chars,
    }


def main():
    names = read_json("names.json", None) or build_names()
    weapons = read_json("weapons.json", None) or build_weapons()
    relics = read_json("relics.json", None) or build_relics()
    talents = read_json("talents.json", {})

    os.makedirs(OUT, exist_ok=True)
    uids = []
    with open(os.path.join(ROOT, "uids.txt"), encoding="utf-8") as f:
        for line in f:
            u = "".join(ch for ch in line if ch.isdigit())
            if len(u) == 9 and u not in uids:
                uids.append(u)

    ok, bad = [], []
    for uid in uids:
        try:
            snap = snapshot(uid, names, talents, weapons, relics)
            with open(os.path.join(OUT, uid + ".json"), "w", encoding="utf-8") as f:
                json.dump(snap, f, ensure_ascii=False, separators=(",", ":"))
            ok.append(uid)
            print("ok", uid, len(snap["chars"]), "chars")
        except Exception as e:
            bad.append(uid)
            print("fail", uid, type(e).__name__, e)
        time.sleep(1.2)

    for fn, obj in (("names.json", names), ("weapons.json", weapons),
                    ("relics.json", relics), ("talents.json", talents)):
        write_json(fn, obj)
    write_json("out/index.json", {"ts": time.strftime("%Y-%m-%d %H:%M"), "uids": ok, "failed": bad})
    print("done", len(ok), "ok", len(bad), "fail")


if __name__ == "__main__":
    main()
