#!/bin/sh
cd "$(dirname "$0")" || exit 1
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3,10))' 2>/dev/null; then
  echo 'Please install Python 3.10 or later.'
  echo '请先安装 Python 3.10 或以上版本。 https://www.python.org/downloads/'
  read -r _
  exit 1
fi
exec python3 -B -m curiosity.newsroom --open "$@"
