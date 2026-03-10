#include "plugin_python_init.h"
#include "dap_common.h"
#include "dap_strfuncs.h"
#include "dap_plugin.h"
#include "dap_plugin_manifest.h"
#include "dap_file_utils.h"
#include "dap_json.h"

#include <Python.h>
#include <sys/stat.h>
#include <wchar.h>

#define LOG_TAG "plugin-python-init"

#ifndef CPYTHON_INSTALL_PREFIX
#define CPYTHON_INSTALL_PREFIX "/opt/cellframe-node"
#endif

#ifndef CPYTHON_STDLIB_REL_PATH
#define CPYTHON_STDLIB_REL_PATH "lib/python3.12"
#endif

#ifndef CPYTHON_VERSION_STR
#define CPYTHON_VERSION_STR "3.12"
#endif

typedef struct python_packages {
    char **items;
    size_t count;
} python_packages_t;

static int s_python_plugin_load(dap_plugin_manifest_t *a_manifest, void **a_pvt_data, char **a_error_str);
static int s_python_plugin_unload(dap_plugin_manifest_t *a_manifest, void *a_pvt_data, char **a_error_str);
static int s_setup_venv(const char *a_plugin_name, const char *a_venv_path);
static int s_install_packages(const char *a_plugin_name, const char *a_venv_path,
                              const python_packages_t *a_packages);
static void s_activate_venv(const char *a_venv_path);
static python_packages_t s_parse_python_packages(const char *a_manifest_dir);
static void s_free_python_packages(python_packages_t *a_packages);

typedef struct python_plugin_data {
    PyObject *module;
    char *module_name;
    char *venv_path;
} python_plugin_data_t;

static dap_config_t *s_config = NULL;

/**
 * Append a path to Python sys.path if it exists and isn't already there.
 */
static void s_sys_path_append(const char *a_path)
{
    if (!a_path || !dap_dir_test(a_path))
        return;

    PyObject *l_sys_path = PySys_GetObject("path");
    if (!l_sys_path)
        return;

    PyObject *l_py_path = PyUnicode_FromString(a_path);
    if (!l_py_path)
        return;

    if (!PySequence_Contains(l_sys_path, l_py_path))
        PyList_Append(l_sys_path, l_py_path);

    Py_DECREF(l_py_path);
}

/**
 * Configure Python sys.path with paths to our compiled modules.
 * python_dap and python_cellframe .so locations are determined at build time.
 */
static void s_setup_sys_path(dap_config_t *a_config)
{
    const char *l_prefix = CPYTHON_INSTALL_PREFIX;
    if (a_config) {
        const char *l_cfg_prefix = dap_config_get_item_str(a_config, "python", "home");
        if (l_cfg_prefix)
            l_prefix = l_cfg_prefix;
    }

    char *l_default_modules_path = dap_strdup_printf("%s/lib/python-modules", l_prefix);
    s_sys_path_append(l_default_modules_path);
    log_it(L_INFO, "Added default modules path: %s", l_default_modules_path);
    DAP_DELETE(l_default_modules_path);

    const char *l_python_modules_path = NULL;
    if (a_config)
        l_python_modules_path = dap_config_get_item_str(a_config, "python", "modules_path");

    if (l_python_modules_path) {
        s_sys_path_append(l_python_modules_path);
        log_it(L_INFO, "Added Python modules path: %s", l_python_modules_path);
    }

    const char *l_extra_path = NULL;
    if (a_config)
        l_extra_path = dap_config_get_item_str(a_config, "python", "extra_path");
    if (l_extra_path) {
        s_sys_path_append(l_extra_path);
        log_it(L_INFO, "Added extra Python path: %s", l_extra_path);
    }
}

/**
 * Initialize the Python interpreter, configure paths,
 * and register the "python" plugin type.
 */
static wchar_t s_python_home[PATH_MAX] = {0};

