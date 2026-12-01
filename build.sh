#!/usr/bin/env bash
# Packs the module - there is nothing to compile.
set -euo pipefail
cd "$(dirname "$0")"

VER=$(grep '^version=' module.prop | cut -d= -f2)
ZIP="redmagic-10-pro-sms-fix-$VER.zip"
rm -f "$ZIP"
zip -q -r "$ZIP" module.prop customize.sh common.sh post-fs-data.sh service.sh \
    README.md LICENSE CHANGELOG.md update.json
echo "Modul: $ZIP"
