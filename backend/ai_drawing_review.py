"""
AI图纸审核模块
提供DXF图纸描述提取、合规性检查和审核报告生成功能
"""

import os

from core.logger import logger


class AIDrawingReview:
    """AI图纸审核"""

    STANDARD_CHECKS = {
        "dimension_format": "尺寸标注格式检查",
        "tolerance_marking": "公差标注检查",
        "layer_organization": "图层规范检查",
        "material_specification": "材料标注检查",
        "surface_finish": "表面粗糙度检查",
        "view_completeness": "视图完整性检查",
        "title_block": "标题栏检查",
        "scale_consistency": "比例一致性检查",
        "standard_compliance": "国标符合性检查",
    }

    def extract_dxf_description(self, dxf_path: str) -> dict:
        """提取DXF图纸描述

        Args:
            dxf_path: DXF文件路径

        Returns:
            图纸描述信息
        """
        if not os.path.exists(dxf_path):
            return {"error": f"文件不存在: {dxf_path}"}

        description = {
            "file_name": os.path.basename(dxf_path),
            "file_size": os.path.getsize(dxf_path),
            "entities": {},
            "layers": [],
            "drawing_type": "未知",
            "estimated_dimensions": {}
        }

        try:
            import ezdxf
            doc = ezdxf.readfile(dxf_path)
            msp = doc.modelspace()

            # 统计实体
            entity_types = {}
            for entity in msp:
                etype = entity.dxftype()
                entity_types[etype] = entity_types.get(etype, 0) + 1

            description["entities"] = entity_types

            # 图层
            layers = []
            for layer in doc.layers:
                layers.append({
                    "name": layer.dxf.name,
                    "color": layer.dxf.color,
                    "linetype": layer.dxf.linetype
                })
            description["layers"] = layers

            # 推断图纸类型
            description["drawing_type"] = self._infer_drawing_type(entity_types, layers)

            # 估算范围
            if entity_types:
                description["estimated_dimensions"] = self._estimate_dimensions(msp)

        except ImportError:
            description["note"] = "ezdxf库未安装，仅提取了基本信息"
        except Exception:
            logger.exception("图纸描述生成失败")
            description["error"] = "图纸描述生成失败，请稍后重试"

        return description

    def _infer_drawing_type(self, entity_types: dict, layers: list) -> str:
        """推断图纸类型"""
        layer_names = " ".join([lyr["name"].lower() for lyr in layers])
        type_keywords = {
            "模具总装图": ["assembly", "总装", "总图"],
            "凸模图": ["punch", "凸模", "冲头"],
            "凹模图": ["die", "凹模", "型腔"],
            "卸料板图": ["stripper", "卸料", "脱料"],
            "模座图": ["holder", "base", "模座"],
            "零件图": ["part", "零件", "工件"],
        }
        for drawing_type, keywords in type_keywords.items():
            for kw in keywords:
                if kw in layer_names:
                    return drawing_type
        return "通用图纸"

    def _estimate_dimensions(self, msp) -> dict:
        min_x = min_y = float('inf')
        max_x = max_y = float('-inf')
        for entity in msp:
            if entity.dxftype() == 'LINE':
                start = entity.dxf.start
                end = entity.dxf.end
                min_x = min(min_x, start.x, end.x)
                max_x = max(max_x, start.x, end.x)
                min_y = min(min_y, start.y, end.y)
                max_y = max(max_y, start.y, end.y)
        return {
            "width": round(max_x - min_x, 2),
            "height": round(max_y - min_y, 2),
            "min_x": round(min_x, 2),
            "min_y": round(min_y, 2)
        }

    def check_compliance(self, dxf_description: dict) -> list:
        """合规性检查

        Args:
            dxf_description: 图纸描述（来自extract_dxf_description）

        Returns:
            检查结果列表
        """
        results = []

        # 1. 图层规范性检查
        if "layers" in dxf_description:
            if len(dxf_description["layers"]) == 0:
                results.append({
                    "check": "layer_organization",
                    "name": self.STANDARD_CHECKS["layer_organization"],
                    "status": "FAIL",
                    "message": "未定义任何图层"
                })
            elif len(dxf_description["layers"]) < 3:
                results.append({
                    "check": "layer_organization",
                    "name": self.STANDARD_CHECKS["layer_organization"],
                    "status": "WARNING",
                    "message": f"图层数量较少({len(dxf_description['layers'])}个)，建议按GB/T分图层"
                })
            else:
                results.append({
                    "check": "layer_organization",
                    "name": self.STANDARD_CHECKS["layer_organization"],
                    "status": "PASS",
                    "message": f"图层数量{len(dxf_description['layers'])}个"
                })

        # 2. 实体类型检查
        if "entities" in dxf_description:
            has_text = any(t in dxf_description["entities"] for t in ["TEXT", "MTEXT"])
            has_dim = any(t in dxf_description["entities"] for t in ["DIMENSION", "ALIGNED_DIMENSION", "ROTATED_DIMENSION"])

            if not has_text:
                results.append({
                    "check": "dimension_format",
                    "name": self.STANDARD_CHECKS["dimension_format"],
                    "status": "WARNING",
                    "message": "未检测到文字标注"
                })
            else:
                results.append({
                    "check": "dimension_format",
                    "name": self.STANDARD_CHECKS["dimension_format"],
                    "status": "PASS",
                    "message": "检测到文字标注"
                })

            if not has_dim:
                results.append({
                    "check": "dimension_format",
                    "name": "尺寸标注检查",
                    "status": "WARNING",
                    "message": "未检测到尺寸标注"
                })
            else:
                results.append({
                    "check": "dimension_format",
                    "name": "尺寸标注检查",
                    "status": "PASS",
                    "message": "检测到尺寸标注"
                })

        # 3. 图纸类型检查
        results.append({
            "check": "standard_compliance",
            "name": self.STANDARD_CHECKS["standard_compliance"],
            "status": "PASS" if dxf_description.get("drawing_type", "未知") != "未知" else "WARNING",
            "message": f"图纸类型: {dxf_description.get('drawing_type', '未知')}"
        })

        return results

    def generate_review_report(self, check_results: list) -> dict:
        """生成审核报告

        Args:
            check_results: 检查结果列表

        Returns:
            审核报告
        """
        total = len(check_results)
        passed = sum(1 for r in check_results if r["status"] == "PASS")
        warnings = sum(1 for r in check_results if r["status"] == "WARNING")
        failed = sum(1 for r in check_results if r["status"] == "FAIL")

        overall = "通过" if failed == 0 and warnings <= 2 else "需修改"
        if failed > 0:
            overall = "不通过"

        suggestions = []
        if warnings > 0:
            suggestions.append(f"有{warnings}项警告需要关注")
        if failed > 0:
            suggestions.append(f"有{failed}项不合格需要修改")

        return {
            "overall_result": overall,
            "total_checks": total,
            "passed": passed,
            "warnings": warnings,
            "failed": failed,
            "score": round(passed / total * 100, 1) if total > 0 else 0,
            "details": check_results,
            "suggestions": suggestions,
            "review_time": __import__('datetime').datetime.now().isoformat()
        }

    # ------------------------------------------------------------------
    # 一站式审图入口（串联提取 → 检查 → 报告）
    # ------------------------------------------------------------------
    def analyze(self, drawing_id: int) -> dict:
        """对指定图纸执行完整 AI 审核流程。

        Args:
            drawing_id: 图纸 ID（图纸管理器中的编号）

        Returns:
            {"analysis": Markdown 审核报告, "report": 结构化报告, "drawing": 图纸信息}
        """
        # 1. 查找图纸
        from backend.drawing_manager import DrawingManager
        manager = DrawingManager()
        drawing = manager.get_drawing(drawing_id)
        if not drawing:
            return {"analysis": f"未找到 ID 为 {drawing_id} 的图纸，请确认图纸是否已上传。",
                    "report": None, "drawing": None}

        file_path = drawing.get("file_path") or ""
        drawing_name = drawing.get("name") or "未命名图纸"
        file_ext = os.path.splitext(file_path)[1].lower()

        # 2. 提取图纸描述
        if not os.path.exists(file_path):
            description = {"error": f"图纸文件不存在: {file_path}"}
        elif file_ext != ".dxf":
            description = {
                "file_name": os.path.basename(file_path),
                "entities": {},
                "layers": [],
                "drawing_type": "非DXF格式",
                "note": f"当前审核引擎基于 DXF 解析（ezdxf），{file_ext or '该'} 格式仅做基础校验",
            }
        else:
            description = self.extract_dxf_description(file_path)

        if description.get("error"):
            return {
                "analysis": f"**{drawing_name}** 审核失败：{description['error']}",
                "report": None,
                "drawing": drawing,
            }

        # 3. 合规性检查 + 报告
        check_results = self.check_compliance(description)
        report = self.generate_review_report(check_results)

        # 4. 组装 Markdown 报告
        analysis = self._build_markdown_report(drawing_name, description, report)
        return {"analysis": analysis, "report": report, "drawing": drawing}

    def _build_markdown_report(self, drawing_name: str,
                               description: dict, report: dict) -> str:
        """把结构化审核结果渲染为 Markdown 文本。"""
        lines = [f"### 图纸审核报告 · {drawing_name}", ""]

        overall = report.get("overall_result", "未知")
        score = report.get("score", 0)
        status_icon = {"通过": "✅", "需修改": "⚠️", "不通过": "❌"}.get(overall, "ℹ️")
        lines.append(
            f"**审核结果**：{status_icon} {overall}　|　**得分**：{score} "
            f"（通过 {report.get('passed', 0)} / 警告 {report.get('warnings', 0)} / "
            f"不合格 {report.get('failed', 0)}）"
        )
        lines.append("")

        # 图纸概况
        lines.append("#### 图纸概况")
        entities = description.get("entities") or {}
        entity_summary = "、".join(
            f"{k}×{v}" for k, v in list(entities.items())[:8]
        ) or "无"
        lines.append(f"- **图纸类型**：{description.get('drawing_type', '未知')}")
        lines.append(f"- **主要实体**：{entity_summary}")
        layers = description.get("layers") or []
        lines.append(f"- **图层数量**：{len(layers)}")
        dims = description.get("estimated_dimensions") or {}
        if dims.get("width") or dims.get("height"):
            lines.append(
                f"- **估算范围**：{dims.get('width', 0)} × {dims.get('height', 0)} mm"
            )
        lines.append("")

        # 检查明细表
        details = report.get("details") or []
        if details:
            lines.append("#### 检查明细")
            lines.append("| 检查项 | 结果 | 说明 |")
            lines.append("| --- | --- | --- |")
            status_mark = {"PASS": "✅ 通过", "WARNING": "⚠️ 警告", "FAIL": "❌ 不合格"}
            for d in details:
                mark = status_mark.get(d.get("status", ""), d.get("status", ""))
                msg = str(d.get("message", "")).replace("|", "\\|")
                lines.append(f"| {d.get('name', d.get('check', '-'))} | {mark} | {msg} |")
            lines.append("")

        # 修改建议
        suggestions = report.get("suggestions") or []
        if suggestions:
            lines.append("#### 修改建议")
            for s in suggestions:
                lines.append(f"- {s}")
            lines.append(
                "- 建议按 GB/T 4458（机械制图）系列标准完善图层划分与标注规范"
            )
            lines.append("")

        note = description.get("note")
        if note:
            lines.append(f"> 说明：{note}")

        return "\n".join(lines)