int plugin_python_init(dap_config_t *a_config, char **a_error_str)
{
    s_config = a_config;

    if (Py_IsInitialized()) {
        log_it(L_WARNING, "Python interpreter already initialized");
    } else {
        const char *l_prefix = CPYTHON_INSTALL_PREFIX;
        if (a_config) {
            const char *l_cfg_prefix = dap_config_get_item_str(a_config, "python", "home");
            if (l_cfg_prefix)
                l_prefix = l_cfg_prefix;
        }

        mbstowcs(s_python_home, l_prefix, PATH_MAX - 1);
        Py_SetPythonHome(s_python_home);

        char *l_stdlib_path = dap_strdup_printf("%s/%s", l_prefix, CPYTHON_STDLIB_REL_PATH);
        log_it(L_INFO, "Python home: %s, stdlib: %s", l_prefix, l_stdlib_path);
        DAP_DELETE(l_stdlib_path);

        log_it(L_INFO, "Initializing embedded Python %s interpreter...", CPYTHON_VERSION_STR);
        Py_InitializeEx(0);

        if (!Py_IsInitialized()) {
            if (a_error_str)
                *a_error_str = dap_strdup("Failed to initialize Python interpreter");
            return -1;
        }

        log_it(L_INFO, "Python %s initialized (embedded, static)", Py_GetVersion());
    }

    s_setup_sys_path(a_config);

    dap_plugin_type_callbacks_t l_callbacks = {
        .load = s_python_plugin_load,
        .unload = s_python_plugin_unload
    };
    int rc = dap_plugin_type_create("python", &l_callbacks);
    if (rc) {
        log_it(L_ERROR, "Failed to register 'python' plugin type: %d", rc);
        if (a_error_str)
            *a_error_str = dap_strdup("Failed to register 'python' plugin type");
        return -2;
    }
    log_it(L_NOTICE, "Plugin type 'python' registered");

    return 0;
}

void plugin_python_deinit(void)
{
    if (Py_IsInitialized()) {
        log_it(L_INFO, "Finalizing Python interpreter...");
        if (Py_FinalizeEx() < 0)
            log_it(L_WARNING, "Py_FinalizeEx returned error");
    }
    s_config = NULL;
}

/**
 * Parse python_packages array from the plugin's manifest.json.
 * This keeps Python-specific fields out of the generic dap_plugin_manifest_t.
 */
static python_packages_t s_parse_python_packages(const char *a_manifest_dir)
{
    python_packages_t l_result = {0};
    char *l_manifest_path = dap_strdup_printf("%s/manifest.json", a_manifest_dir);
    dap_json_t *l_json = dap_json_from_file(l_manifest_path);
    DAP_DELETE(l_manifest_path);

    if (!l_json)
        return l_result;

    dap_json_t *j_packages = dap_json_object_get_array(l_json, "python_packages");
    if (!j_packages) {
        dap_json_object_free(l_json);
        return l_result;
    }

    size_t l_count = dap_json_array_length(j_packages);
    if (!l_count) {
        dap_json_object_free(l_json);
        return l_result;
    }

    l_result.items = DAP_NEW_Z_COUNT(char *, l_count);
    if (!l_result.items) {
        log_it(L_CRITICAL, "%s", c_error_memory_alloc);
        dap_json_object_free(l_json);
        return l_result;
    }

    for (size_t i = 0; i < l_count; i++) {
        dap_json_t *l_item = dap_json_array_get_idx(j_packages, i);
        const char *l_str = dap_json_to_string(l_item);
        l_result.items[i] = dap_strdup(l_str);
    }
    l_result.count = l_count;

    dap_json_object_free(l_json);
    return l_result;
}

static void s_free_python_packages(python_packages_t *a_packages)
{
    if (!a_packages->items)
        return;
    for (size_t i = 0; i < a_packages->count; i++)
        DAP_DELETE(a_packages->items[i]);
    DAP_DELETE(a_packages->items);
    a_packages->items = NULL;
    a_packages->count = 0;
}

