# -*- coding: utf-8 -*-
"""네이버 뉴스 검색 OpenAPI로 '수능' 기사를 실시간(최신순) 수집하고,
제목+요약을 워드클라우드로 시각화한다.

환경변수 NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 필요:
    NAVER_CLIENT_ID=... NAVER_CLIENT_SECRET=... python suneung_wordcloud.py
출력: suneung_live_news.json(수집 원본), suneung_wordcloud.png, suneung_top_words.txt
형태소 분석기가 없어 정규식 + 간단한 조사 제거로 단어를 추출한다.
"""
import html, json, os, re, sys, time, urllib.parse, urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from wordcloud import WordCloud

BASE = Path(__file__).resolve().parent
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
QUERY = "수능"
API = "https://openapi.naver.com/v1/search/news.json"
JOSA = ("들은", "들이", "들을", "들의", "들", "에서는", "에서도", "으로는", "으로도", "에서", "으로", "에게",
        "까지", "부터", "라고", "이라", "은", "는", "이", "가", "을", "를", "의", "에", "로", "과", "와", "도", "만", "며", "고")
STOP = set("""있다 있는 있는데 했다 하는 한다 하고 통해 대한 위해 따라 이번 지난 오는 오후 오전 관련 등을 등의 것으로 것이 라며
수능 올해 내년 지난해 대해 이후 이상 이하 이날 현재 최근 기자 뉴스 사진 제공 연합뉴스 뉴시스 위한 있다는 한편 또한 하지만 그러나
경우 때문 모두 앞둔 앞두 앞두고 확인하 에서 하루 열린 활용한 내일 당일 학년도 것이다 하며 가장 다른 어떤 같은 대부분 지금 가운데
이어 앞서 밝혔다 말했다 전했다 있습니다 합니다 한다는 했다고 됐다""".split())

def request(start, display=100):
    q = f"?query={urllib.parse.quote(QUERY)}&start={start}&display={display}&sort=date"
    req = urllib.request.Request(API + q)
    req.add_header("X-Naver-Client-Id", os.environ["NAVER_CLIENT_ID"])
    req.add_header("X-Naver-Client-Secret", os.environ["NAVER_CLIENT_SECRET"])
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))

def collect(limit=1000):
    items, start, total = [], 1, None
    while start <= limit:
        d = request(start)
        total = d["total"]
        if not d["items"]:
            break
        items += d["items"]
        start += d["display"]
        time.sleep(0.2)
    return total, items[:limit]

def clean(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\.\.\.|…", " ", s)

def stem(w):
    for j in JOSA:
        if w.endswith(j) and len(w) - len(j) >= 2:
            return w[: -len(j)]
    return w

def main():
    if not os.environ.get("NAVER_CLIENT_ID") or not os.environ.get("NAVER_CLIENT_SECRET"):
        sys.exit("NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 환경변수가 필요합니다.")
    total, items = collect()
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(BASE / "suneung_live_news.json", "w", encoding="utf8") as f:
        json.dump({"collected_at": stamp, "query": QUERY, "total": total, "items": items}, f, ensure_ascii=False, indent=1)
    cnt = Counter()
    for it in items:
        for w in re.findall(r"[가-힣]{2,}", clean(it["title"]) + " " + clean(it["description"])):
            w = stem(w)
            if len(w) >= 2 and w not in STOP:
                cnt[w] += 1
    WordCloud(font_path=FONT, width=1600, height=900, background_color="white", max_words=120,
              colormap="viridis", random_state=7).generate_from_frequencies(cnt).to_file(str(BASE / "suneung_wordcloud.png"))
    with open(BASE / "suneung_top_words.txt", "w", encoding="utf8") as f:
        for w, c in cnt.most_common(50):
            f.write(f"{w}\t{c}\n")
    dates = sorted(it["pubDate"] for it in items)
    print(f"수집 시각 {stamp} / 검색 전체 {total}건 중 최신 {len(items)}건 사용")
    print("기사 발행 범위:", items[-1]["pubDate"], "~", items[0]["pubDate"])
    print(cnt.most_common(30))

if __name__ == "__main__":
    main()
