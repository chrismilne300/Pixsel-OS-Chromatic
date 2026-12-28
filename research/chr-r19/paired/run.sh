#!/bin/bash
set -euo pipefail
# Execute in a disposable build directory with copies of R19 source.
# First arg is staged R16 fs directory; second is unchanged R17 native/src.
python3 prepare.py "$1"
gcc -std=c99 -g -O1 -Wall -Wextra -Werror -fsanitize=address,undefined -fno-pie -no-pie -DR19_OFFLINE_TEST -Ishim -Ipff/include -I"$2" -I. r19_provider.c test_r19.c "$2/r17_catalogue.c" pff/src/pff.c -o test_r19
ASAN_OPTIONS=detect_leaks=0 ./test_r19
# Check no physical attachment function is present in the non-test object.
gcc -std=c99 -Wall -Wextra -Werror -Ishim -Ipff/include -I. -c r19_provider.c -o blocked.o
! nm blocked.o | grep -E 'r19_attach_test|disk_writep'
printf 'PASS non-test object has no attachment or disk-write symbol\n'
