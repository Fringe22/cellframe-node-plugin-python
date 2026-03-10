#include "plugin_python_init.h"
#include "dap_plugin.h"
#include "dap_config.h"
#include "dap_common.h"

#define LOG_TAG "plugin-python"

/**
 * Binary plugin entry point — called by dap_plugin_binary via dlsym("plugin_init")
 *
 * @param a_plugin_config  Config from {plugin_dir}/{name}.cfg or NULL
 * @param a_error_str      Error string output (caller frees)
 * @return 0 on success, negative on error
 */
int plugin_init(dap_config_t *a_plugin_config, char **a_error_str)
{
    log_it(L_NOTICE, "Cellframe Python plugin loading...");

    int rc = plugin_python_init(a_plugin_config, a_error_str);
    if (rc) {
        log_it(L_ERROR, "Python plugin initialization failed: %d", rc);
        return rc;
    }

    log_it(L_NOTICE, "Cellframe Python plugin loaded successfully");
    return 0;
}

void plugin_deinit(void)
{
    log_it(L_NOTICE, "Cellframe Python plugin unloading...");
    plugin_python_deinit();
    log_it(L_NOTICE, "Cellframe Python plugin unloaded");
}
