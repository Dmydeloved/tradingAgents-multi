# common_modules 模块开发规范

## 1. 目录结构要求
在 `common_modules` 文件夹下创建**独立模块文件夹**，结构必须如下：
项目根目录/
└── common_modules/
    └── your_module_name/        # 你的自定义模块文件夹
        ├── core.py              # 模块源码（功能实现）
        └── demo.py              # 使用示例（必写）

## 2. 源码文件编写要求
每个模块提供**两种使用方式**：
- 面向对象（类封装）
- 独立函数（function）

### 示例源码（core.py）
```python
# 功能描述
# 作者：
# 日期：

# 方式1：面向对象封装
class 你的类名:
    def __init__(self, config=None):
        self.config = config

    def 功能方法(self, data):
        # 实现逻辑
        return result

# 方式2：函数式封装
def 功能函数(data, config=None):
    # 实现逻辑
    return result

## 3. demo.py编写要求
调用你的功能模块，并解释输入与输出以及功能介绍
