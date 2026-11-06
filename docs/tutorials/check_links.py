"""教材の Markdown のリンクを検査する。

    python docs/tutorials/check_links.py

- 相対リンク：リンク先のファイルやディレクトリが、リポジトリに実在するか。
- ページ内リンク（#...）：GitHub が見出しから作る ID と一致するか。
存在しないリンクが一つでもあれば、終了コード 1 を返す。
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
FILES = [HERE / "README.md", HERE / "master_A.md", HERE / "master_B.md", HERE / "UPDATE_NOTES_2026-11.md",
         HERE.parents[1] / "README.md", HERE.parents[1] / "research/paper1/README.md",
         HERE.parents[1] / "research/paper1/inputs/README.md",
         HERE.parents[1] / "research_extensions/paper1_strengthening/README.md",
         HERE.parents[1] / "research_extensions/paper1_strengthening/journal_candidate/README.md"]


def github_slug(heading, seen):
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)          # 文字・数字・_・-・空白以外を取り除く
    s = s.replace(" ", "-")
    n = seen.get(s, 0)
    seen[s] = n + 1
    return s if n == 0 else f"{s}-{n}"


def anchors(md):
    seen, out = {}, set()
    in_code = False
    for line in md.split("\n"):
        if line.startswith("```"):
            in_code = not in_code
        if in_code:
            continue
        m = re.match(r"(#{1,6})\s+(.*)", line)
        if m:
            out.add(github_slug(m.group(2), seen))
    return out


def main():
    bad = 0
    for f in FILES:
        text = f.read_text()
        body = re.sub(r"```.*?```", "", text, flags=re.S)
        own = anchors(text)
        for label, target in re.findall(r"!?\[([^\]]*)\]\(([^)\s]+)\)", body):
            if re.match(r"[a-z]+://", target):
                continue
            path, _, frag = target.partition("#")
            dest = (f.parent / path).resolve() if path else f
            if path and not dest.exists():
                print(f"{f.name}: リンク先がない: {target}")
                bad += 1
                continue
            if frag:
                targets = own if not path else anchors(dest.read_text())
                if frag not in targets:
                    print(f"{f.name}: 見出しがない: {target}")
                    bad += 1
    print("OK" if bad == 0 else f"{bad} 件の問題")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
