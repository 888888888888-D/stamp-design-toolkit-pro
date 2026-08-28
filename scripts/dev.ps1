﻿# ============================================================
# 任务八：开发常用命令封装脚本
# ------------------------------------------------------------
# 用法：
#   .\scripts\dev.ps1 <command> [args...]
#
# 常用命令：
#   test              运行全部测试
#   test-fast         快速测试（排除 slow 标记）
#   test-unit         仅单元测试
#   test-coverage     测试 + 覆盖率报告
#   test-file <path>  测试指定文件
#
#   lint              Ruff 代码规范检查
#   lint-fix          Ruff 自动修复
#   format            Black 格式化
#   format-check      Black 检查（不修改）
#   typecheck         Mypy 类型检查（渐进式）
#
#   security          Bandit 安全扫描 + pip-audit 漏洞扫描
#   pre-commit        运行所有 pre-commit 钩子
#
#   build-frontend    前端 prod 构建（生成 bundle + 压缩）
#   build-frontend-dev前端 dev 构建（仅生成指纹 manifest）
#   build-icons       重建 Lucide 图标子集
#   clean-build       清理前端构建产物
#
#   build-exe         PyInstaller 打包（使用 StampDesignToolkit.spec）
#   clean-dist        清理 PyInstaller 产物（dist/ build/）
#
#   deps-lock         锁定依赖版本（pip-compile 生成 requirements.txt）
#   deps-lock-dev      锁定开发依赖（生成 requirements-dev.txt）
#   deps-sync         同步本地环境到锁定版本
#   deps-check        检查依赖漏洞（pip-audit）
#
#   run               启动应用（prod 模式）
#   run-dev           启动应用（dev 模式，FRONTEND_MODE=dev）
#   status            查看前端构建状态
#
#   help              显示本帮助
# ============================================================

