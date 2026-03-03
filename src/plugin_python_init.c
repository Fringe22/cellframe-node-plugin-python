#include "plugin_python_init.h"
#include "dap_common.h"

#include <Python.h>

#define LOG_TAG "plugin-python-init"

int plugin_python_init(void) {
    if (Py_IsInitialized()) {
        log_it(L_WARNING, "Python interpreter already initialized");
        return 0;
    }

    log_it(L_INFO, "Initializing Python interpreter...");
    Py_InitializeEx(0);

    if (!Py_IsInitialized()) {
        log_it(L_ERROR, "Failed to initialize Python interpreter");
        return -1;
    }

    log_it(L_INFO, "Python %s initialized", Py_GetVersion());
    return 0;
}

void plugin_python_deinit(void) {
    if (Py_IsInitialized()) {
        log_it(L_INFO, "Finalizing Python interpreter...");
        Py_FinalizeEx();
    }
}
