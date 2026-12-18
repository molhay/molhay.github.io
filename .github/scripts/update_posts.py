"""네이버 블로그 RSS에서 최신 공개 글 10개를 읽어 index.html의 '현장 칼럼' 목록을 갱신합니다.

- 이미 홈페이지에 있는 글(같은 글 번호)은 그 줄을 그대로 둡니다.
  그래서 손으로 다듬은 분류·설명 문구는 지워지지 않습니다.
- 새 글만 RSS의 카테고리와 본문 첫 부분으로 자동 작성합니다.
"""
import html
import re
import urllib.request
import xml.etree.ElementTree as ET

RSS_URL = "https://rss.blog.naver.com/jcstorying.xml"
PAGE = "index.html"
COUNT = 10
START = re.compile(r"(<!-- POSTS:START[^>]*-->\n)(.*?)(\s*<!-- POSTS:END -->)", re.S)
INDENT = "      "

# 글 첫머리의 인사말·경력 소개는 설명에서 뺍니다.
GREETING = [
    r"안녕하세요\.?",
    r"2004년 보험사 입사 때부터[^.]*?입니다\.?",
    r"\(보험사 보상실무 18년\)",
]


def summary(desc: str) -> str:
    text = re.sub(r"<[^>]+>", " ", desc)
    text = html.unescape(text)
    for g in GREETING:
        text = re.sub(g, " ", text)
    text = re.sub(r"\s+", " ", text).strip(" .")
    # 첫 문장(또는 앞 60자)만 사용
    first = re.split(r"(?<=[.?!])\s", text, maxsplit=1)[0]
    if len(first) > 60:
        first = first[:58].rstrip() + "…"
    return first


def main() -> None:
    req = urllib.request.Request(RSS_URL, headers={"User-Agent": "Mozilla/5.0 (homepage column updater)"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
    items = root.findall("./channel/item")[:COUNT]
    if not items:
        print("RSS에 글이 없어 변경하지 않습니다.")
        return

    page = open(PAGE, encoding="utf-8").read()
    m = START.search(page)
    if not m:
        raise SystemExit("index.html에서 POSTS:START / POSTS:END 표시를 찾지 못했습니다.")

    existing = {}
    for line in m.group(2).splitlines():
        found = re.search(r"jcstorying/(\d+)", line)
        if found:
            existing[found.group(1)] = line.strip()

    lines = []
    for it in items:
        guid = it.findtext("guid") or it.findtext("link") or ""
        log_no = re.search(r"(\d{9,})", guid)
        if not log_no:
            continue
        log_no = log_no.group(1)
        if log_no in existing:
            lines.append(existing[log_no])
            continue
        title = html.escape((it.findtext("title") or "").strip())
        cat = html.escape((it.findtext("category") or "칼럼").strip())
        sub = html.escape(summary(it.findtext("description") or ""))
        url = f"https://blog.naver.com/jcstorying/{log_no}"
        lines.append(
            f'<a class="post" href="{url}" target="_blank" rel="noopener"><span class="cat">{cat}</span>'
            f"<div><b>{title}</b><small>{sub}</small></div><span class=\"ar\">→</span></a>"
        )

    block = "".join(INDENT + l + "\n" for l in lines).rstrip("\n")
    new_page = page[: m.start(2)] + block + page[m.end(2):]
    if new_page != page:
        open(PAGE, "w", encoding="utf-8").write(new_page)
        print("칼럼 목록을 갱신했습니다.")
    else:
        print("새 글이 없어 변경하지 않습니다.")


if __name__ == "__main__":
    main()
