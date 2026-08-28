"""迁移脚本包：所有版本迁移放在此目录下。

命名约定：
    v001_initial.py      - 初始 Schema
    v002_add_indexes.py  - 添加索引
    v003_xxx.py          - 后续迁移（版本号递增）

每个迁移文件必须定义一个继承 ``Migration`` 的类，文件名与版本号对应。
"""