/**
 * Create a venv for the plugin if it doesn't exist.
 * Returns 0 on success.
 */
static int s_setup_venv(const char *a_plugin_name, const char *a_venv_path)
{
    struct stat l_st;
    char *l_python_bin = dap_strdup_printf("%s/bin/python3", a_venv_path);
    bool l_venv_exists = (stat(l_python_bin, &l_st) == 0);
    DAP_DELETE(l_python_bin);

    if (l_venv_exists) {
        log_it(L_DEBUG, "Plugin '%s': venv already exists at %s", a_plugin_name, a_venv_path);
        return 0;
    }

    log_it(L_INFO, "Plugin '%s': creating venv at %s", a_plugin_name, a_venv_path);

    PyObject *l_venv_mod = PyImport_ImportModule("venv");
    if (!l_venv_mod) {
        PyErr_Print();
        log_it(L_ERROR, "Plugin '%s': 'venv' module not available, falling back to system packages",
               a_plugin_name);
        return -1;
    }

    PyObject *l_create = PyObject_GetAttrString(l_venv_mod, "create");
    if (!l_create || !PyCallable_Check(l_create)) {
        PyErr_Clear();
        Py_XDECREF(l_create);
        Py_DECREF(l_venv_mod);
        log_it(L_ERROR, "Plugin '%s': venv.create not callable", a_plugin_name);
        return -1;
    }

    PyObject *l_args = PyTuple_Pack(1, PyUnicode_FromString(a_venv_path));
    PyObject *l_kwargs = PyDict_New();
    PyDict_SetItemString(l_kwargs, "with_pip", Py_True);
    PyDict_SetItemString(l_kwargs, "system_site_packages", Py_False);

    PyObject *l_result = PyObject_Call(l_create, l_args, l_kwargs);
    Py_DECREF(l_args);
    Py_DECREF(l_kwargs);
    Py_DECREF(l_create);
    Py_DECREF(l_venv_mod);

    if (!l_result) {
        PyErr_Print();
        log_it(L_ERROR, "Plugin '%s': venv.create() failed", a_plugin_name);
        return -1;
    }
    Py_DECREF(l_result);

    log_it(L_NOTICE, "Plugin '%s': venv created at %s", a_plugin_name, a_venv_path);
    return 0;
}

/**
 * Install python packages into the plugin's venv using pip.
 */
