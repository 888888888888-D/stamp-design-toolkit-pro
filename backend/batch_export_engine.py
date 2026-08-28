"""
自动化批量引擎与标准块库 v2.0
提供无头批量出图、标准块库管理、批量BOM生成、批量审核等功能。
"""

import json
import os
import threading
from datetime import datetime
from typing import Any, Optional

from core.logger import logger


class BatchExportEngine:
    """无头批量出图引擎"""

    def __init__(self):
        self._queue = []
        self._results = {}
        self._is_running = False
        self._progress = 0
        self._total = 0

    def add_task(self, task_type: str, config: dict, output_dir: str) -> str:
        """添加批量任务"""
        task_id = f"task_{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
        self._queue.append({
            "id": task_id,
            "type": task_type,
            "config": config,
            "output_dir": output_dir,
            "status": "queued",
            "created_at": datetime.now().isoformat()
        })
        return task_id

    def run_batch(self, callback: callable = None) -> dict:
        """执行批量任务（异步）"""
        if self._is_running:
            return {"success": False, "error": "批量任务已在运行中"}

        self._is_running = True
        self._total = len(self._queue)
        self._progress = 0

        def _run():
            for i, task in enumerate(self._queue):
                if task["status"] == "completed":
                    continue
                task["status"] = "running"
                try:
                    result = self._execute_task(task)
                    task["status"] = "completed"
                    task["result"] = result
                    self._results[task["id"]] = result
                except Exception as e:
                    task["status"] = "failed"
                    task["error"] = str(e)
                    logger.exception("批量导出任务 %s 失败", task["id"])
                    self._results[task["id"]] = {"error": "导出失败，请稍后重试"}

                self._progress = i + 1
                if callback:
                    callback(self._progress, self._total, task["id"])

            self._is_running = False

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()
        return {"success": True, "total": self._total, "message": "批量任务已启动"}

    def _execute_task(self, task: dict) -> dict:
        """执行单个任务"""
        task_type = task["type"]
        config = task["config"]
        output_dir = task["output_dir"]

        os.makedirs(output_dir, exist_ok=True)

        if task_type == "strip_layout":
            return self._export_strip_layout(config, output_dir)
        elif task_type == "die_parts":
            return self._export_die_parts(config, output_dir)
        elif task_type == "assembly":
            return self._export_assembly(config, output_dir)
        elif task_type == "bom":
            return self._export_bom(config, output_dir)
        elif task_type == "audit":
            return self._export_audit(config, output_dir)
        else:
            return {"error": f"不支持的任务类型: {task_type}"}

    def _export_strip_layout(self, config: dict, output_dir: str) -> dict:
        """导出料带图"""
        from backend.cad.drawer import TerminalCADDrawer
        drawer = TerminalCADDrawer()
        filename = os.path.join(output_dir, f"strip_layout_{config.get('name', 'unnamed')}.dxf")
        result = drawer.generate_strip_dxf(config, filename)
        return {"file": result, "type": "strip_layout"}

    def _export_die_parts(self, config: dict, output_dir: str) -> dict:
        """导出模具零件图"""
        from backend.cad.drawer import TerminalCADDrawer
        drawer = TerminalCADDrawer()
        files = []

        # 凸模
        punch_file = os.path.join(output_dir, f"punch_{config.get('name', 'unnamed')}.dxf")
        drawer.create_drawing(punch_file)
        drawer.draw_punch_detail(config.get("punch", {}))
        files.append(drawer.save_dxf(punch_file))

        # 凹模镶件
        insert_file = os.path.join(output_dir, f"die_insert_{config.get('name', 'unnamed')}.dxf")
        drawer.create_drawing(insert_file)
        drawer.draw_die_insert_detail(config.get("insert", {}))
        files.append(drawer.save_dxf(insert_file))

        return {"files": files, "type": "die_parts"}

    def _export_assembly(self, config: dict, output_dir: str) -> dict:
        """导出装配图"""
        from backend.cad.drawer import TerminalCADDrawer
        drawer = TerminalCADDrawer()
        filename = os.path.join(output_dir, f"assembly_{config.get('name', 'unnamed')}.dxf")
        result = drawer.generate_die_assembly_dxf(config, filename)
        return {"file": result, "type": "assembly"}

    def _export_bom(self, config: dict, output_dir: str) -> dict:
        """导出BOM清单"""
        from backend.cad.drawer import TerminalCADDrawer
        drawer = TerminalCADDrawer()
        bom = drawer.generate_bom(config)
        bom_file = os.path.join(output_dir, f"bom_{config.get('name', 'unnamed')}.json")
        with open(bom_file, "w", encoding="utf-8") as f:
            json.dump(bom, f, ensure_ascii=False, indent=2)
        return {"file": bom_file, "bom": bom, "type": "bom"}

    def _export_audit(self, config: dict, output_dir: str) -> dict:
        """导出审核报告"""
        from backend.cad.drawer import TerminalCADDrawer
        drawer = TerminalCADDrawer()
        audit_result = drawer.audit_drawing(config)
        audit_file = os.path.join(output_dir, f"audit_{config.get('name', 'unnamed')}.json")
        with open(audit_file, "w", encoding="utf-8") as f:
            json.dump(audit_result, f, ensure_ascii=False, indent=2)
        return {"file": audit_file, "audit": audit_result, "type": "audit"}

    def get_progress(self) -> dict:
        """获取进度"""
        return {
            "progress": self._progress,
            "total": self._total,
            "is_running": self._is_running,
            "percentage": round(self._progress / self._total * 100, 1) if self._total > 0 else 0
        }

    def clear_queue(self):
        """清空队列"""
        self._queue = []
        self._results = {}
        self._progress = 0
        self._total = 0

    def get_results(self) -> dict:
        """获取所有结果"""
        return self._results


