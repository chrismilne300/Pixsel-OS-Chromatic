/* Host-only opaque allocator for pinned upstream WifiFileUpload ABI. */
#include <stdlib.h>
#include "wifi_file_store.h"
WifiFileUpload *px_alloc(void) {return calloc(1, sizeof(WifiFileUpload));}
void px_free(WifiFileUpload *u) {if (u) {WifiFile_Abort(u); free(u);}}
