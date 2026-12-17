# -*- coding: utf-8 -*-
"""공공데이터포털(한국문화관광연구원 출입국관광통계) OpenAPI로
2023~2024년 월별 방한 외래관광객(입국자) 수를 미국·일본·중국별로 수집해 추이 그래프를 그린다.

환경변수 TOUR_SERVICE_KEY 에 공공데이터포털 인증키를 넣고 실행:
    TOUR_SERVICE_KEY=... python tour_arrivals.py
출력: tour_arrivals.csv, tour_arrivals.png
"""
import json, os, sys, time, urllib.request
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
URL = "http://openapi.tour.go.kr/openapi/service/EdrcntTourismStatsService/getEdrcntTourismStatsList"
COUNTRIES = {"미국": "275", "일본": "130", "중국": "112"}
YEARS = (2023, 2024)
ED_CD = "E"  # E: 방한 외래관광객(입국), D: 국민 해외관광객(출국)

def fetch(key, ym, nat_cd):
    q = f"?_type=json&serviceKey={key}&YM={ym}&NAT_CD={nat_cd}&ED_CD={ED_CD}"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(URL + q, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            err = str(e).replace(key, "***")
            time.sleep(1.5)
    raise RuntimeError(f"{ym} {nat_cd}: {err}")

def collect(key):
    rows = []
    for name, cd in COUNTRIES.items():
        for y in YEARS:
            for m in range(1, 13):
                ym = f"{y}{m:02d}"
                d = fetch(key, ym, cd)
                items = d["response"]["body"]["items"]
                if not items:
                    print(f"{name} {ym}: 데이터 없음"); continue
                rows.append({"국가": name, "국가코드": cd, "연월": ym, "입국자 수": int(items["item"]["num"])})
    return pd.DataFrame(rows)

def plot(df):
    for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",):
        font_manager.fontManager.addfont(f)
    plt.rcParams["font.family"] = "Noto Sans CJK JP"
    plt.rcParams["axes.unicode_minus"] = False
    df["날짜"] = pd.to_datetime(df["연월"], format="%Y%m")
    colors = {"중국": "#d62728", "일본": "#1f77b4", "미국": "#2ca02c"}
    fig, ax = plt.subplots(figsize=(11, 6))
    for name in COUNTRIES:
        s = df[df["국가"] == name].sort_values("날짜")
        ax.plot(s["날짜"], s["입국자 수"] / 10000, marker="o", lw=2, color=colors[name], label=name)
        last = s.iloc[-1]
        ax.annotate(f"{last['입국자 수']/10000:.1f}만", (last["날짜"], last["입국자 수"] / 10000),
                    textcoords="offset points", xytext=(6, 0), color=colors[name], fontsize=9)
    ax.set_title("2023~2024년 월별 방한 외래관광객(입국자) 수 추이: 미국·일본·중국", fontsize=14, pad=12)
    ax.set_ylabel("입국자 수 (만 명)")
    ax.set_xlabel("연월")
    ax.grid(alpha=0.3)
    ax.legend(title="국적")
    fig.text(0.01, 0.01, "출처: 공공데이터포털 한국문화관광연구원 출입국관광통계서비스 (방한 외래관광객)", fontsize=8, color="gray")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(BASE / "tour_arrivals.png", dpi=150)

def main():
    key = os.environ.get("TOUR_SERVICE_KEY")
    if not key:
        sys.exit("환경변수 TOUR_SERVICE_KEY 가 필요합니다.")
    df = collect(key)
    df.to_csv(BASE / "tour_arrivals.csv", index=False, encoding="utf-8-sig")
    plot(df)
    print(df.pivot(index="연월", columns="국가", values="입국자 수").to_string())
    print(df.groupby(["국가", df["연월"].str[:4]])["입국자 수"].sum().unstack())

if __name__ == "__main__":
    main()
