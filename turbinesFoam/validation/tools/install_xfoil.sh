#!/usr/bin/env bash
# Build Drela's XFOIL 6.99 (GPL, https://web.mit.edu/drela/Public/web/xfoil/)
# headless-capable with gfortran into <repo>/.tools/xfoil/bin/xfoil.
# The tarball is untrusted data: it is downloaded and unpacked in its own
# directories under .tools/ and never executed except the binary we build.
# Usage: install_xfoil.sh [--force]
set -e -u
cd "${0%/*}/../../.." || exit
ROOT=$(pwd)
DEST="$ROOT/.tools/xfoil"
URL="https://web.mit.edu/drela/Public/web/xfoil/xfoil6.99.tgz"
SHA256="5c0250643f52ce0e75d7338ae2504ce7907f2d49a30f921826717b8ac12ebe40"

if [ -x "$DEST/bin/xfoil" ] && [ "${1:-}" != "--force" ]; then
    echo "xfoil already installed: $DEST/bin/xfoil"; exit 0
fi
command -v gfortran >/dev/null || { echo "gfortran not found" >&2; exit 1; }

DL=$(mktemp -d "$ROOT/.tools/xfoil-dl.XXXXXX" 2>/dev/null || { mkdir -p "$ROOT/.tools"; mktemp -d "$ROOT/.tools/xfoil-dl.XXXXXX"; })
curl -fsSL -o "$DL/xfoil.tgz" "$URL"
echo "$SHA256  $DL/xfoil.tgz" | sha256sum -c - || { echo "checksum mismatch" >&2; exit 1; }
SRC="$DL/src"; mkdir -p "$SRC"
tar xzf "$DL/xfoil.tgz" -C "$SRC" --no-same-owner
X="$SRC/Xfoil"

# Double precision, as recommended in the XFOIL notes.
FF="-O2 -fdefault-real-8 -std=legacy -w"
( cd "$X/plotlib" && cp config.make.gfortranDP config.make && make -s clean >/dev/null 2>&1 || true
  make -s FFLAGS="$FF" CFLAGS="-O2 -DUNDERSCORE -I/usr/include/X11" ) >/dev/null
mkdir -p "$DEST/bin"
( cd "$X/bin" && make -f Makefile_gfortran xfoil \
    FC=gfortran FFLAGS="$FF" FFLOPT="$FF" CC=gcc CFLAGS="-O2 -DUNDERSCORE" \
    PLTOBJ="$(ls "$X"/plotlib/libPlt_*.a | head -1)" PLTLIB="-lX11" \
    OSOBJ="frplot0.o" BINDIR="$DEST/bin/" INSTALLCMD="install" ) > "$DL/build.log" 2>&1 \
  || { tail -30 "$DL/build.log" >&2; echo "build failed; log in $DL/build.log" >&2; exit 1; }
echo "installed: $DEST/bin/xfoil (build log: $DL/build.log)"
