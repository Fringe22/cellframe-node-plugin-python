#pragma once

#include "dap_config.h"

#ifdef __cplusplus
extern "C" {
#endif

int plugin_python_init(dap_config_t *a_config, char **a_error_str);
void plugin_python_deinit(void);

#ifdef __cplusplus
}
#endif