static int s_install_packages(const char *a_plugin_name, const char *a_venv_path,
                              const python_packages_t *a_packages)
{
    if (!a_packages->count)
        return 0;

    char *l_pip_path = dap_strdup_printf("%s/bin/pip3", a_venv_path);
    struct stat l_st;
    if (stat(l_pip_path, &l_st) != 0) {
        log_it(L_WARNING, "Plugin '%s': pip not found at %s, skipping package install",
               a_plugin_name, l_pip_path);
        DAP_DELETE(l_pip_path);
        return -1;
    }

    log_it(L_INFO, "Plugin '%s': installing %zu packages via pip",
           a_plugin_name, a_packages->count);

    char *l_stamp_path = dap_strdup_printf("%s/.packages_installed", a_venv_path);
    if (stat(l_stamp_path, &l_st) == 0) {
        log_it(L_DEBUG, "Plugin '%s': packages already installed (stamp exists)", a_plugin_name);
        DAP_DELETE(l_stamp_path);
        DAP_DELETE(l_pip_path);
        return 0;
    }

    PyObject *l_subprocess = PyImport_ImportModule("subprocess");
    if (!l_subprocess) {
        PyErr_Print();
        DAP_DELETE(l_stamp_path);
        DAP_DELETE(l_pip_path);
        return -1;
    }

    PyObject *l_cmd_list = PyList_New(0);
    PyList_Append(l_cmd_list, PyUnicode_FromString(l_pip_path));
    PyList_Append(l_cmd_list, PyUnicode_FromString("install"));
    PyList_Append(l_cmd_list, PyUnicode_FromString("--quiet"));

    for (size_t i = 0; i < a_packages->count; i++) {
        PyList_Append(l_cmd_list, PyUnicode_FromString(a_packages->items[i]));
        log_it(L_DEBUG, "Plugin '%s': package: %s", a_plugin_name, a_packages->items[i]);
    }

    PyObject *l_run = PyObject_GetAttrString(l_subprocess, "run");
    PyObject *l_args = PyTuple_Pack(1, l_cmd_list);
    PyObject *l_kwargs = PyDict_New();
    PyDict_SetItemString(l_kwargs, "check", Py_True);
    PyDict_SetItemString(l_kwargs, "capture_output", Py_True);

    PyObject *l_result = PyObject_Call(l_run, l_args, l_kwargs);
    Py_DECREF(l_args);
    Py_DECREF(l_kwargs);
    Py_DECREF(l_run);
    Py_DECREF(l_cmd_list);
    Py_DECREF(l_subprocess);

    int rc = 0;
    if (!l_result) {
        PyErr_Print();
        log_it(L_ERROR, "Plugin '%s': pip install failed", a_plugin_name);
        rc = -1;
    } else {
        Py_DECREF(l_result);
        FILE *l_stamp_file = fopen(l_stamp_path, "w");
        if (l_stamp_file)
            fclose(l_stamp_file);
        log_it(L_NOTICE, "Plugin '%s': %zu packages installed",
               a_plugin_name, a_packages->count);
    }

    DAP_DELETE(l_stamp_path);
    DAP_DELETE(l_pip_path);
    return rc;
}

/**
 * Activate the venv by prepending its site-packages to sys.path.
 */
static void s_activate_venv(const char *a_venv_path)
{
    PyObject *l_sys = PyImport_ImportModule("sys");
    if (!l_sys)
        return;

    PyObject *l_version_info = PyObject_GetAttrString(l_sys, "version_info");
    if (!l_version_info) {
        Py_DECREF(l_sys);
        return;
    }

    PyObject *l_major = PyObject_GetAttrString(l_version_info, "major");
    PyObject *l_minor = PyObject_GetAttrString(l_version_info, "minor");
    long major = PyLong_AsLong(l_major);
    long minor = PyLong_AsLong(l_minor);
    Py_DECREF(l_major);
    Py_DECREF(l_minor);
    Py_DECREF(l_version_info);

    char *l_site_packages = dap_strdup_printf(
        "%s/lib/python%ld.%ld/site-packages", a_venv_path, major, minor);

    PyObject *l_sys_path = PySys_GetObject("path");
    if (l_sys_path) {
        PyObject *l_py_path = PyUnicode_FromString(l_site_packages);
        if (!PySequence_Contains(l_sys_path, l_py_path))
            PyList_Insert(l_sys_path, 0, l_py_path);
        Py_DECREF(l_py_path);
    }

    Py_DECREF(l_sys);
    log_it(L_DEBUG, "Activated venv site-packages: %s", l_site_packages);
    DAP_DELETE(l_site_packages);
}

/**
 * Load callback for "python" type plugins.
 *
 * Layout:
 *   {manifest->path}/
 *     manifest.json        (type: "python", name: "my_plugin")
 *     my_plugin.cfg        (optional config)
 *     my_plugin/
 *       __init__.py        (must define init() and optionally deinit())
 */