class StandardBlockLibrary:
    """端子标准块库体系"""

    def __init__(self):
        self._blocks = {}
        self._load_default_blocks()

    def _load_default_blocks(self):
        """加载默认标准块"""
        self._blocks = {
            "模架": [
                {"name": "导柱", "spec": "φ25×150", "material": "GCr15", "hardness": "HRC60-62"},
                {"name": "导套", "spec": "φ25×80", "material": "GCr15", "hardness": "HRC58-60"},
                {"name": "上模座", "spec": "300×200×35", "material": "HT250"},
                {"name": "下模座", "spec": "300×200×40", "material": "HT250"},
            ],
            "工作零件": [
                {"name": "冲头", "spec": "φ8×60", "material": "SKD11", "hardness": "HRC60-62"},
                {"name": "凹模镶件", "spec": "30×30×25", "material": "SKD11", "hardness": "HRC60-62"},
                {"name": "成型冲头", "spec": "按图纸", "material": "SKD11", "hardness": "HRC60-62"},
                {"name": "成型镶件", "spec": "按图纸", "material": "SKD11", "hardness": "HRC60-62"},
            ],
            "弹性元件": [
                {"name": "矩形弹簧", "spec": "φ32×80", "material": "65Mn"},
                {"name": "矩形弹簧(轻)", "spec": "φ25×60", "material": "65Mn"},
                {"name": "矩形弹簧(重)", "spec": "φ40×100", "material": "65Mn"},
                {"name": "氮气弹簧", "spec": "φ25×80", "material": "标准件"},
                {"name": "浮升销", "spec": "φ5×20", "material": "SKD11"},
            ],
            "紧固件": [
                {"name": "内六角螺丝", "spec": "M8×30", "material": "45#"},
                {"name": "内六角螺丝", "spec": "M6×25", "material": "45#"},
                {"name": "内六角螺丝", "spec": "M10×35", "material": "45#"},
                {"name": "圆柱销", "spec": "φ8×25", "material": "45#"},
                {"name": "圆柱销", "spec": "φ6×20", "material": "45#"},
                {"name": "导正针", "spec": "φ3×40", "material": "SKD11", "hardness": "HRC60-62"},
            ],
            "端子特征": [
                {"name": "FASTON弹爪", "spec": "4.0开口", "material": "C5191"},
                {"name": "电源插片", "spec": "6.3宽", "material": "H62"},
                {"name": "冷压卷圆", "spec": "φ4.0", "material": "C5191"},
                {"name": "倒刺结构", "spec": "30°", "material": "C5191"},
                {"name": "刺破齿", "spec": "Pitch 2.54", "material": "C5191"},
                {"name": "弹片悬臂梁", "spec": "15×3", "material": "C5191"},
            ],
        }

    def get_blocks_by_category(self, category: str = None) -> dict:
        """按分类获取标准块"""
        if category:
            return {category: self._blocks.get(category, [])}
        return self._blocks

    def get_categories(self) -> list:
        """获取所有分类"""
        return list(self._blocks.keys())

    def search_blocks(self, keyword: str) -> list:
        """搜索标准块"""
        results = []
        for category, blocks in self._blocks.items():
            for block in blocks:
                if keyword in block["name"] or keyword in block.get("spec", ""):
                    results.append({"category": category, **block})
        return results

    def add_block(self, category: str, block_data: dict) -> bool:
        """添加自定义标准块"""
        if category not in self._blocks:
            self._blocks[category] = []
        self._blocks[category].append(block_data)
        return True

    def export_blocks(self, filepath: str) -> bool:
        """导出标准块库"""
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self._blocks, f, ensure_ascii=False, indent=2)
        return True

    def import_blocks(self, filepath: str) -> bool:
        """导入标准块库"""
        with open(filepath, "r", encoding="utf-8") as f:
            self._blocks = json.load(f)
        return True


# 单例
_batch_engine = None
_block_library = None


def get_batch_engine() -> BatchExportEngine:
    global _batch_engine
    if _batch_engine is None:
        _batch_engine = BatchExportEngine()
    return _batch_engine


def get_block_library() -> StandardBlockLibrary:
    global _block_library
    if _block_library is None:
        _block_library = StandardBlockLibrary()
    return _block_library