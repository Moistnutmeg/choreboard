#!/usr/bin/env bash
# Rebuilds static/kit/ from the moist-kit theme kit, which must sit beside this repo. The built files are committed, so running the board does not need it.
set -euo pipefail
cd "$(dirname "$0")"
esb=${ESBUILD:-../../office-diorama/node_modules/.bin/esbuild}
"$esb" theme.js --bundle --minify --outfile=../static/kit/kit.js --log-level=warning
# this board carries the fonts as .ttf
"$esb" ../../moist-kit/kit/themes.css --bundle --minify '--external:*.woff2' --log-level=warning \
  | sed -E 's/\.woff2/.ttf/g; s/format\(("?)woff2("?)\)/format(\1truetype\2)/g' > ../static/kit/kit.css
printf '.logo{%s}\n' "$(python3 -B ../../moist-kit/kit/logo.py logo.txt)" >> ../static/kit/kit.css
