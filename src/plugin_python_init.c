#include "plugin_python_init.h"
#include <stdio.h>

int plugin_python_init(void) {
    printf("Initializing Python interpreter...\n");
    return 0;
}

void plugin_python_deinit(void) {
    printf("Deinitializing Python interpreter...\n");
}
