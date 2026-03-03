#include "plugin_python_init.h"
#include "dap_plugin.h"
#include "dap_common.h"

#define LOG_TAG "plugin-python"

int plugin_init(void *a_config) {
    log_it(L_NOTICE, "Cellframe Python plugin loading...");
    int rc = plugin_python_init();
    if (rc) {
        log_it(L_ERROR, "Python plugin initialization failed: %d", rc);
        return rc;
    }
    log_it(L_NOTICE, "Cellframe Python plugin loaded");
    return 0;
}

void plugin_deinit(void) {
    log_it(L_NOTICE, "Cellframe Python plugin unloading...");
    plugin_python_deinit();
    log_it(L_NOTICE, "Cellframe Python plugin unloaded");
}
