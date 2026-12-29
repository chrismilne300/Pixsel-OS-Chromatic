#!/usr/bin/env bash
set -euxo pipefail
gcc --version | head -1
gcc -D_GNU_SOURCE -Wall -Wextra -Werror -O2 wifi_file_store.c wifi_file_store_test.c -o wifi_store_test
./wifi_store_test
gcc -D_GNU_SOURCE -Wall -Wextra -Werror -g -fsanitize=address,undefined wifi_file_store.c wifi_file_store_test.c -o wifi_store_sanitize
ASAN_OPTIONS=detect_leaks=0 ./wifi_store_sanitize
gcc -D_GNU_SOURCE -Wall -Wextra -Werror -Wno-unused-parameter -O2 -Imcu/tests/host/stubs -Imcu/tests/host/stubs/wifi -Imcu/components/common -Imcu/main mcu/tests/host/wifi_network_test.c -o wifi_network_test
./wifi_network_test
gcc -D_GNU_SOURCE -Wall -Wextra -Werror -Wno-unused-parameter -O2 -Imcu/tests/host/stubs -Imcu/tests/host/stubs/wifi -Imcu/components/common -Imcu/main mcu/tests/host/wifi_credentials_test.c -o wifi_credentials_test
./wifi_credentials_test
python3 read_only_client_fixture.py installer/library.py