static int s_python_plugin_load(dap_plugin_manifest_t *a_manifest, void **a_pvt_data, char **a_error_str)
{
    log_it(L_INFO, "Loading Python plugin '%s' from %s", a_manifest->name, a_manifest->path);

    python_packages_t l_packages = s_parse_python_packages(a_manifest->path);

    char *l_venv_path = NULL;
    const char *l_venv_base = NULL;
    if (s_config)
        l_venv_base = dap_config_get_item_str(s_config, "python", "venv_dir");
    if (!l_venv_base)
        l_venv_base = "/opt/cellframe-node/var/cache/python-venv";

    l_venv_path = dap_strdup_printf("%s/%s", l_venv_base, a_manifest->name);

    if (l_packages.count > 0) {
        if (s_setup_venv(a_manifest->name, l_venv_path) == 0) {
            s_install_packages(a_manifest->name, l_venv_path, &l_packages);
            s_activate_venv(l_venv_path);
        }
    }
    s_free_python_packages(&l_packages);

    s_sys_path_append(a_manifest->path);

    PyObject *l_module = PyImport_ImportModule(a_manifest->name);
    if (!l_module) {
        PyErr_Print();
        log_it(L_ERROR, "Failed to import Python module '%s'", a_manifest->name);
        if (a_error_str)
            *a_error_str = dap_strdup_printf("Failed to import Python module '%s'", a_manifest->name);
        DAP_DELETE(l_venv_path);
        return -1;
    }

    PyObject *l_init_func = PyObject_GetAttrString(l_module, "init");
    if (l_init_func && PyCallable_Check(l_init_func)) {
        PyObject *l_result = PyObject_CallNoArgs(l_init_func);
        if (!l_result) {
            PyErr_Print();
            log_it(L_ERROR, "Python plugin '%s' init() raised an exception", a_manifest->name);
            if (a_error_str)
                *a_error_str = dap_strdup_printf("Python plugin '%s' init() failed", a_manifest->name);
            Py_DECREF(l_init_func);
            Py_DECREF(l_module);
            DAP_DELETE(l_venv_path);
            return -2;
        }
        Py_DECREF(l_result);
        Py_DECREF(l_init_func);
        log_it(L_NOTICE, "Python plugin '%s' init() succeeded", a_manifest->name);
    } else {
        PyErr_Clear();
        log_it(L_WARNING, "Python plugin '%s' has no init() function", a_manifest->name);
        Py_XDECREF(l_init_func);
    }

    python_plugin_data_t *l_data = DAP_NEW_Z(python_plugin_data_t);
    if (!l_data) {
        Py_DECREF(l_module);
        if (a_error_str)
            *a_error_str = dap_strdup("Memory allocation error");
        DAP_DELETE(l_venv_path);
        return -3;
    }
    l_data->module = l_module;
    l_data->module_name = dap_strdup(a_manifest->name);
    l_data->venv_path = l_venv_path;
    *a_pvt_data = l_data;

    log_it(L_NOTICE, "Python plugin '%s' loaded", a_manifest->name);
    return 0;
}

/**
 * Unload callback for "python" type plugins.
 * Calls deinit() on the module if available, then decrefs.
 */
static int s_python_plugin_unload(dap_plugin_manifest_t *a_manifest, void *a_pvt_data, char **a_error_str)
{
    (void)a_error_str;
    python_plugin_data_t *l_data = (python_plugin_data_t *)a_pvt_data;
    if (!l_data)
        return 0;

    log_it(L_INFO, "Unloading Python plugin '%s'", a_manifest->name);

    if (l_data->module && Py_IsInitialized()) {
        PyObject *l_deinit_func = PyObject_GetAttrString(l_data->module, "deinit");
        if (l_deinit_func && PyCallable_Check(l_deinit_func)) {
            PyObject *l_result = PyObject_CallNoArgs(l_deinit_func);
            if (!l_result)
                PyErr_Print();
            else
                Py_DECREF(l_result);
            Py_DECREF(l_deinit_func);
        } else {
            PyErr_Clear();
            Py_XDECREF(l_deinit_func);
        }
        Py_DECREF(l_data->module);
    }

    DAP_DELETE(l_data->venv_path);
    DAP_DELETE(l_data->module_name);
    DAP_DELETE(l_data);

    log_it(L_NOTICE, "Python plugin '%s' unloaded", a_manifest->name);
    return 0;
}
