"""Convert a saved HTML page to plain text. Usage: python3 -I html2text.py <in.html> <out.txt>"""
import sys
from bs4 import BeautifulSoup

src, dst = sys.argv[1], sys.argv[2]
with open(src, "rb") as f:
    soup = BeautifulSoup(f.read(), "html.parser")
for tag in soup(["script", "style", "noscript", "svg", "nav", "footer", "header", "form"]):
    tag.decompose()
title = soup.title.get_text(" ", strip=True) if soup.title else ""
meta_date = ""
for key in ("article:published_time", "og:updated_time", "date", "pubdate"):
    m = soup.find("meta", attrs={"property": key}) or soup.find("meta", attrs={"name": key})
    if m and m.get("content"):
        meta_date = m["content"]
        break
body = soup.find("article") or soup.find("main") or soup.body or soup
lines = []
for el in body.find_all(["h1", "h2", "h3", "h4", "p", "li", "td", "th", "blockquote"]):
    t = el.get_text(" ", strip=True)
    if t and (not lines or lines[-1] != t):
        lines.append(t)
with open(dst, "w") as f:
    f.write(f"TITLE: {title}\nDATE: {meta_date}\n\n" + "\n".join(lines))
print(f"{dst}: {len(lines)} blocks")
