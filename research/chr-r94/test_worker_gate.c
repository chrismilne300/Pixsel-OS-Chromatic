/* Native test of the actual patched Shiny Relay X7 worker entry points.
 * No mock hardware functions are linked; calls to those functions must not
 * remain reachable from these entry points. */
#include "cf_x7.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
int main(void)
{
    static const unsigned char sha[32] = {0};
    const int saves[] = {0, 1};
    const unsigned sizes[] = {0, 32768, 4194304};
    for (unsigned i = 0; i < 3; i++)
        for (unsigned j = 0; j < 2; j++) {
            const char *r = X7_Save("test.gbc", sizes[i], 32768, saves[j], 0, sha);
            assert(r && !strcmp(r, "X7 WRITE DISABLED"));
            assert(!X7_Active());
        }
    X7_SetDownloadDestination(1);
    assert(!X7_DownloadDestination());
    X7_SetDownloadDestination(0);
    assert(!X7_DownloadDestination());
    puts("PASS: six X7 worker calls refused before external I/O; destination disabled.");
    return 0;
}
