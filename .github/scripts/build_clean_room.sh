#!/usr/bin/env bash
# skills/README.md の cp 手順どおりに導入先を作り、コピー元(skills/)と
# standard.md を作業ツリーから消して、基準本文へ到達不可能な状態を作る。
#
# skills-clean-room.yml(check_skills_clean_room.py)は別プロセスの一時ディレクトリで
# コピー先だけを検査するが、ここでは同じ Claude セッションに読ませる都合上それでは
# 不十分(cwd に standard.md が残っていれば読めてしまう)。そのため物理的に rm する。
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$repo_root"

mkdir -p .claude/skills
for s in flow design-memo crosscheck pr-guide first-review update-map; do
  cp -r "skills/$s" ".claude/skills/$s"
done
rm -rf skills standard.md

echo "--- .claude/skills/ の中身 ---"
find .claude/skills -type f | sort
