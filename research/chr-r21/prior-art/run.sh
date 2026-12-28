#!/bin/bash
set -eu
cd "$(dirname "$0")"
check_blob() {
    local file=$1 expected=$2
    test "$(git hash-object "$file")" = "$expected"
    printf 'PIN_PASS %s %s\n' "$file" "$expected"
}
check_blob upstream/x_diskio.c 66f6cf8b989c805ce62aa7c29230258c4d42e884
check_blob upstream/diskio.h a1430d17b7ce0d158a9b8b205c633b4d823e4825
check_blob upstream/pff.h 78e9e50cc34730cf13a52c9f6503fae042fb7709
check_blob upstream/pffconf.h 2146c201173afe7cba8cb82a4ac3193419e6daca
check_blob upstream/LICENSE 0570f8ba54384ba8ac0bd798c4f65a9c5c50f238
bin="$(mktemp)"
trap 'rm -f "$bin"' EXIT
gcc -std=c11 -Wall -Wextra -Werror -g -fsanitize=undefined -I mock -I upstream mock_test.c -o "$bin"
"$bin"
if nm "$bin" | grep -Eq '[[:space:]]disk_writep$'; then
    echo 'FAIL: write symbol linked'
    exit 1
fi
echo 'WRITE_SYMBOL_ABSENT'
