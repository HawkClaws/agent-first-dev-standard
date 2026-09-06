#!/usr/bin/env python3
"""スキルの出荷条件を、コピー先(クリーンルーム)で検査する。

v0.40 の事故——assets だけ平文化して SKILL.md 6本を直し漏らし、導入先
(`.claude/skills/`)ではリンクが全部切れていたのに、開発環境ではエージェントが
基準本文を辿れてしまうので気づけなかった——の再発防止。

検証条件(リポジトリのルート)ではなく、出荷条件(README の cp 手順どおりに
コピーした先)で回す。skills/README.md は配布物ではないので対象外。
"""
import os
import re
import shutil
import sys
import tempfile

SKILLS = ["flow", "design-memo", "crosscheck", "pr-guide", "first-review", "update-map"]

# 配布物に書いてはいけないもの。理由は skills/flow/SKILL.md:
# 「基準へのリンク・§番号は書かない(コピー先では辿れず、利用者には意味を持たない)」
FORBIDDEN = [
    (re.compile(r"standard\.md"), "基準本文への参照(コピー先には standard.md が無い)"),
    (re.compile(r"§\s*\d"), "基準の§番号(コピー先では辿れず、利用者に意味を持たない)"),
]

# 対象外にするリンク: 外部URL・アンカーのみ・mailto
SKIP_LINK = re.compile(r"^(https?:|mailto:|#)")
# markdown のインラインリンク [text](target)
LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def iter_files(root):
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            yield os.path.join(dirpath, fn)


def main():
    repo = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    src = os.path.join(repo, "skills")
    errors = []

    missing = [s for s in SKILLS if not os.path.isdir(os.path.join(src, s))]
    if missing:
        print(f"::error::skills/ に無いスキル: {', '.join(missing)}")
        return 1

    # 実際に存在するスキルディレクトリが SKILLS と一致するか
    # (新設したのに README の cp 手順とこの検査に足し忘れる事故を拾う)
    actual = sorted(
        d for d in os.listdir(src) if os.path.isdir(os.path.join(src, d))
    )
    if actual != sorted(SKILLS):
        errors.append(
            f"skills/ の中身とコピー対象リストが食い違う: "
            f"実在={actual} / 対象={sorted(SKILLS)}。"
            f"skills/README.md の cp 手順と本スクリプトの SKILLS を揃えること"
        )

    with tempfile.TemporaryDirectory() as tmp:
        # README の cp 手順どおりに「導入先」を作る
        dest = os.path.join(tmp, "consumer-repo", ".claude", "skills")
        os.makedirs(dest)
        for s in SKILLS:
            if os.path.isdir(os.path.join(src, s)):
                shutil.copytree(os.path.join(src, s), os.path.join(dest, s))

        for path in sorted(iter_files(dest)):
            rel = os.path.relpath(path, dest)
            if not path.endswith(".md"):
                continue
            with open(path, encoding="utf-8") as fh:
                text = fh.read()

            for lineno, line in enumerate(text.splitlines(), 1):
                for pat, why in FORBIDDEN:
                    if pat.search(line):
                        errors.append(f"{rel}:{lineno}: {why} — {line.strip()[:100]}")

                for target in LINK.findall(line):
                    t = target.split()[0].strip("<>")
                    if SKIP_LINK.match(t):
                        continue
                    t = t.split("#")[0]
                    if not t:
                        continue
                    resolved = os.path.normpath(
                        os.path.join(os.path.dirname(path), t)
                    )
                    if not os.path.exists(resolved):
                        # コピー先の外を指していないかも明示する
                        outside = not os.path.abspath(resolved).startswith(
                            os.path.abspath(dest)
                        )
                        note = "コピー先の外を指している" if outside else "コピー先に存在しない"
                        errors.append(f"{rel}:{lineno}: リンク切れ({note}): {t}")

            # frontmatter: name と description、name はディレクトリ名と一致
            if os.path.basename(path) == "SKILL.md":
                skill_dir = rel.split(os.sep)[0]
                if not text.startswith("---\n"):
                    errors.append(f"{rel}: frontmatter が無い")
                    continue
                fm = text.split("---\n", 2)[1]
                name = re.search(r"^name:\s*(\S+)", fm, re.M)
                desc = re.search(r"^description:\s*(\S)", fm, re.M)
                if not name:
                    errors.append(f"{rel}: frontmatter に name が無い")
                elif name.group(1) != skill_dir:
                    errors.append(
                        f"{rel}: frontmatter の name={name.group(1)} が "
                        f"ディレクトリ名 {skill_dir} と違う"
                    )
                if not desc:
                    errors.append(f"{rel}: frontmatter に description が無い")

    if errors:
        print(f"出荷条件の検査で {len(errors)} 件:")
        for e in errors:
            print(f"::error::{e}")
        return 1

    print(f"OK: {len(SKILLS)} スキルをコピー先で検査、指摘なし")
    return 0


if __name__ == "__main__":
    sys.exit(main())
