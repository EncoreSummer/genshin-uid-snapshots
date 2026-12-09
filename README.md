# 原神 UID 展柜快照

给网页《原神全角色培养方案》的「我的养成」页提供按 UID 读取的只读快照。

## 怎么用

1. 打开网页，「我的养成」页输入 9 位 UID。
2. 已收录的直接显示；未收录会提示「申请收录」，点一下会带着 UID 打开一个 GitHub issue。
3. 提完 issue 后约 1 分钟，回到网页再输入一次 UID 即可。

## 它是怎么工作的

- `uids.txt` 是要抓的 UID 名单，一行一个。
- GitHub Actions 每 30 分钟跑一次：读名单 → 抓 `https://enka.network/api/uid/<uid>/` → 裁剪成网页要的字段 → 写 `out/<uid>.json` → 提交回仓库。
- 网页直接从 `raw.githubusercontent.com` 读 `out/<uid>.json`（这个域名允许跨域，enka 的接口本身不允许，所以必须中转这一层）。
- 新增 UID 的两种方式：开 issue（标题或正文写 9 位 UID，机器人自动追加并回复），或在 Actions 页面手动触发 `snapshot` 并填 UID。

## 数据与边界

- 只读取游戏内「角色展柜」里的角色，最多 12 个；没放展柜的角色不会出现。
- 不改账号、不涉及登录，全部是 enka 的公开接口数据。
- 名字、武器、圣遗物套装、天赋档位来自 yatta 的公开数据镜像，首次运行抓取后缓存成 `names.json` / `weapons.json` / `relics.json` / `talents.json`。
- 若某 UID 查询失败（不存在、未公开展柜、接口限流），`out/index.json` 的 `failed` 会列出它，网页端保持「未收录」。
