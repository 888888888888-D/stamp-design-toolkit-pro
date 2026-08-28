"""
导出引擎模块
提供数据导出为Excel、PDF、Word和JSON格式的功能
"""

import json
import os
from datetime import datetime
from typing import Optional, Union, List, Dict, Any


class ExportEngine:
    """导出引擎"""

    def export_to_excel(self, data: list, filename: str,
                        sheet_name: str = "Sheet1") -> str:
        """导出为Excel文件

        Args:
            data: 数据列表，每项为dict
            filename: 输出文件名
            sheet_name: 工作表名称

        Returns:
            输出文件路径
        """
        try:
            import openpyxl
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = sheet_name

            if data:
                headers = list(data[0].keys())
                ws.append(headers)
                for row in data:
                    ws.append([row.get(h, "") for h in headers])

                # 自动调整列宽
                for col in ws.columns:
                    max_length = 0
                    col_letter = col[0].column_letter
                    for cell in col:
                        if cell.value:
                            max_length = max(max_length, len(str(cell.value)))
                    ws.column_dimensions[col_letter].width = min(max_length + 2, 50)

            if not filename.endswith('.xlsx'):
                filename += '.xlsx'
            wb.save(filename)
            return os.path.abspath(filename)
        except ImportError:
            raise ImportError("请安装openpyxl库: pip install openpyxl")

    def export_to_pdf(self, data: Union[dict, list, str], filename: str,
                      title: str = "报告") -> str:
        """导出为PDF文件

        Args:
            data: 数据，支持 dict / list / str 三种类型
            filename: 输出文件名
            title: 报告标题

        Returns:
            输出文件路径
        """
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas

            if not filename.endswith('.pdf'):
                filename += '.pdf'

            # 统一转换为 dict 格式
            if isinstance(data, list):
                data = {f"数据项 {i+1}": item for i, item in enumerate(data)}
            elif isinstance(data, str):
                data = {"内容": data}

            c = canvas.Canvas(filename, pagesize=A4)
            width, height = A4

            c.setFont("Helvetica-Bold", 18)
            c.drawString(50, height - 50, title)
            c.setFont("Helvetica", 10)
            c.drawString(50, height - 70, f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

            y = height - 100
            c.setFont("Helvetica", 11)

            for key, value in data.items():
                if y < 50:
                    c.showPage()
                    c.setFont("Helvetica", 11)
                    y = height - 50

                if isinstance(value, dict):
                    c.drawString(50, y, f"{key}:")
                    y -= 18
                    for sub_key, sub_value in value.items():
                        if y < 50:
                            c.showPage()
                            c.setFont("Helvetica", 11)
                            y = height - 50
                        c.drawString(70, y, f"{sub_key}: {sub_value}")
                        y -= 15
                elif isinstance(value, list):
                    c.drawString(50, y, f"{key}:")
                    y -= 18
                    for item in value:
                        if y < 50:
                            c.showPage()
                            c.setFont("Helvetica", 11)
                            y = height - 50
                        c.drawString(70, y, str(item))
                        y -= 15
                else:
                    c.drawString(50, y, f"{key}: {value}")
                    y -= 18

            c.save()
            return os.path.abspath(filename)
        except ImportError:
            raise ImportError("请安装reportlab库: pip install reportlab")

    def export_to_word(self, data: Union[dict, str], filename: str,
                       title: str = "文档") -> str:
        """导出为Word文件

        Args:
            data: 数据字典或字符串
            filename: 输出文件名
            title: 文档标题

        Returns:
            输出文件路径
        """
        try:
            from docx import Document

            # 统一转换为 dict 格式
            if isinstance(data, str):
                data = {"内容": data}

            doc = Document()
            doc.add_heading(title, level=1)
            doc.add_paragraph(
                f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )

            for key, value in data.items():
                if isinstance(value, dict):
                    doc.add_heading(key, level=2)
                    for sub_key, sub_value in value.items():
                        doc.add_paragraph(f"{sub_key}: {sub_value}")
                elif isinstance(value, list):
                    doc.add_heading(key, level=2)
                    for item in value:
                        doc.add_paragraph(str(item), style='List Bullet')
                else:
                    doc.add_paragraph(f"{key}: {value}")

            if not filename.endswith('.docx'):
                filename += '.docx'
            doc.save(filename)
            return os.path.abspath(filename)
        except ImportError:
            raise ImportError("请安装python-docx库: pip install python-docx")

    def export_to_json(self, data: any, filename: str,
                       pretty: bool = True) -> str:
        """导出为JSON文件

        Args:
            data: 要导出的数据
            filename: 输出文件名
            pretty: 是否格式化

        Returns:
            输出文件路径
        """
        if not filename.endswith('.json'):
            filename += '.json'

        with open(filename, 'w', encoding='utf-8') as f:
            if pretty:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
            else:
                json.dump(data, f, ensure_ascii=False, default=str)

        return os.path.abspath(filename)