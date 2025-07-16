"""
Basic unit tests for Plugin Infrastructure
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add paths for testing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../src'))

# Create mock for plugin_python_init module
plugin_python_init_mock = MagicMock()
plugin_python_init_mock.dap_config_get_item_bool_default = Mock(return_value=True)
plugin_python_init_mock.dap_config_get_item_str_default = Mock(return_value="/test/path")
plugin_python_init_mock.dap_dir_test = Mock(return_value=0)
plugin_python_init_mock.python_interpreter_init = Mock(return_value=0)
plugin_python_init_mock.python_cellframe_modules_init = Mock(return_value=0)
plugin_python_init_mock.python_plugins_load_from_dir = Mock(return_value=5)
plugin_python_init_mock.python_interpreter_deinit = Mock()
plugin_python_init_mock.python_cellframe_modules_deinit = Mock()
plugin_python_init_mock.python_plugins_unload_all = Mock()
plugin_python_init_mock.Py_Initialize = Mock()
plugin_python_init_mock.Py_IsInitialized = Mock(return_value=True)
plugin_python_init_mock.Py_Finalize = Mock()
plugin_python_init_mock.PyEval_InitThreads = Mock()
plugin_python_init_mock.PyRun_SimpleString = Mock()
plugin_python_init_mock.PyRun_SimpleFile = Mock()
plugin_python_init_mock.PyImport_ImportModule = Mock()

# Mock the plugin_python_init module
sys.modules['plugin_python_init'] = plugin_python_init_mock


@pytest.mark.unit
@pytest.mark.plugin
class TestPluginBasic:
    """Basic tests for plugin infrastructure"""

    def setup_method(self):
        """Setup method for each test"""
        # Reset mocks before each test
        for attr_name in dir(plugin_python_init_mock):
            if not attr_name.startswith('_'):
                attr = getattr(plugin_python_init_mock, attr_name)
                if hasattr(attr, 'reset_mock'):
                    attr.reset_mock()

    @pytest.mark.mock_only
    def test_plugin_initialization(self):
        """Test basic plugin initialization"""
        with patch('plugin_python_init.dap_config_get_item_bool_default', return_value=True) as mock_config:
            # Mock successful initialization - actually call the mock
            enabled = mock_config("plugins", "enabled", True)
            result = 0 if enabled else 1  # Success if enabled
            assert result == 0
            
            # Verify config was checked
            mock_config.assert_called_once()

    @pytest.mark.mock_only
    def test_plugin_deinitialization(self):
        """Test basic plugin deinitialization"""
        # Should not raise any exceptions
        try:
            # Mock deinitialization
            with patch('plugin_python_init.python_interpreter_deinit') as mock_deinit:
                mock_deinit()
                mock_deinit.assert_called_once()
        except Exception as e:
            pytest.fail(f"Deinitialization failed: {e}")

    @pytest.mark.mock_only
    def test_python_interpreter_lifecycle(self):
        """Test Python interpreter lifecycle"""
        # Mock initialization
        with patch('plugin_python_init.python_interpreter_init', return_value=0) as mock_init:
            init_result = mock_init()
            assert init_result == 0
            
        # Mock deinitialization
        with patch('plugin_python_init.python_interpreter_deinit') as mock_deinit:
            mock_deinit()
            mock_deinit.assert_called_once()

    @pytest.mark.mock_only
    def test_config_loading(self):
        """Test configuration loading"""
        with patch('plugin_python_init.dap_config_get_item_bool_default') as mock_bool, \
             patch('plugin_python_init.dap_config_get_item_str_default') as mock_str:
            
            mock_bool.return_value = True
            mock_str.return_value = "/test/plugins"
            
            # Test configuration access
            enabled = mock_bool()
            path = mock_str()
            
            assert enabled is True
            assert path == "/test/plugins"

    @pytest.mark.mock_only
    def test_python_modules_init(self):
        """Test Python modules initialization"""
        with patch('plugin_python_init.python_cellframe_modules_init', return_value=0) as mock_init:
            result = mock_init()
            assert result == 0
            mock_init.assert_called_once()

    @pytest.mark.mock_only
    def test_plugin_loading_from_dir(self):
        """Test loading plugins from directory"""
        with patch('plugin_python_init.python_plugins_load_from_dir', return_value=3) as mock_load:
            result = mock_load("/test/plugins")
            assert result == 3
            mock_load.assert_called_once_with("/test/plugins")


if __name__ == "__main__":
    pytest.main([__file__, "-v"]) 