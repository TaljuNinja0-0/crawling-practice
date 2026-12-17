# -*- coding: utf-8 -*-
"""웹 페이지 크롤링으로 할리스·커피빈 매장수를 수집하고 막대그래프로 표시한다.

- 할리스: 매장 찾기 목록 페이지(korStore.do)를 페이지별로 요청해 HTML 표를 BeautifulSoup으로 파싱
- 커피빈: 매장 상세 데이터 엔드포인트(store_data2.asp)를 매장번호별로 요청해 파싱
출력: hollys.csv, coffeebean.csv, coffee_store_count.png
"""
import re, time
from collections import Counter
from pathlib import Path
import pandas as pd
import requests
from bs4 import BeautifulSoup
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"}
HOLLYS_URL = "https://www.hollys.co.kr/store/korea/korStore.do"
BEAN_URL = "https://www.coffeebeankorea.com/store/store_data2.asp"
BEAN_MAX_NO = 420

def crawl_hollys():
    rows = []
    for page in range(1, 80):
        r = requests.get(HOLLYS_URL, params={"pageNo": page, "sido": "", "gugun": "", "store": ""}, headers=HEADERS, timeout=20)
        tbody = BeautifulSoup(r.text, "html.parser").find("tbody")
        page_rows = [tr.find_all("td") for tr in tbody.find_all("tr")] if tbody else []
        page_rows = [td for td in page_rows if len(td) >= 6]
        if not page_rows:
            break
        for td in page_rows:
            rows.append({"store": td[1].get_text(strip=True), "region": td[0].get_text(strip=True),
                         "address": td[3].get_text(strip=True), "phone": td[5].get_text(strip=True)})
        time.sleep(0.1)
    df = pd.DataFrame(rows).drop_duplicates(subset=["store", "address"])
    return df.reset_index(drop=True)

def crawl_coffeebean():
    rows = []
    for no in range(1, BEAN_MAX_NO + 1):
        text = ""
        for attempt in range(3):
            try:
                text = requests.get(BEAN_URL, params={"storeNo": no}, headers=HEADERS, timeout=15).text
                break
            except requests.RequestException:
                time.sleep(1.5)
        name = re.search(r"StoreName\s*:\s*'([^']*)'", text)
        addr = re.search(r"StoreAddress\s*:\s*'([^']*)'", text)
        if name and addr:
            rows.append({"store_no": no, "store": name.group(1), "address": addr.group(1).strip()})
        time.sleep(0.1)
    return pd.DataFrame(rows)

SIDO = {"서울": "서울", "부산": "부산", "대구": "대구", "인천": "인천", "광주": "광주", "대전": "대전", "울산": "울산",
        "세종": "세종", "경기": "경기", "강원": "강원", "충북": "충북", "충남": "충남", "전북": "전북", "전남": "전남",
        "경북": "경북", "경남": "경남", "제주": "제주", "충청북": "충북", "충청남": "충남", "전라북": "전북",
        "전라남": "전남", "경상북": "경북", "경상남": "경남"}

def sido(text):
    t = str(text).strip()
    for k in sorted(SIDO, key=len, reverse=True):
        if t.startswith(k):
            return SIDO[k]
    return "기타"

def plot(h, b):
    font_manager.fontManager.addfont("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    plt.rcParams["font.family"] = "Noto Sans CJK JP"
    h_cnt = Counter(h["region"].map(sido)); b_cnt = Counter(b["address"].map(sido))
    order = [r for r, _ in (h_cnt + b_cnt).most_common()]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 6), gridspec_kw={"width_ratios": [1, 3]})
    bars = a1.bar(["할리스", "커피빈"], [len(h), len(b)], color=["#c8102e", "#6f4e37"], width=0.55)
    for bar in bars:
        a1.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"{int(bar.get_height()):,}개",
                ha="center", va="bottom", fontsize=13, fontweight="bold")
    a1.set_title("전국 매장수", fontsize=14); a1.set_ylim(0, max(len(h), len(b)) * 1.15); a1.set_ylabel("매장 수")
    x = range(len(order)); w = 0.4
    a2.bar([i - w / 2 for i in x], [h_cnt.get(r, 0) for r in order], w, color="#c8102e", label="할리스")
    a2.bar([i + w / 2 for i in x], [b_cnt.get(r, 0) for r in order], w, color="#6f4e37", label="커피빈")
    for i, r in enumerate(order):
        a2.text(i - w / 2, h_cnt.get(r, 0), str(h_cnt.get(r, 0)), ha="center", va="bottom", fontsize=8)
        a2.text(i + w / 2, b_cnt.get(r, 0), str(b_cnt.get(r, 0)), ha="center", va="bottom", fontsize=8)
    a2.set_xticks(list(x)); a2.set_xticklabels(order); a2.set_title("시도별 매장수", fontsize=14); a2.legend()
    for a in (a1, a2):
        a.grid(axis="y", alpha=0.3)
    fig.suptitle(f"할리스 vs 커피빈 매장수 (웹 크롤링, {pd.Timestamp.now():%Y-%m-%d} 기준)", fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(BASE / "coffee_store_count.png", dpi=150)

def main():
    h = crawl_hollys(); h.to_csv(BASE / "hollys.csv", index=False, encoding="utf-8-sig")
    b = crawl_coffeebean(); b.to_csv(BASE / "coffeebean.csv", index=False, encoding="utf-8-sig")
    print(f"할리스 {len(h)}개, 커피빈 {len(b)}개")
    print("할리스 시도별:", Counter(h['region'].map(sido)).most_common())
    print("커피빈 시도별:", Counter(b['address'].map(sido)).most_common())
    plot(h, b)

if __name__ == "__main__":
    main()
