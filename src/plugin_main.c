#include <stdio.h>

int plugin_python_init(void) {
    printf("Python plugin initialized\n");
    return 0;
}

void plugin_python_deinit(void) {
    printf("Python plugin deinitialized\n");
}

int plugin_init(void) {
    return plugin_python_init();
}

void plugin_deinit(void) {
    plugin_python_deinit();
}
