#!/usr/bin/env bash
# Builds the whole site: the main game at the root and every update/* branch
# under preview/<name>/, so an update can be played before it goes into main.
set -euo pipefail
G=/tmp/godot/godot
SITE="$PWD/site"
STAMP=$(TZ=Asia/Tashkent date '+%d.%m %H:%M')
rm -rf "$SITE"
mkdir -p "$SITE/preview"

# project folder, output folder, version label shown in the menu, commit
export_game() {
  local dir=$1 out=$2 label=$3 sha=$4
  sed -i "/^config\/version=/d; s|^config/name=.*|&\nconfig/version=\"$label\"|" "$dir/project.godot"
  "$G" --headless --path "$dir" --import > "/tmp/import-$sha.log" 2>&1 || true
  mkdir -p "$out"
  "$G" --headless --path "$dir" --export-release "Web" "$out/index.html" > "/tmp/export-$sha.log" 2>&1
  test -f "$out/index.html" && test -f "$out/index.wasm" && test -f "$out/index.pck"
  # A new file name for every build, so browsers never reuse old game data.
  local pack="index-$sha.pck"
  mv "$out/index.pck" "$out/$pack"
  sed -i "s/\"index\.pck\":/\"$pack\":/; s/\"executable\":\"index\"/\"executable\":\"index\",\"mainPack\":\"$pack\"/" "$out/index.html"
  grep -q "\"mainPack\":\"$pack\"" "$out/index.html"
}

export_game "$PWD" "$SITE" "$STAMP" "$(git rev-parse --short HEAD)"
echo "main: $(git log -1 --format='%h %s')"

git fetch -q origin '+refs/heads/update/*:refs/remotes/origin/update/*' || true
items=""
for ref in $(git for-each-ref --format='%(refname:strip=3)' refs/remotes/origin/update/); do
  slug=${ref#update/}
  slug=${slug//\//-}
  sha=$(git rev-parse --short "origin/$ref")
  wt="/tmp/worktrees/$slug"
  git worktree add -q --detach "$wt" "origin/$ref"
  if export_game "$wt" "$SITE/preview/$slug" "$STAMP · проверка: $slug" "$sha"; then
    when=$(TZ=Asia/Tashkent git log -1 --date=format-local:'%d.%m %H:%M' --format=%cd "origin/$ref")
    items+="<li><a href=\"$slug/\">$slug</a><span>$when</span></li>"
    echo "preview $slug: $(git log -1 --format='%h %s' "origin/$ref")"
  else
    echo "::warning::Preview of $ref could not be built"
    rm -rf "$SITE/preview/$slug"
  fi
done
[ -n "$items" ] || items="<li class=\"none\">Сейчас нет обновлений на проверке.</li>"

cat > "$SITE/preview/index.html" <<HTML
<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Обновления на проверке</title>
<style>
body{margin:0;min-height:100vh;background:#18200f;color:#f2e8c2;font:18px Georgia,serif;display:flex;justify-content:center;align-items:flex-start}
main{margin:48px 16px;padding:28px 32px;max-width:560px;width:100%;background:#1f2a16;border:3px solid #7c8057;outline:2px solid #d6a84a;outline-offset:-9px}
h1{color:#f7cc6b;font-size:26px;margin:0 0 6px}p{color:#b8bc8c;margin:0 0 20px;font-size:15px}
ul{list-style:none;padding:0;margin:0}li{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-top:1px solid #3a4528}
a{color:#f2e8c2;font-weight:bold}span{color:#b8bc8c;font-size:15px}.none{color:#b8bc8c}
.back{display:inline-block;margin-top:22px;color:#f7cc6b}
</style></head><body><main>
<h1>Обновления на проверке</h1>
<p>Здесь можно поиграть в обновление до того, как оно попадёт в основную игру.</p>
<ul>$items</ul>
<a class="back" href="../">← основная игра</a>
</main></body></html>
HTML
