"""四个仓库搬家用的规则，改写和核对都从这里取，免得两边各写一份。"""
import re

PINS = {"vibe-video": "527a931dea6adb9b261f79c6d94b885b607d43b7", "vibe-tts": "321d1e2616139f871763ab7637c445113e6cb5ec",
        "guided-learn": "94f4c30863df664f668e4eee2f95b91483b74b9f", "vibe-stock": "8c68e33b4ee7bff53f006dc16f7e32d70e60f7c6"}
# 历史里不带的：图片、音视频、字体和压缩包，图页 HTML，vibe-stock 嵌了图的 svg
DROP = [r"(?i)\.(?:png|jpe?g|gif|webp|avif|heic|bmp|tiff?|ico|icns|mp[34]|m4[av]|wav|mov|webm|avi|mkv|flac|ogg|oga|opus|aac|wma|wmv|aiff?)$",
        r"^(?:docs/(?:diagrams|assets|prototypes)|assets/architecture)/.*\.html$", r"^docs/diagrams/.*\.svg$"]
# 不是本仓 PR 的号：指别的仓库的写那个仓库，只是编号的写 No.
SAID = {"vibe-video": [("negentropy #", "negentropy#"), ("试听 #07", "试听 No.07"), ("evals #1 ", "evals No.1 "), ("索引表 #11 节", "索引表 No.11 节"), ("并入 #2（构图面）", "并入 No.2（构图面）")],
        "vibe-stock": [("Verifier 问题 #3", "Verifier 问题 No.3"), ("Verifier #2/#4", "Verifier No.2/No.4")]}
OTHERS = {"vibe-video": {n: "negentropy" for n in ("1174", "1176", "1183", "1220", "1226")} | {"3750": "remotion"}}


def dropped(path): return any(re.search(p, path) for p in DROP)


def said(repo, text):
    """提交说明改成什么样：#12 写成 vibe-video#12，@remotion 去掉 @；邮箱、name@版本 不动。"""
    for a, b in SAID.get(repo, []): text = text.replace(a, b)
    text = re.sub(r"(?<![A-Za-z0-9_])#(\d+)", lambda m: f"{OTHERS.get(repo, {}).get(m[1], repo)}#{m[1]}", text)
    return re.sub(r"(?<![A-Za-z0-9_.+-])@(?=[A-Za-z0-9])", "", text)
