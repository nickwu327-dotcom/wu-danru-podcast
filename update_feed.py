
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from html import unescape

RSS_URL = "https://feeds.soundon.fm/podcasts/053ddecd-fce2-44f0-89e0-dd89c3433449.xml"

SERIES = {
    "qing": [
        "清朝帝王", "努爾哈赤", "皇太極",
        "順治", "康熙", "雍正", "乾隆"
    ],
    "people": [
        "有意思的歷史人物"
    ],
    "baiju": [
        "學霸詩人白居易", "白居易"
    ],
    "history": [
        "中國史綱"
    ],
    "liubo": [
        "神機妙算劉伯溫", "劉伯溫"
    ],
    "money": [
        "理財故事好好說"
    ],
    "quotes": [
        "重啟人生的金句"
    ],
    "sunzi": [
        "孫子兵法與商業策略", "孫子兵法"
    ]
}

NAMES = {
    "qing": "清朝帝王",
    "people": "有意思的歷史人物",
    "baiju": "學霸詩人白居易",
    "history": "中國史綱",
    "liubo": "神機妙算劉伯溫",
    "money": "理財故事好好說",
    "quotes": "重啟人生的金句",
    "sunzi": "孫子兵法與商業策略",
    "other": "尚未分類"
}

def text(node, name):
    x = node.find(name)
    return x.text.strip() if x is not None and x.text else ""

def clean_html(value):
    value = unescape(value or "")
    value = re.sub(r"<[^>]*>", " ", value)
    return re.sub(r"\s+", " ", value).strip()

def classify(title, description):
    content = (title + " " + description).lower()
    for key, words in SERIES.items():
        for word in words:
            if word.lower() in content:
                return key
    return "other"

def get_duration(item):
    for node in item:
        if node.tag.endswith("duration"):
            return node.text or ""
    return ""

def main():
    req = urllib.request.Request(
        RSS_URL,
        headers={"User-Agent": "PodcastLibrary/1.0"}
    )

    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()

    root = ET.fromstring(data)
    items = root.findall(".//item")

    episodes = []
    seen = set()

    for item in items:
        title = text(item, "title")
        description = clean_html(text(item, "description"))
        guid = text(item, "guid") or text(item, "link") or title

        if guid in seen:
            continue
        seen.add(guid)

        enclosure = item.find("enclosure")
        audio = enclosure.attrib.get("url", "") if enclosure is not None else ""

        if not audio:
            continue

        pub_date = text(item, "pubDate")
        date = ""

        if pub_date:
            try:
                date = parsedate_to_datetime(pub_date).isoformat()
            except (ValueError, TypeError):
                date = pub_date

        series_id = classify(title, description)

        episodes.append({
            "guid": guid,
            "title": title,
            "description": description,
            "audio": audio,
            "date": date,
            "duration": get_duration(item),
            "series": series_id,
            "seriesName": NAMES[series_id]
        })

    episodes.sort(key=lambda e: e["date"], reverse=True)

    for i, episode in enumerate(episodes):
        episode["number"] = i + 1

    with open("episodes.json", "w", encoding="utf-8") as f:
        json.dump(episodes, f, ensure_ascii=False, indent=2)

    print("RSS 更新完成")
    print("總集數:", len(episodes))

    for key, name in NAMES.items():
        count = sum(1 for e in episodes if e["series"] == key)
        print(name, count, "集")

if __name__ == "__main__":
    main()

