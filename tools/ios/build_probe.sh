#!/bin/bash
# Launcher-only development build. No HG/SS tables, private inputs, GBA or game code.
set -euo pipefail
cd "$(dirname "$0")/../.."
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
mkdir "$t/tables"
cat > "$t/tables/sources.cmake" <<'EOF'
set(RC_GENERATED_SOURCES "${CMAKE_CURRENT_LIST_DIR}/rc_tables.cpp")
EOF
cat > "$t/tables/rc_tables.cpp" <<'EOF'
#include "recomp_rt.h"
const RcChunk rc_chunks[1] = {};
const melonDS::u32 rc_num_chunks = 0;
RcSection rc_sections[1] = {};
const melonDS::u32 rc_num_sections = 0;
EOF
cat > "$t/tables/apps_table.cpp" <<'EOF'
#include "recomp_api.h"
const RcApp rc_apps[1] = {};
const unsigned rc_num_apps = 0;
const RcApp rc_focus_syms[1] = {};
const unsigned rc_num_focus_syms = 0;
EOF
# Omit portable_images.h: main.cpp provides both zero-valued overlay helpers
# when no portable metadata is supplied. Do not create a partial header.
unset SSR_GBA_DIR FULLDEX_GOOGLE_CLIENT_FILE
export FD_IOS_PROBE=1
bash tools/ios/build_all.sh "$t/tables" "" docs/fulldex-icon.png
