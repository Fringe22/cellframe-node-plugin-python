# CellFrame Node Python Plugin

**Модульный Python плагин для CellFrame Node**

## 📋 Описание

Этот плагин предоставляет полную поддержку Python для CellFrame Node, включая:

- **Python SDK**: Высокоуровневый API для работы с blockchain
- **DAP Python**: Низкоуровневые DAP функции
- **Система плагинов**: Загрузка и выполнение Python плагинов
- **Встроенная Python среда**: Автономная Python среда (опционально)

## 🚀 Архитектура

```
cellframe-node-plugin-python/
├── src/                    # Исходный код плагина
│   ├── plugin_main.c      # Основной файл плагина
│   ├── plugin_python_init.c # Инициализация Python
│   └── plugin_python_init.h # Заголовочные файлы
├── python-cellframe/       # Модуль Python CellFrame SDK
├── python-dap/            # Модуль Python DAP
├── CMakeLists.txt         # Конфигурация сборки
└── README.md             # Этот файл
```

## 🛠️ Сборка

### Требования

- CMake 3.10+
- C11 совместимый компилятор
- Python 3.8+ (или встроенная среда)
- CellFrame SDK

### Сборка плагина

```bash
# Из корня cellframe-node
mkdir build && cd build
cmake .. -DSUPPORT_PYTHON_PLUGINS=ON
make cellframe-node-plugin-python
```

### Установка

```bash
# Установка плагина
make install

# Или копирование вручную
cp libcellframe-node-plugin-python.so /opt/cellframe-node/lib/plugins/
```

## ⚙️ Конфигурация

Добавьте в `cellframe-node.cfg`:

```ini
[python]
enabled=true
plugins_path=/opt/cellframe-node/var/lib/plugins
path=/opt/cellframe-node/python
```

## 📚 Использование

### Создание Python плагина

```python
# /opt/cellframe-node/var/lib/plugins/my_plugin.py
import CellFrame

def plugin_init():
    """Инициализация плагина"""
    CellFrame.log_it("INFO", "My Python plugin loaded!")
    return 0

def plugin_deinit():
    """Деинициализация плагина"""
    CellFrame.log_it("INFO", "My Python plugin unloaded!")

# Обязательные функции
__plugin_name__ = "my_plugin"
__plugin_version__ = "1.0.0"
```

### Использование SDK

```python
import CellFrame

# Работа с кошельком
wallet = CellFrame.Wallet("my_wallet")

# Создание транзакции
tx = CellFrame.Transaction.create_transfer(
    wallet=wallet,
    net_name="Backbone",
    to_addr="mJUBpKm...",
    amount=1000
)

# Отправка транзакции
result = tx.submit()
```

## 🔧 Отладка

### Проверка загрузки плагина

```bash
# Проверка логов
tail -f /opt/cellframe-node/var/log/cellframe-node.log | grep python

# Проверка плагина
cellframe-node-cli plugins list
```

### Тестирование Python модулей

```bash
# Тест импорта
python3 -c "import CellFrame; print('CellFrame SDK OK')"
python3 -c "import dap; print('DAP SDK OK')"
```

## 🔍 Устранение неполадок

### Проблема: Плагин не загружается

```bash
# Проверьте права доступа
ls -la /opt/cellframe-node/lib/plugins/
chmod +x libcellframe-node-plugin-python.so

# Проверьте зависимости
ldd libcellframe-node-plugin-python.so
```

### Проблема: Python модуль не найден

```bash
# Проверьте PYTHONPATH
export PYTHONPATH=/opt/cellframe-node/python/lib/python3.10/site-packages:$PYTHONPATH

# Проверьте установку
ls -la /opt/cellframe-node/python/lib/python3.10/site-packages/
```

## 📄 Лицензия

GPL v3 - см. файл LICENSE

## 🤝 Поддержка

- **Issues**: [GitLab Issues](https://gitlab.demlabs.net/cellframe/cellframe-node-plugin-python/-/issues)
- **Docs**: [docs.demlabs.net](https://docs.demlabs.net)
- **Email**: support@demlabs.net

## 🔗 Связанные проекты

- [CellFrame Node](https://gitlab.demlabs.net/cellframe/cellframe-node)
- [CellFrame SDK](https://gitlab.demlabs.net/cellframe/cellframe-sdk)
- [DAP SDK](https://gitlab.demlabs.net/dap/dap-sdk)
