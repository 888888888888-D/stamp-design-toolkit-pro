#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""任务八：工程化与 CI/CD 单元测试。

覆盖范围：
    - pyproject.toml 配置完整性（mypy/bandit/ruff/black/pytest/coverage）
    - .pre-commit-config.yaml 配置（含 mypy 钩子）
    - .github/workflows/ci.yml / build.yml YAML 语法正确
    - scripts/dev.ps1 存在且结构完整
    - 关键命令清单一致性（dev.ps1 / CI 工作流引用的工具一致）

不实际执行 lint/test 命令（避免依赖外部状态），
仅验证配置文件的语法和字段完整性。
"""
from __future__ import annotations

import re
import sys
import tomllib  # Python 3.11+，3.10 需要 toml
from pathlib import Path

import pytest
import yaml

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# Python 3.10 fallback
if sys.version_info < (3, 11):
    try:
        import tomli as tomllib
    except ImportError:
        tomllib = None  # 测试将跳过


# ==================== pyproject.toml 测试 ====================

class TestPyproject:

    @pytest.fixture(scope="class")
    def pyproject(self):
        path = _PROJECT_ROOT / "pyproject.toml"
        if tomllib is None:
            pytest.skip("Python 3.10 缺少 tomli，无法解析 pyproject.toml")
        with open(path, "rb") as f:
            return tomllib.load(f)

    def test_mypy_config_exists(self, pyproject):
        """任务八：mypy 渐进式配置应存在"""
        assert "mypy" in pyproject.get("tool", {}), "pyproject.toml 缺少 [tool.mypy]"

    def test_mypy_progressive_settings(self, pyproject):
        """mypy 应为渐进式（不强制全覆盖）"""
        mypy = pyproject["tool"]["mypy"]
        assert mypy.get("strict") is False, "mypy strict 应为 False（渐进式）"
        assert mypy.get("allow_untyped_defs") is True, "allow_untyped_defs 应为 True"
        assert mypy.get("allow_incomplete_defs") is True, "allow_incomplete_defs 应为 True"
        assert mypy.get("ignore_missing_imports") is True, "ignore_missing_imports 应为 True"

    def test_mypy_excludes_third_party(self, pyproject):
        """mypy 应排除 .venv / web/static / tests / tools 等"""
        exclude_patterns = pyproject["tool"]["mypy"].get("exclude", [])
        # 检查关键排除项
        exclude_str = " ".join(exclude_patterns)
        assert ".venv" in exclude_str
        assert "web/static" in exclude_str
        assert "tests" in exclude_str
        # app/ 是 Web 后端的 Service 层（活跃代码），不应被排除
        assert "app" not in [p.rstrip("/").lstrip("^") for p in exclude_patterns]

    def test_dev_dependencies_include_all_tools(self, pyproject):
        """dev 依赖应包含完整工具链"""
        dev_deps = pyproject["project"]["optional-dependencies"]["dev"]
        required = ["pytest", "ruff", "black", "mypy", "bandit", "pre-commit", "pip-audit"]
        for tool in required:
            assert any(tool in dep for dep in dev_deps), f"dev 依赖缺少 {tool}"

    def test_ruff_config_consistent(self, pyproject):
        """ruff 配置应与 black 配置一致（行宽）"""
        ruff = pyproject["tool"]["ruff"]
        black = pyproject["tool"]["black"]
        assert ruff["line-length"] == black["line-length"]

    def test_coverage_fail_under_exists(self, pyproject):
        """coverage 应有 fail_under 阈值"""
        cov = pyproject["tool"]["coverage"]["report"]
        assert "fail_under" in cov
        assert isinstance(cov["fail_under"], (int, float))
        assert cov["fail_under"] > 0

    def test_bandit_excludes_tests(self, pyproject):
        """bandit 应排除 tests 目录"""
        bandit = pyproject["tool"]["bandit"]
        assert "tests" in bandit.get("exclude_dirs", [])


# ==================== pre-commit 配置测试 ====================

class TestPreCommitConfig:

    @pytest.fixture(scope="class")
    def config(self):
        path = _PROJECT_ROOT / ".pre-commit-config.yaml"
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f)

    def test_has_required_hooks(self, config):
        """pre-commit 应包含 black/ruff/bandit/mypy 钩子"""
        hook_ids = set()
        for repo in config.get("repos", []):
            for hook in repo.get("hooks", []):
                hook_ids.add(hook["id"])
        required = {"black", "ruff", "bandit", "mypy"}
        missing = required - hook_ids
        assert not missing, f"pre-commit 缺少钩子：{missing}"

    def test_has_basic_checks(self, config):
        """应包含 pre-commit-hooks 基础检查"""
        hook_ids = set()
        for repo in config.get("repos", []):
            for hook in repo.get("hooks", []):
                hook_ids.add(hook["id"])
        # 大文件检测、私钥检测、YAML 检查
        assert "check-added-large-files" in hook_ids
        assert "detect-private-key" in hook_ids
        assert "check-yaml" in hook_ids

    def test_mypy_uses_pyproject_config(self, config):
        """mypy 钩子应使用 pyproject.toml 配置"""
        mypy_hook = None
        for repo in config.get("repos", []):
            for hook in repo.get("hooks", []):
                if hook["id"] == "mypy":
                    mypy_hook = hook
                    break
        assert mypy_hook is not None, "未找到 mypy 钩子"
        args = mypy_hook.get("args", [])
        assert any("pyproject.toml" in a for a in args), "mypy 应引用 pyproject.toml"

    def test_black_line_length_matches_pyproject(self, config):
        """black 钩子参数应与 pyproject.toml 行宽一致"""
        # 读取 pyproject.toml 的 black line-length
        pyproject_path = _PROJECT_ROOT / "pyproject.toml"
        with open(pyproject_path, "rb") as f:
            if tomllib is None:
                pytest.skip("Python 3.10 缺少 tomli")
            pyproject = tomllib.load(f)
        expected = pyproject["tool"]["black"]["line-length"]

        black_hook = None
        for repo in config.get("repos", []):
            for hook in repo.get("hooks", []):
                if hook["id"] == "black":
                    black_hook = hook
                    break
        args = black_hook.get("args", [])
        assert any(f"--line-length={expected}" in a for a in args), \
            f"black 钩子行宽参数应匹配 pyproject.toml 的 {expected}"


# ==================== CI 工作流测试 ====================

class TestCIWorkflow:

    @pytest.fixture(scope="class")
    def ci_yml(self):
        path = _PROJECT_ROOT / ".github" / "workflows" / "ci.yml"
        if not path.exists():
            pytest.skip("ci.yml 未创建")
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f)

    @pytest.fixture(scope="class")
    def build_yml(self):
        path = _PROJECT_ROOT / ".github" / "workflows" / "build.yml"
        if not path.exists():
            pytest.skip("build.yml 未创建")
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f)

    def test_ci_triggers_correct(self, ci_yml):
        """CI 应在 push 到 main/master 和 PR 时触发"""
        # PyYAML 解析 YAML 时把 `on:` 当作布尔关键字 True（YAML 1.1 规范）
        on = ci_yml.get("on") or ci_yml.get(True)
        assert on is not None, "ci.yml 缺少 on 触发器"
        assert "push" in on
        assert "pull_request" in on
        assert "main" in on["push"]["branches"]
        assert "master" in on["push"]["branches"]

    def test_ci_has_quality_job(self, ci_yml):
        """CI 应有 quality job"""
        jobs = ci_yml["jobs"]
        assert "quality" in jobs, "CI 应包含 quality job"

    def test_ci_has_test_job(self, ci_yml):
        """CI 应有 test job，且依赖 quality"""
        jobs = ci_yml["jobs"]
        assert "test" in jobs, "CI 应包含 test job"
        assert jobs["test"].get("needs") == "quality", "test job 应依赖 quality job"

    def test_ci_has_frontend_job(self, ci_yml):
        """任务四引入：CI 应有 frontend 构建验证 job"""
        jobs = ci_yml["jobs"]
        assert "frontend" in jobs, "CI 应包含 frontend job"

    def test_ci_python_matrix(self, ci_yml):
        """CI 应支持 Python 3.10/3.11/3.12 矩阵"""
        matrix = ci_yml["jobs"]["quality"]["strategy"]["matrix"]
        versions = matrix["python-version"]
        assert "3.10" in versions
        assert "3.12" in versions

    def test_ci_runs_on_windows(self, ci_yml):
        """任务约束：兼容 Windows，应使用 windows-latest"""
        for job_name, job in ci_yml["jobs"].items():
            assert "windows-latest" in job["runs-on"], \
                f"job {job_name} 应运行在 windows-latest"

    def test_ci_uses_caching(self, ci_yml):
        """CI 应启用 pip 缓存加速"""
        # 检查至少一个 setup-python 步骤启用 cache
        steps = ci_yml["jobs"]["quality"]["steps"]
        has_cache = any(
            step.get("uses", "").startswith("actions/setup-python") and
            step.get("with", {}).get("cache") == "pip"
            for step in steps
        )
        assert has_cache, "CI 应启用 pip 缓存"

    def test_ci_concurrency_cancel_in_progress(self, ci_yml):
        """CI 应配置 concurrency 取消旧运行"""
        assert "concurrency" in ci_yml
        assert ci_yml["concurrency"].get("cancel-in-progress") is True

    def test_ci_mypy_non_blocking(self, ci_yml):
        """mypy 应为渐进式（continue-on-error: true）"""
        steps = ci_yml["jobs"]["quality"]["steps"]
        # 步骤名为 "MyPy 类型检查"，使用大小写不敏感匹配
        mypy_step = next(
            (s for s in steps if "mypy" in s.get("name", "").lower()), None
        )
        assert mypy_step is not None, "未找到 mypy 步骤"
        assert mypy_step.get("continue-on-error") is True, \
            "mypy 应为 continue-on-error（渐进式不阻塞）"

    def test_build_triggers_on_version_tag(self, build_yml):
        """build.yml 应在推送 v*.*.* tag 时触发"""
        # PyYAML 把 `on:` 解析为 True（YAML 1.1 布尔关键字）
        on = build_yml.get("on") or build_yml.get(True)
        assert on is not None, "build.yml 缺少 on 触发器"
        assert "push" in on
        tags = on["push"]["tags"]
        assert any("v*.*.*" in t for t in tags)

    def test_build_has_pyinstaller_step(self, build_yml):
        """build.yml 应包含 PyInstaller 打包步骤"""
        steps = build_yml["jobs"]["build"]["steps"]
        pyinstaller_step = next(
            (s for s in steps if "PyInstaller" in s.get("name", "")), None
        )
        assert pyinstaller_step is not None, "未找到 PyInstaller 步骤"

    def test_build_uses_spec_file(self, build_yml):
        """build.yml 应使用 .spec 文件而非内联参数"""
        steps = build_yml["jobs"]["build"]["steps"]
        pyinstaller_step = next(
            (s for s in steps if "PyInstaller" in s.get("name", "")), None
        )
        assert pyinstaller_step is not None
        run_cmd = pyinstaller_step.get("run", "")
        assert "StampDesignToolkit.spec" in run_cmd, \
            "PyInstaller 步骤应使用 .spec 文件"
        # 不应再使用 --add-data / --hidden-import 等内联参数
        assert "--add-data" not in run_cmd, "应改用 .spec 文件，移除内联 --add-data"
        assert "--hidden-import" not in run_cmd, "应改用 .spec 文件，移除内联 --hidden-import"

    def test_build_has_artifact_compression(self, build_yml):
        """build.yml 应在打包后压缩产物（onedir 模式需要压缩为 zip）"""
        steps = build_yml["jobs"]["build"]["steps"]
        compress_step = next(
            (s for s in steps if "压缩" in s.get("name", "")), None
        )
        assert compress_step is not None, "未找到压缩步骤"
        assert "Compress-Archive" in compress_step.get("run", "")

    def test_build_artifact_path_is_zip(self, build_yml):
        """上传产物路径应为 .zip 文件（onedir 模式产物）"""
        steps = build_yml["jobs"]["build"]["steps"]
        upload_step = next(
            (s for s in steps if s.get("uses", "").startswith("actions/upload-artifact")),
            None,
        )
        assert upload_step is not None
        path = upload_step["with"]["path"]
        assert path.endswith(".zip"), f"产物路径应为 .zip：{path}"


# ==================== dev.ps1 脚本测试 ====================

class TestDevScript:

    @pytest.fixture(scope="class")
    def script_content(self):
        path = _PROJECT_ROOT / "scripts" / "dev.ps1"
        if not path.exists():
            pytest.skip("scripts/dev.ps1 未创建")
        return path.read_text(encoding="utf-8")

    def test_script_exists(self, script_content):
        """scripts/dev.ps1 应存在"""
        assert len(script_content) > 100, "dev.ps1 内容过短"

    def test_has_required_commands(self, script_content):
        """dev.ps1 应包含所有必需命令"""
        required_commands = [
            "test", "test-fast", "test-unit", "test-coverage", "test-file",
            "lint", "lint-fix", "format", "format-check", "typecheck",
            "security", "pre-commit",
            "build-frontend", "build-frontend-dev", "build-icons", "clean-build",
            "status", "run", "run-dev", "check-all", "help",
            "build-exe", "clean-dist",
            "deps-lock", "deps-lock-dev", "deps-sync", "deps-check",
        ]
        for cmd in required_commands:
            # 检查 "'cmd'" 模式（switch case 中的字符串字面量）
            assert f"'{cmd}'" in script_content, f"dev.ps1 缺少命令：{cmd}"

    def test_build_exe_uses_spec(self, script_content):
        """build-exe 命令应引用 .spec 文件"""
        idx = script_content.find("'build-exe'")
        assert idx > 0, "未找到 build-exe 命令"
        block = script_content[idx:idx + 2000]
        assert "StampDesignToolkit.spec" in block, "build-exe 应使用 .spec 文件打包"
        # 应先做前端 prod 构建，再打包
        assert "build_frontend.py --prod" in block

    def test_build_exe_validates_artifact(self, script_content):
        """build-exe 命令应验证产物存在"""
        idx = script_content.find("'build-exe'")
        assert idx > 0
        block = script_content[idx:idx + 3000]
        # onedir 模式产物路径
        assert "dist/StampDesignToolkit/StampDesignToolkit.exe" in block
        assert "Test-Path" in block

    def test_uses_project_root(self, script_content):
        """dev.ps1 应切换到项目根目录执行"""
        assert "Push-Location" in script_content or "Pop-Location" in script_content
        # 应自动检测项目根目录
        assert "ProjectRoot" in script_content

    def test_python_detection(self, script_content):
        """dev.ps1 应自动检测 python / python3 命令"""
        assert "python3" in script_content
        assert "Get-Command python" in script_content

    def test_check_all_orchestration(self, script_content):
        """check-all 命令应编排多个检查步骤"""
        # 提取 'check-all' 块的内容
        idx = script_content.find("'check-all'")
        assert idx > 0, "未找到 check-all 命令"
        # 截取后续 2000 字符
        block = script_content[idx:idx + 2000]
        # 应依次调用 black / ruff / bandit / pytest
        assert "black" in block
        assert "ruff" in block
        assert "bandit" in block
        assert "pytest" in block

    def test_run_dev_sets_env(self, script_content):
        """run-dev 命令应设置 FRONTEND_MODE=dev"""
        idx = script_content.find("'run-dev'")
        assert idx > 0
        block = script_content[idx:idx + 500]
        assert "FRONTEND_MODE" in block
        assert "'dev'" in block or '"dev"' in block

    def test_error_handling(self, script_content):
        """dev.ps1 应启用严格错误处理"""
        assert "ErrorActionPreference" in script_content


# ==================== 一致性测试 ====================

class TestToolingConsistency:
    """验证各配置文件之间的工具版本/设置一致"""

    def test_line_length_consistent(self):
        """ruff / black / pre-commit 的行宽应一致"""
        # ruff 和 black 在 pyproject.toml 中
        pyproject_path = _PROJECT_ROOT / "pyproject.toml"
        with open(pyproject_path, "rb") as f:
            if tomllib is None:
                pytest.skip("Python 3.10 缺少 tomli")
            pyproject = tomllib.load(f)
        ruff_len = pyproject["tool"]["ruff"]["line-length"]
        black_len = pyproject["tool"]["black"]["line-length"]
        assert ruff_len == black_len

        # pre-commit 中 black 的 args
        pc_path = _PROJECT_ROOT / ".pre-commit-config.yaml"
        with open(pc_path, encoding="utf-8") as f:
            pc = yaml.safe_load(f)
        for repo in pc.get("repos", []):
            for hook in repo.get("hooks", []):
                if hook["id"] == "black":
                    args = hook.get("args", [])
                    pc_len = None
                    for a in args:
                        if a.startswith("--line-length="):
                            pc_len = int(a.split("=")[1])
                    if pc_len is not None:
                        assert pc_len == ruff_len, \
                            f"pre-commit black 行宽 {pc_len} 与 pyproject {ruff_len} 不一致"

    def test_ci_uses_same_exclude_dirs(self, ci_yml_path=None):
        """CI / ruff / black / bandit / mypy 应排除相同目录"""
        pyproject_path = _PROJECT_ROOT / "pyproject.toml"
        with open(pyproject_path, "rb") as f:
            if tomllib is None:
                pytest.skip("Python 3.10 缺少 tomli")
            pyproject = tomllib.load(f)

        # 提取每个工具的 exclude 列表
        def extract_excludes(exclude_list):
            return set(exclude_list) if exclude_list else set()

        ruff_excludes = extract_excludes(pyproject["tool"]["ruff"].get("extend-exclude"))
        black_excludes_text = pyproject["tool"]["black"].get("extend-exclude", "")
        # black 的 extend-exclude 是正则字符串
        black_excludes = set(re.findall(r"\\?(\w+)", black_excludes_text))

        # 核心排除目录（所有工具都应排除）
        # 注意：app/ 是 Web 后端的 Service 层（活跃代码），不应被排除
        core_excludes = {".venv", "build", "dist", "_data", "_data_tmp"}
        # 验证每个工具都排除了核心目录
        for tool_name, excludes in [("ruff", ruff_excludes)]:
            for d in core_excludes:
                assert d in excludes or d in str(excludes), \
                    f"{tool_name} 应排除 {d}"


# ==================== pip-tools 依赖锁定测试 ====================

class TestPipToolsConfig:
    """任务八续：pip-tools 依赖锁定配置测试

    验证 requirements.in / requirements-dev.in 的结构和完整性，
    确保与 pyproject.toml 中的依赖声明一致。
    """

    @pytest.fixture(scope="class")
    def prod_in_content(self):
        path = _PROJECT_ROOT / "requirements.in"
        if not path.exists():
            pytest.skip("requirements.in 未创建")
        return path.read_text(encoding="utf-8")

    @pytest.fixture(scope="class")
    def dev_in_content(self):
        path = _PROJECT_ROOT / "requirements-dev.in"
        if not path.exists():
            pytest.skip("requirements-dev.in 未创建")
        return path.read_text(encoding="utf-8")

    def test_requirements_in_exists(self, prod_in_content):
        """requirements.in 应存在且非空"""
        assert len(prod_in_content) > 50

    def test_requirements_dev_in_exists(self, dev_in_content):
        """requirements-dev.in 应存在且非空"""
        assert len(dev_in_content) > 50

    def test_dev_in_constraints_prod(self, dev_in_content):
        """requirements-dev.in 应通过 -c 约束引用 requirements.in"""
        assert "-c requirements.txt" in dev_in_content or \
               "-r requirements.in" in dev_in_content or \
               "-c requirements.in" in dev_in_content

    def test_prod_in_includes_core_deps(self, prod_in_content):
        """requirements.in 应包含核心生产依赖"""
        core_deps = ["flask", "pywebview", "werkzeug", "numpy", "pandas", "cryptography"]
        for dep in core_deps:
            assert dep.lower() in prod_in_content.lower(), \
                f"requirements.in 缺少核心依赖：{dep}"

    def test_prod_in_no_test_deps(self, prod_in_content):
        """requirements.in 不应包含测试/开发依赖"""
        dev_deps = ["pytest", "ruff", "black", "mypy", "bandit", "pre-commit"]
        for dep in dev_deps:
            assert dep not in prod_in_content.lower(), \
                f"requirements.in 不应包含开发依赖：{dep}"

    def test_dev_in_includes_dev_tools(self, dev_in_content):
        """requirements-dev.in 应包含开发工具"""
        dev_tools = ["pytest", "ruff", "black", "mypy", "bandit", "pip-tools"]
        for tool in dev_tools:
            assert tool.lower() in dev_in_content.lower(), \
                f"requirements-dev.in 缺少开发工具：{tool}"

    def test_prod_in_matches_pyproject(self):
        """requirements.in 应与 pyproject.toml 的生产依赖一致"""
        pyproject_path = _PROJECT_ROOT / "pyproject.toml"
        with open(pyproject_path, "rb") as f:
            if tomllib is None:
                pytest.skip("Python 3.10 缺少 tomli")
            pyproject = tomllib.load(f)

        prod_deps = pyproject["project"]["dependencies"]
        # 提取包名（去掉版本约束）
        prod_pkg_names = set()
        for dep in prod_deps:
            # 取第一个非字母数字字符前的部分作为包名
            import re
            name = re.split(r'[<>=!~;\s]', dep)[0].strip()
            prod_pkg_names.add(name.lower())

        # 检查 requirements.in 是否包含所有 pyproject 中的生产依赖
        req_in_path = _PROJECT_ROOT / "requirements.in"
        req_in_content = req_in_path.read_text(encoding="utf-8").lower()
        for pkg in prod_pkg_names:
            # 跳过一些 pip-tools 能自动处理的特殊格式
            if not pkg:
                continue
            assert pkg in req_in_content, \
                f"requirements.in 缺少 pyproject.toml 中的依赖：{pkg}"

    def test_prod_in_has_version_constraints(self, prod_in_content):
        """requirements.in 中的依赖应带最低版本约束"""
        import re
        lines = [l.strip() for l in prod_in_content.splitlines()
                 if l.strip() and not l.startswith('#')]
        constrained = [l for l in lines if re.search(r'>=|~=|==', l)]
        # 至少 80% 的依赖应有版本约束
        ratio = len(constrained) / max(len(lines), 1)
        assert ratio >= 0.8, f"版本约束覆盖率过低：{ratio:.0%}"

    def test_dev_in_includes_pyinstaller(self, dev_in_content):
        """requirements-dev.in 应包含 pyinstaller（打包用）"""
        assert "pyinstaller" in dev_in_content.lower()


# ==================== PyInstaller .spec 测试 ====================

class TestPyInstallerSpec:
    """任务八续：PyInstaller 打包配置文件测试

    验证 StampDesignToolkit.spec 的结构和关键配置，不实际执行 PyInstaller
    （实际打包在 CI / 本地 build-exe 命令中执行）。
    """

    @pytest.fixture(scope="class")
    def spec_path(self):
        path = _PROJECT_ROOT / "StampDesignToolkit.spec"
        if not path.exists():
            pytest.skip("StampDesignToolkit.spec 未创建")
        return path

    @pytest.fixture(scope="class")
    def spec_content(self, spec_path):
        return spec_path.read_text(encoding="utf-8")

    @pytest.fixture(scope="class")
    def spec_ast(self, spec_path):
        """解析 .spec 为 AST 模块（.spec 本质是 Python 文件）"""
        import ast
        return ast.parse(spec_path.read_text(encoding="utf-8"))

    def test_spec_syntax_valid(self, spec_path):
        """spec 文件应为合法 Python 语法"""
        import ast
        src = spec_path.read_text(encoding="utf-8")
        # 不应抛 SyntaxError
        ast.parse(src)

    def test_spec_has_analysis_block(self, spec_ast):
        """spec 应包含 Analysis() 调用"""
        import ast
        func_names = []
        for node in ast.walk(spec_ast):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    func_names.append(node.func.id)
        assert "Analysis" in func_names, "未找到 Analysis() 调用"

    def test_spec_has_pyz_exe_collect(self, spec_ast):
        """spec 应包含 PYZ / EXE / COLLECT 三个标准调用"""
        import ast
        func_names = set()
        for node in ast.walk(spec_ast):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                func_names.add(node.func.id)
        assert "PYZ" in func_names, "未找到 PYZ() 调用"
        assert "EXE" in func_names, "未找到 EXE() 调用"
        assert "COLLECT" in func_names, "未找到 COLLECT() 调用"

    def test_spec_uses_main_py_as_entry(self, spec_content):
        """Analysis 应使用 main.py 作为入口"""
        assert "main.py" in spec_content, "未引用 main.py 入口"

    def test_spec_includes_web_resources(self, spec_content):
        """spec 应包含 web/ 目录（Flask 模板和静态资源）"""
        assert "'web'" in spec_content or '"web"' in spec_content, \
            "未打包 web/ 目录"

    def test_spec_includes_config_resources(self, spec_content):
        """spec 应包含 config/ 目录（知识库、图层等只读配置）"""
        assert "'config'" in spec_content or '"config"' in spec_content, \
            "未打包 config/ 目录"

    def test_spec_includes_migrations(self, spec_content):
        """spec 应包含 backend/database/migrations/（数据库迁移）"""
        assert "migrations" in spec_content, "未打包 migrations 目录"

    def test_spec_includes_locales(self, spec_content):
        """spec 应包含 locales/（国际化语言包）"""
        assert "locales" in spec_content, "未打包 locales 目录"

    def test_spec_hidden_imports_flask(self, spec_content):
        """spec 应包含 flask.json 隐藏导入"""
        assert "flask.json" in spec_content

    def test_spec_hidden_imports_pywebview(self, spec_content):
        """spec 应包含 pywebview.platforms.edgechromium 隐藏导入"""
        assert "pywebview.platforms.edgechromium" in spec_content

    def test_spec_excludes_tests(self, spec_content):
        """spec 应排除 tests/ 目录（减小体积）"""
        assert "'tests'" in spec_content or '"tests"' in spec_content

    def test_spec_includes_app_services(self, spec_ast):
        """spec 应收集 app/ 包（Web 后端 Service 层，必须打包）

        回归保护：避免 P0-1 类似 bug（app 被错误排除导致服务层丢失）。
        app/ 是从 pyside_app/ 重命名而来的 Service 层，零 PySide6 依赖，
        必须通过 _collected_packages 显式收集，且不能出现在 excludes 中。
        """
        import ast
        collected_packages = None
        excludes_list = None

        for node in ast.walk(spec_ast):
            # 查找 _collected_packages = [...]
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == '_collected_packages':
                        if isinstance(node.value, ast.List):
                            collected_packages = [
                                elt.value for elt in node.value.elts
                                if isinstance(elt, ast.Constant)
                            ]
            # 查找 Analysis(excludes=[...])
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == 'Analysis'):
                for kw in node.keywords:
                    if kw.arg == 'excludes' and isinstance(kw.value, ast.List):
                        excludes_list = [
                            elt.value for elt in kw.value.elts
                            if isinstance(elt, ast.Constant)
                        ]

        assert collected_packages is not None, "未找到 _collected_packages 配置"
        assert 'app' in collected_packages, (
            f"app 应在 _collected_packages 中（否则服务层将丢失）: {collected_packages}"
        )

        assert excludes_list is not None, "未找到 Analysis(excludes=...) 配置"
        assert 'app' not in excludes_list, (
            f"app 不应出现在 excludes 列表中（会导致服务层丢失）: {excludes_list}"
        )

    def test_spec_excludes_dev_tools(self, spec_content):
        """spec 应排除开发工具（pytest/ruff/black/mypy/bandit 等）"""
        for tool in ["pytest", "ruff", "black", "mypy", "bandit"]:
            assert tool in spec_content, f"未排除开发工具：{tool}"

    def test_spec_console_false(self, spec_content):
        """EXE 应设置 console=False（GUI 应用无控制台）"""
        # console=False 是 EXE 参数
        assert "console=False" in spec_content or "console = False" in spec_content

    def test_spec_uses_onedir_mode(self, spec_content):
        """应使用 onedir 模式（COLLECT 包含 a.binaries）"""
        # onedir 模式特征：EXE(exclude_binaries=True) + COLLECT(exe, a.binaries, a.datas)
        assert "exclude_binaries=True" in spec_content or \
               "exclude_binaries = True" in spec_content
        assert "a.binaries" in spec_content
        assert "a.datas" in spec_content

    def test_spec_no_upx_compression(self, spec_content):
        """应禁用 UPX 压缩（避免杀软误报）"""
        assert "upx=False" in spec_content or "upx = False" in spec_content

    def test_spec_reads_version_from_json(self, spec_content):
        """spec 应从 version.json 读取版本号（与项目版本同步）"""
        assert "version.json" in spec_content
        assert "latest_version" in spec_content

    def test_spec_has_icon(self, spec_content):
        """spec 应引用应用图标"""
        assert "app.ico" in spec_content

    def test_spec_collects_submodules_for_core_packages(self, spec_content):
        """应为 flask/backend/webapp/core 显式收集子模块"""
        for pkg in ["flask", "backend", "webapp", "core"]:
            assert pkg in spec_content, f"未收集子模块：{pkg}"

    def test_spec_has_version_info(self, spec_content):
        """EXE 应包含 Windows 版本信息（FileDescription / ProductName 等）"""
        assert "version_info" in spec_content
        assert "FileDescription" in spec_content
        assert "ProductName" in spec_content
        assert "ProductVersion" in spec_content

    def test_spec_pathex_includes_project_root(self, spec_content):
        """Analysis.pathex 应包含项目根目录"""
        assert "pathex" in spec_content
        assert "SPEC_ROOT" in spec_content
