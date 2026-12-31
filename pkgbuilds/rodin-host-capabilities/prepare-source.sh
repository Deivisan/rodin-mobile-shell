#!/bin/sh
# Generate the immutable source input of this package from the exact contract.
set -eu
[ "$#" -eq 1 ] || { echo 'usage: prepare-source.sh PATH_TO_RODIN_MOBILE_SHELL_CHECKOUT' >&2;exit 2; }
repo=$1
pin=4d7533226026ce39920d0e8d9b225347a771b4ba
out=rodin-host-capabilities-$pin.tar
# Only the canonical stage script, its explicit inputs and corresponding tests.
git -C "$repo" cat-file -e "$pin^{commit}"
git -C "$repo" archive --format=tar --prefix=contract/ --output="$PWD/$out" "$pin" \
 hardware/rodin plugins/noctalia/rodin-host-status
sha256sum -c SOURCE.sha256