param(
    [Parameter(Position = 0)]
    [string]$Command = 'help',

    [Parameter(Position = 1, ValueFromRemainingArguments = $true)]
    [string[]]$CommandArgs
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot

# 切换到项目根目录
Push-Location $ProjectRoot
try {
    function Write-Section($msg) { Write-Host "`n>>> $msg" -ForegroundColor Cyan }
    function Write-OK($msg) { Write-Host "    OK $msg" -ForegroundColor Green }
    function Write-Err($msg) { Write-Host "    ERR $msg" -ForegroundColor Red }

    # 检测 Python 命令
    if (Get-Command python -ErrorAction SilentlyContinue) {
        $Python = 'python'
    } elseif (Get-Command python3 -ErrorAction SilentlyContinue) {
        $Python = 'python3'
    } else {
        Write-Err '未找到 Python 可执行文件，请先安装 Python 3.10+'
        exit 1
    }

    switch ($Command.ToLower()) {
        # ===== 测试 =====
        'test' {
            Write-Section '运行全部测试'
            & $Python -m pytest tests/ $CommandArgs
        }
        'test-fast' {
            Write-Section '快速测试（排除 slow 标记）'
            & $Python -m pytest tests/ -m 'not slow' $CommandArgs
        }
        'test-unit' {
            Write-Section '仅运行单元测试'
            & $Python -m pytest tests/unit/ $CommandArgs
        }
        'test-coverage' {
            Write-Section '测试 + 覆盖率报告'
            & $Python -m pytest tests/ --cov --cov-report=term --cov-report=html $CommandArgs
            Write-OK 'HTML 覆盖率报告：htmlcov/index.html'
        }
        'test-file' {
            if ($CommandArgs.Count -lt 1) {
                Write-Err '用法：test-file {path/to/test_xxx.py}'
                exit 1
            }
            Write-Section "测试文件：$($CommandArgs[0])"
            & $Python -m pytest $CommandArgs[0] -v
        }

        # ===== 代码质量 =====
        'lint' {
            Write-Section 'Ruff 代码规范检查'
            & $Python -m ruff check core backend webapp config app tests $CommandArgs
        }
        'lint-fix' {
            Write-Section 'Ruff 自动修复'
            & $Python -m ruff check --fix core backend webapp config app tests $CommandArgs
        }
        'format' {
            Write-Section 'Black 格式化'
            & $Python -m black --line-length=120 core backend webapp config app tests $CommandArgs
        }
        'format-check' {
            Write-Section 'Black 格式检查（不修改）'
            & $Python -m black --check --line-length=120 core backend webapp config app tests $CommandArgs
        }
        'typecheck' {
            Write-Section 'Mypy 类型检查（渐进式）'
            & $Python -m mypy --config-file=pyproject.toml core webapp $CommandArgs
            Write-Host '    （渐进式检查，警告不阻塞）' -ForegroundColor Yellow
        }

        # ===== 安全 =====
        'security' {
            Write-Section 'Bandit 安全扫描'
            & $Python -m bandit -c pyproject.toml -r core backend webapp
            Write-Section 'pip-audit 依赖漏洞扫描'
            & $Python -m pip_audit --strict
        }
        'pre-commit' {
            Write-Section '运行所有 pre-commit 钩子'
            if (-not (Get-Command pre-commit -ErrorAction SilentlyContinue)) {
                Write-Err '未安装 pre-commit，请运行：pip install pre-commit'
                exit 1
            }
            pre-commit run --all-files $CommandArgs
        }

        # ===== 前端构建 =====
        'build-frontend' {
            Write-Section '前端 prod 构建（生成 bundle + 压缩）'
            & $Python tools/build_frontend.py --prod
        }
        'build-frontend-dev' {
            Write-Section '前端 dev 构建（仅生成指纹 manifest）'
            & $Python tools/build_frontend.py
        }
        'build-icons' {
            Write-Section '重建 Lucide 图标子集'
            & $Python tools/build_lucide_subset.py $CommandArgs
        }
        'clean-build' {
            Write-Section '清理前端构建产物'
            & $Python tools/build_frontend.py --clean
        }
        'status' {
            Write-Section '前端构建状态'
            & $Python tools/build_frontend.py --status
        }

        # ===== 桌面应用打包 =====
        'build-exe' {
            Write-Section 'PyInstaller 打包（使用 StampDesignToolkit.spec）'
            if (-not (Get-Command pyinstaller -ErrorAction SilentlyContinue)) {
                Write-Err '未安装 PyInstaller，请运行：pip install pyinstaller>=6.0.0'
                exit 1
            }
            # 先确保前端已 prod 构建（否则打包的静态资源是开发态）
            Write-Host '    [步骤 1/3] 前端 prod 构建...' -ForegroundColor Gray
            & $Python tools/build_frontend.py --prod
            if ($LASTEXITCODE -ne 0) { Write-Err '前端构建失败'; exit 1 }
            # 执行打包
            Write-Host '    [步骤 2/3] PyInstaller 打包...' -ForegroundColor Gray
            pyinstaller --noconfirm --clean StampDesignToolkit.spec
            if ($LASTEXITCODE -ne 0) { Write-Err '打包失败'; exit 1 }
            # 验证产物
            Write-Host '    [步骤 3/3] 验证产物...' -ForegroundColor Gray
            $exePath = 'dist/StampDesignToolkit/StampDesignToolkit.exe'
            if (Test-Path $exePath) {
                $size = (Get-Item $exePath).Length / 1MB
                Write-OK "打包成功：$exePath ({0:N1} MB)" -f $size
            } else {
                Write-Err "未找到产物：$exePath"
                exit 1
            }
        }
        'clean-dist' {
            Write-Section '清理 PyInstaller 产物（dist/ build/）'
            if (Test-Path 'dist') { Remove-Item -Recurse -Force 'dist'; Write-OK '已删除 dist/' }
            if (Test-Path 'build') { Remove-Item -Recurse -Force 'build'; Write-OK '已删除 build/' }
        }

        # ===== 依赖管理（pip-tools）=====
        'deps-lock' {
            Write-Section '锁定生产依赖（pip-compile requirements.in）'
            if (-not (Get-Command pip-compile -ErrorAction SilentlyContinue)) {
                Write-Err '未安装 pip-tools，请运行：pip install pip-tools>=7.0.0'
                exit 1
            }
            pip-compile --upgrade --generate-hashes requirements.in
            if ($LASTEXITCODE -ne 0) { Write-Err '依赖锁定失败'; exit 1 }
            Write-OK '已生成 requirements.txt'
        }
        'deps-lock-dev' {
            Write-Section '锁定开发依赖（pip-compile requirements-dev.in）'
            if (-not (Get-Command pip-compile -ErrorAction SilentlyContinue)) {
                Write-Err '未安装 pip-tools，请运行：pip install pip-tools>=7.0.0'
                exit 1
            }
            pip-compile --upgrade --generate-hashes requirements-dev.in
            if ($LASTEXITCODE -ne 0) { Write-Err '依赖锁定失败'; exit 1 }
            Write-OK '已生成 requirements-dev.txt'
        }
        'deps-sync' {
            Write-Section '同步本地环境到锁定版本（pip-sync）'
            if (-not (Get-Command pip-sync -ErrorAction SilentlyContinue)) {
                Write-Err '未安装 pip-tools，请运行：pip install pip-tools>=7.0.0'
                exit 1
            }
            pip-sync requirements-dev.txt
            if ($LASTEXITCODE -ne 0) { Write-Err '同步失败'; exit 1 }
            Write-OK '环境已同步到锁定版本'
        }
        'deps-check' {
            Write-Section '依赖漏洞扫描（pip-audit）'
            & $Python -m pip_audit --strict
        }

        # ===== 运行应用 =====
        'run' {
            Write-Section '启动应用（prod 模式）'
            $env:FRONTEND_MODE = 'prod'
            & $Python main.py $CommandArgs
        }
        'run-dev' {
            Write-Section '启动应用（dev 模式）'
            $env:FRONTEND_MODE = 'dev'
            & $Python main.py $CommandArgs
        }

        # ===== 一键流程 =====
        'check-all' {
            Write-Section '【一键流程】格式检查 + Lint + 安全 + 测试'
            & $Python -m black --check --line-length=120 core backend webapp config app tests
            if ($LASTEXITCODE -ne 0) { Write-Err 'Black 格式检查失败'; exit 1 }
            & $Python -m ruff check core backend webapp config app tests
            if ($LASTEXITCODE -ne 0) { Write-Err 'Ruff 检查失败'; exit 1 }
            & $Python -m bandit -c pyproject.toml -r core backend webapp
            & $Python -m pytest tests/ -m 'not slow'
            Write-OK '全部检查通过'
        }

        # ===== 帮助 =====
        'help' {
            Write-Host '开发命令清单' -ForegroundColor Cyan
            Write-Host '==============' -ForegroundColor Cyan
            Write-Host ''
            Write-Host '测试：' -ForegroundColor Yellow
            Write-Host '  test                运行全部测试'
            Write-Host '  test-fast           快速测试（排除 slow）'
            Write-Host '  test-unit           仅单元测试'
            Write-Host '  test-coverage       测试 + 覆盖率报告'
            Write-Host '  test-file {path}    测试指定文件'
            Write-Host ''
            Write-Host '代码质量：' -ForegroundColor Yellow
            Write-Host '  lint                Ruff 代码规范检查'
            Write-Host '  lint-fix            Ruff 自动修复'
            Write-Host '  format              Black 格式化'
            Write-Host '  format-check        Black 检查（不修改）'
            Write-Host '  typecheck           Mypy 类型检查（渐进式）'
            Write-Host ''
            Write-Host '安全：' -ForegroundColor Yellow
            Write-Host '  security            Bandit + pip-audit 扫描'
            Write-Host '  pre-commit          运行所有 pre-commit 钩子'
            Write-Host ''
            Write-Host '前端构建：' -ForegroundColor Yellow
            Write-Host '  build-frontend      前端 prod 构建'
            Write-Host '  build-frontend-dev  前端 dev 构建'
            Write-Host '  build-icons         重建 Lucide 图标子集'
            Write-Host '  clean-build         清理构建产物'
            Write-Host '  status              查看构建状态'
            Write-Host ''
            Write-Host '桌面应用打包：' -ForegroundColor Yellow
            Write-Host '  build-exe           PyInstaller 打包（生成 dist/）'
            Write-Host '  clean-dist          清理 PyInstaller 产物'
            Write-Host ''
            Write-Host '依赖管理：' -ForegroundColor Yellow
            Write-Host '  deps-lock           锁定生产依赖（生成 requirements.txt）'
            Write-Host '  deps-lock-dev       锁定开发依赖（生成 requirements-dev.txt）'
            Write-Host '  deps-sync           同步本地环境到锁定版本'
            Write-Host '  deps-check          依赖漏洞扫描（pip-audit）'
            Write-Host ''
            Write-Host '运行应用：' -ForegroundColor Yellow
            Write-Host '  run                 启动应用（prod 模式）'
            Write-Host '  run-dev             启动应用（dev 模式）'
            Write-Host ''
            Write-Host '一键流程：' -ForegroundColor Yellow
            Write-Host '  check-all           格式 + Lint + 安全 + 测试'
            Write-Host ''
            Write-Host '示例：' -ForegroundColor Yellow
            Write-Host '  .\scripts\dev.ps1 test-unit'
            Write-Host '  .\scripts\dev.ps1 test-file tests/unit/test_frontend_build.py'
            Write-Host '  .\scripts\dev.ps1 check-all'
            Write-Host '  .\scripts\dev.ps1 build-exe'
        }

        default {
            Write-Err "未知命令：$Command"
            Write-Host "运行 '.\scripts\dev.ps1 help' 查看所有命令" -ForegroundColor Yellow
            exit 1
        }
    }
} finally {
    Pop-Location
}
