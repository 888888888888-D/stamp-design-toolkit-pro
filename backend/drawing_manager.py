"""
图纸管理器
提供图纸创建、分类、易损件/高速冲压件识别和版本管理功能
支持多种CAD图纸格式（DXF、DWG、IGES、STEP等）
支持文件上传和自动分类管理
"""

import os
import re
import json
import shutil
import subprocess
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, List

from core.app_paths import get_drawings_dir
from core.logger import logger


@dataclass
class DrawingInfo:
    name: str
    drawing_type: str
    description: str = ""
    version: str = "1.0"
    created_at: str = ""
    updated_at: str = ""
    is_wear_part: bool = False
    is_high_speed: bool = False
    category: str = "其他"
    file_path: str = ""
    file_size: int = 0
    last_modified: str = ""
    thumbnail: str = ""
    
    @property
    def file_size_str(self) -> str:
        """返回可读的文件大小"""
        if self.file_size < 1024:
            return f"{self.file_size} B"
        elif self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.2f} KB"
        else:
            return f"{self.file_size / (1024 * 1024):.2f} MB"


# 支持的CAD图纸格式
SUPPORTED_FORMATS = [
    ".dxf", ".dwg", ".dwt", ".dws",  # AutoCAD格式
    ".iges", ".igs",                  # IGES格式
    ".step", ".stp",                  # STEP格式
    ".sat",                           # ACIS格式
    ".3ds",                           # 3DS格式
    ".obj",                           # OBJ格式
    ".stl",                           # STL格式
    ".svg",                           # SVG矢量图
]


# 图纸类型定义
DRAWING_TYPE_DESCRIPTIONS = {
    "零件图": "单个零件的详细图纸",
    "装配图": "多个零件装配在一起的图纸",
    "总装图": "整个产品或模具的完整装配图",
    "工序图": "表示加工工序的图纸",
    "排样图": "材料排样布局图纸",
    "标准件图": "标准件的图纸",
    "模具图": "模具结构图纸",
    "冲压图": "冲压工艺图纸",
    "折弯图": "折弯工艺图纸",
    "拉伸图": "拉伸工艺图纸",
    "焊接图": "焊接工艺图纸",
    "检验图": "检验用图纸",
    "示意图": "示意性图纸",
    "流程图": "工艺流程图纸",
    "其他": "其他类型图纸",
}


class DrawingManager:
    """图纸管理器"""

    DRAWING_CATEGORIES = {
        "模具总装图": ["总装", "装配", "assembly", "总图", "模具图"],
        "凸模": ["凸模", "冲头", "punch", "冲子"],
        "凹模": ["凹模", "die", "型腔"],
        "卸料板": ["卸料", "stripper", "脱料"],
        "固定板": ["固定板", "固定", "holder"],
        "垫板": ["垫板", "背板", "backing"],
        "模座": ["模座", "上模座", "下模座", "holder", "base"],
        "导柱导套": ["导柱", "导套", "guide", "bushing"],
        "定位件": ["定位", "销", "locating", "pin"],
        "紧固件": ["螺钉", "螺栓", "screw", "bolt"],
        "弹簧": ["弹簧", "spring"],
        "标准件": ["标准", "standard"],
        "级进模": ["级进", "progressive", "连续"],
        "110系列端子": ["110端子", "110系列", "2.8mm", "110公端", "110母端", "110锁扣", "110插片", "110-", "2.8铁"],
        "187系列端子": ["187端子", "187系列", "4.75mm", "187公端", "187母端", "187", "4.8散粒"],
        "205系列端子": ["205端子", "205系列", "5.2mm", "205公端", "205母端"],
        "250系列端子": ["250端子", "250系列", "6.35mm", "250公端", "250母端", "250", "s250", "6.3散打"],
        "312系列端子": ["312端子", "312系列", "7.92mm", "312公端", "312母端"],
        "375系列端子": ["375端子", "375系列", "9.5mm", "375公端", "375母端"],
        "地环类端子": ["地环", "接地环", "梅花地环", "马蹄地环"],
        "插片类端子": ["插片"],
        "辅助类端子": ["OT端子", "U型端子", "管型端子", "环形端子", "叉形端子", "辅助端子", "接线端子"],
        "冲针模具件": ["冲针"],
    }

    WEAR_PART_KEYWORDS = [
        "凸模", "冲头", "punch", "凹模", "die", "卸料板", "stripper",
        "刀口", "剪切", "cutting", "弯曲", "bend", "拉伸", "draw",
        "翻边", "flange", "整形", "sizing", "冲针", "冲子"
    ]

    HIGH_SPEED_KEYWORDS = [
        "高速", "high speed", "级进", "progressive", "连续模",
        "SPM", "高速冲", "精密冲", "precision"
    ]

    def __init__(self):
        self._drawings: list[DrawingInfo] = []
        self._cad_path = self._find_cad_executable()
        self._upload_base_dir = self._init_upload_directory()
        self._data_file = os.path.join(self._upload_base_dir, "drawings_data.json")
        self._load_drawings()

    def _init_upload_directory(self) -> str:
        """初始化上传目录 - 保存在用户数据目录下"""
        upload_dir = get_drawings_dir()
        os.makedirs(upload_dir, exist_ok=True)
        
        for category in self.DRAWING_CATEGORIES.keys():
            cat_dir = os.path.join(upload_dir, category)
            os.makedirs(cat_dir, exist_ok=True)
        
        os.makedirs(os.path.join(upload_dir, "其他"), exist_ok=True)
        return upload_dir

    @property
    def upload_directory(self) -> str:
        """获取上传目录路径"""
        return self._upload_base_dir

    def get_upload_path_for_category(self, category: str) -> str:
        """获取指定分类的上传路径"""
        if category in self.DRAWING_CATEGORIES:
            return os.path.join(self._upload_base_dir, category)
        return os.path.join(self._upload_base_dir, "其他")

    def upload_file(self, source_path: str, category: str = None, 
                   new_name: str = None, copy_mode: bool = True) -> Optional[DrawingInfo]:
        """
        上传文件到管理目录
        
        Args:
            source_path: 源文件路径
            category: 目标分类（None表示自动分类）
            new_name: 新文件名（None表示使用原文件名）
            copy_mode: True=复制文件，False=移动文件
        
        Returns:
            DrawingInfo对象，如果上传失败返回None
        """
        if not os.path.exists(source_path):
            return None
        
        ext = os.path.splitext(source_path)[1].lower()
        if ext not in SUPPORTED_FORMATS:
            return None
        
        # 获取文件名
        original_name = os.path.splitext(os.path.basename(source_path))[0]
        file_name = new_name if new_name else original_name
        
        # 自动分类
        if not category:
            category = self.classify_drawing(file_name)
        
        # 目标路径
        target_dir = self.get_upload_path_for_category(category)
        target_path = os.path.join(target_dir, f"{file_name}{ext}")
        
        # 处理同名文件
        counter = 1
        while os.path.exists(target_path):
            target_path = os.path.join(target_dir, f"{file_name}_{counter}{ext}")
            counter += 1
        
        # 复制或移动文件
        try:
            if copy_mode:
                shutil.copy2(source_path, target_path)
            else:
                shutil.move(source_path, target_path)
        except Exception:
            logger.exception("文件复制失败")
            return None
        
        # 创建图纸记录
        return self.create_drawing(
            name=file_name,
            drawing_type=self._guess_drawing_type(file_name, ext),
            description=f"上传自: {source_path}",
            file_path=target_path
        )

    def _guess_drawing_type(self, name: str, ext: str) -> str:
        """根据文件名和扩展名猜测图纸类型"""
        name_lower = name.lower()
        
        type_keywords = {
            "零件图": ["零件", "part", "component"],
            "装配图": ["装配", "assemble", "assembly"],
            "总装图": ["总装", "overall", "general"],
            "工序图": ["工序", "process", "operation"],
            "排样图": ["排样", "layout", "nesting"],
            "标准件图": ["标准", "standard", "gb", "din"],
            "模具图": ["模具", "mold", "die"],
            "冲压图": ["冲压", "stamp", "press"],
            "折弯图": ["折弯", "bend", "fold"],
            "拉伸图": ["拉伸", "draw", "deep"],
            "焊接图": ["焊接", "weld"],
            "检验图": ["检验", "inspect", "check"],
            "示意图": ["示意", "schematic"],
            "流程图": ["流程", "flow"],
        }
        
        for drawing_type, keywords in type_keywords.items():
            for kw in keywords:
                if kw.lower() in name_lower:
                    return drawing_type
        
        return "零件图"

    def batch_upload_files(self, file_paths: List[str], copy_mode: bool = True) -> List[DrawingInfo]:
        """批量上传文件"""
        results = []
        for path in file_paths:
            drawing = self.upload_file(path, copy_mode=copy_mode)
            if drawing:
                results.append(drawing)
        return results

    def get_drawing_categories(self) -> List[str]:
        """获取所有图纸分类"""
        return list(self.DRAWING_CATEGORIES.keys()) + ["其他"]

    def get_category_statistics(self) -> dict:
        """获取各分类统计信息"""
        stats = {cat: 0 for cat in self.DRAWING_CATEGORIES.keys()}
        stats["其他"] = 0
        
        for drawing in self._drawings:
            if drawing.category in stats:
                stats[drawing.category] += 1
        
        return stats

    def _find_cad_executable(self) -> Optional[str]:
        """查找系统中的CAD可执行文件"""
        possible_paths = [
            r"C:\Program Files\Autodesk\AutoCAD 2025\acad.exe",
            r"C:\Program Files\Autodesk\AutoCAD 2024\acad.exe",
            r"C:\Program Files\Autodesk\AutoCAD 2023\acad.exe",
            r"C:\Program Files\Autodesk\AutoCAD 2022\acad.exe",
            r"C:\Program Files\Autodesk\AutoCAD 2021\acad.exe",
            r"C:\Program Files\Autodesk\AutoCAD 2020\acad.exe",
            r"C:\Program Files\Autodesk\AutoCAD 2019\acad.exe",
            r"C:\Program Files\Autodesk\AutoCAD 2018\acad.exe",
            r"C:\Program Files (x86)\Autodesk\AutoCAD 2025\acad.exe",
            r"C:\Program Files (x86)\Autodesk\AutoCAD 2024\acad.exe",
            r"C:\Program Files (x86)\Autodesk\AutoCAD 2023\acad.exe",
            r"C:\Program Files\QCAD\qcad.exe",
            r"C:\Program Files\QCAD Professional\qcad.exe",
            r"C:\Program Files\FreeCAD\bin\FreeCAD.exe",
            r"C:\Program Files\ZWCAD\ZWCAD.exe",
            r"C:\Program Files\GstarCAD\GstarCAD.exe",
            r"C:\Program Files\Bricsys\BricsCAD V24\bricscad.exe",
            r"C:\Program Files\Bricsys\BricsCAD V23\bricscad.exe",
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        return self._search_cad_in_registry()
    
    def _search_cad_in_registry(self) -> Optional[str]:
        """在注册表中搜索CAD安装路径"""
        try:
            import winreg
            
            registry_paths = [
                r"SOFTWARE\Autodesk\AutoCAD",
                r"SOFTWARE\QCAD",
                r"SOFTWARE\FreeCAD",
                r"SOFTWARE\ZWSOFT\ZWCAD",
                r"SOFTWARE\Gstarsoft\GstarCAD",
                r"SOFTWARE\Bricsys\BricsCAD",
            ]
            
            for reg_path in registry_paths:
                key = None
                try:
                    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, reg_path)
                    i = 0
                    while True:
                        try:
                            subkey_name = winreg.EnumKey(key, i)
                            subkey_path = f"{reg_path}\\{subkey_name}"
                            subkey = None
                            try:
                                subkey = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, subkey_path)
                                try:
                                    exe_path, _ = winreg.QueryValueEx(subkey, "AcadLocation")
                                    full_path = os.path.join(exe_path, "acad.exe")
                                    if os.path.exists(full_path):
                                        return full_path
                                except FileNotFoundError:
                                    pass
                            except PermissionError:
                                pass
                            finally:
                                if subkey:
                                    winreg.CloseKey(subkey)
                            i += 1
                        except OSError:
                            break
                except FileNotFoundError:
                    continue
                finally:
                    if key:
                        winreg.CloseKey(key)
        except ImportError:
            pass
        
        return None

    @property
    def cad_available(self) -> bool:
        """检查是否有可用的CAD软件"""
        return self._cad_path is not None

    def create_drawing(self, name: str, drawing_type: str,
                       description: str = "", file_path: str = "") -> DrawingInfo:
        """创建图纸记录"""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 获取文件信息
        file_size = 0
        last_modified = ""
        if file_path and os.path.exists(file_path):
            file_size = os.path.getsize(file_path)
            mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
            last_modified = mtime.strftime("%Y-%m-%d %H:%M:%S")
        
        drawing = DrawingInfo(
            name=name,
            drawing_type=drawing_type,
            description=description,
            created_at=now,
            updated_at=now,
            is_wear_part=self.is_wear_part(name),
            is_high_speed=self.is_high_speed_part(name),
            category=self.classify_drawing(name),
            file_path=file_path,
            file_size=file_size,
            last_modified=last_modified
        )
        self._drawings.append(drawing)
        self._save_drawings()
        return drawing

    def import_from_file(self, file_path: str, drawing_type: str = "零件图", 
                        description: str = "") -> Optional[DrawingInfo]:
        """从文件导入图纸"""
        if not os.path.exists(file_path):
            return None
        
        # 检查文件格式
        ext = os.path.splitext(file_path)[1].lower()
        if ext not in SUPPORTED_FORMATS:
            return None
        
        name = os.path.splitext(os.path.basename(file_path))[0]
        
        if not description:
            description = f"导入自: {file_path}"
        
        return self.create_drawing(name, drawing_type, description, file_path)

    def import_from_directory(self, directory: str) -> List[DrawingInfo]:
        """从目录批量导入图纸"""
        imported = []
        if not os.path.isdir(directory):
            return imported
        
        for filename in os.listdir(directory):
            filepath = os.path.join(directory, filename)
            if os.path.isfile(filepath):
                ext = os.path.splitext(filename)[1].lower()
                if ext in SUPPORTED_FORMATS:
                    drawing = self.import_from_file(filepath)
                    if drawing:
                        imported.append(drawing)
        
        return imported

    def open_in_cad(self, drawing: DrawingInfo) -> bool:
        """在CAD软件中打开图纸"""
        if not drawing.file_path or not os.path.exists(drawing.file_path):
            return False
        
        if not self._cad_path:
            return False
        
        try:
            cad_exe = self._cad_path
            drawing_path = drawing.file_path
            
            if os.name == 'nt':
                import subprocess
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                
                result = subprocess.Popen(
                    [cad_exe, drawing_path],
                    startupinfo=startupinfo,
                    shell=False,
                    cwd=os.path.dirname(cad_exe)
                )
            else:
                result = subprocess.Popen([cad_exe, drawing_path])
            
            return True
        except Exception as e:
            import traceback
            error_msg = f"打开CAD图纸失败: {str(e)}\nCAD路径: {self._cad_path}\n图纸路径: {drawing.file_path}\n{traceback.format_exc()}"
            logger.error(error_msg)
            return False
    
    def get_supported_cad_formats(self) -> list:
        """获取支持的CAD格式列表"""
        return SUPPORTED_FORMATS
    
    def validate_drawing_file(self, file_path: str) -> tuple:
        """验证图纸文件是否有效"""
        if not os.path.exists(file_path):
            return False, "文件不存在"
        
        if not os.path.isfile(file_path):
            return False, "路径不是文件"
        
        ext = os.path.splitext(file_path)[1].lower()
        if ext not in SUPPORTED_FORMATS:
            return False, f"不支持的文件格式: {ext}"
        
        try:
            import os
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                return False, "文件为空"
            
            return True, f"文件有效 ({file_size} bytes)"
        except Exception:
            logger.exception("文件读取失败")
            return False, "文件读取失败，请检查文件是否存在且未损坏"

    def get_drawing_preview(self, drawing: DrawingInfo) -> Optional[str]:
        """获取图纸预览（返回缩略图路径或预览文本）"""
        if not drawing.file_path or not os.path.exists(drawing.file_path):
            return None
        
        ext = os.path.splitext(drawing.file_path)[1].lower()
        
        # 对于DXF文件，可以使用ezdxf读取基本信息
        if ext == ".dxf":
            try:
                import ezdxf
                doc = ezdxf.readfile(drawing.file_path)
                msp = doc.modelspace()
                
                info = []
                info.append(f"图纸名称: {drawing.name}")
                info.append(f"文件格式: DXF {doc.dxfversion}")
                info.append(f"图层数量: {len(doc.layers)}")
                
                entities = []
                for entity in msp:
                    entities.append(entity.dxftype())
                
                info.append(f"实体类型: {', '.join(set(entities))}")
                info.append(f"实体数量: {len(entities)}")
                
                return "\n".join(info)
            except Exception:
                return f"无法读取DXF文件内容"
        
        return f"文件类型: {ext.upper()}\n文件大小: {drawing.file_size_str}"

    def delete_drawing(self, drawing: DrawingInfo) -> bool:
        """删除图纸记录（不删除物理文件）"""
        if drawing in self._drawings:
            self._drawings.remove(drawing)
            self._save_drawings()
            return True
        return False

    # 前端分类标签到后端分类的映射
    CATEGORY_TAG_MAP = {
        "punch": ["凸模", "凹模", "卸料板", "级进模", "冲针模具件"],
        "bending": ["弯曲"],
        "forming": ["成型", "拉伸"],
        "assembly": ["模具总装图", "总装图", "装配图"],
        "terminal": ["110系列端子", "187系列端子", "205系列端子", "250系列端子", "312系列端子", "375系列端子", "辅助类端子", "地环类端子", "插片类端子"],
    }

    def _dict_with_aliases(self, drawing: DrawingInfo, drawing_id: int) -> dict:
        """转字典并补充前端使用的别名字段（type/size/series）"""
        d_dict = asdict(drawing)
        d_dict["id"] = drawing_id
        d_dict["type"] = drawing.drawing_type
        d_dict["size"] = drawing.file_size
        m = re.match(r"(\d{3})", drawing.category or "")
        d_dict["series"] = m.group(1) if m else ""
        return d_dict

    def get_drawings(self, limit: int = 50, category: str = "") -> list:
        """获取图纸列表（适配 DrawingService）"""
        drawings = self._drawings
        if category and category != "全部":
            # 先检查是否是前端标签
            if category in self.CATEGORY_TAG_MAP:
                target_cats = self.CATEGORY_TAG_MAP[category]
                drawings = [d for d in drawings if d.category in target_cats]
            else:
                drawings = [d for d in drawings if d.category == category]
        drawings = drawings[:limit]
        return [self._dict_with_aliases(d, i + 1) for i, d in enumerate(drawings)]

    def get_drawings_by_category(self, category: str) -> List[DrawingInfo]:
        """按分类获取图纸"""
        if category == "全部":
            return self._drawings
        return [d for d in self._drawings if d.category == category]

    def get_drawing(self, drawing_id: int) -> dict:
        """按ID获取图纸（适配 DrawingService）"""
        if 1 <= drawing_id <= len(self._drawings):
            return self._dict_with_aliases(self._drawings[drawing_id - 1], drawing_id)
        return None

    def delete_drawing(self, drawing) -> bool:
        """删除图纸（适配 DrawingService，支持ID或DrawingInfo对象）"""
        if isinstance(drawing, int):
            if 1 <= drawing <= len(self._drawings):
                del self._drawings[drawing - 1]
                self._save_drawings()
                return True
            return False
        else:
            if drawing in self._drawings:
                self._drawings.remove(drawing)
                self._save_drawings()
                return True
            return False

    def upload_drawing(self, file_path: str, metadata: dict = None) -> int:
        """上传图纸（适配 DrawingService）"""
        metadata = metadata or {}
        category = metadata.get("category", None)
        new_name = metadata.get("name", None)
        result = self.upload_file(file_path, category=category, new_name=new_name)
        if result:
            return len(self._drawings)
        return None

    def batch_upload(self, file_paths: List[str]) -> List[int]:
        """批量上传图纸（适配 DrawingService）"""
        results = self.batch_upload_files(file_paths)
        start_idx = len(self._drawings) - len(results) + 1
        return list(range(start_idx, start_idx + len(results)))

    def auto_classify(self, drawing_id: int) -> str:
        """自动分类图纸（适配 DrawingService）"""
        if 1 <= drawing_id <= len(self._drawings):
            d = self._drawings[drawing_id - 1]
            d.category = self.classify_drawing(d.name)
            self._save_drawings()
            return d.category
        return ""

    def preview_drawing(self, drawing_id: int) -> Optional[str]:
        """获取图纸预览路径（适配 DrawingService）

        支持 SVG/PNG/JPG 等直接返回；DXF 则自动生成缓存 SVG 预览。
        """
        if 1 <= drawing_id <= len(self._drawings):
            d = self._drawings[drawing_id - 1]
            if d.file_path and os.path.exists(d.file_path):
                ext = os.path.splitext(d.file_path)[1].lower()
                if ext in [".svg", ".png", ".jpg", ".jpeg", ".bmp", ".gif"]:
                    return d.file_path
                if ext == ".dxf":
                    return self._generate_dxf_preview(d.file_path)
        return None

    def _generate_dxf_preview(self, dxf_path: str) -> Optional[str]:
        """生成 DXF 的缓存 SVG 预览"""
        try:
            from backend.drawing_tools.dxf_preview import DxfPreviewGenerator
            return DxfPreviewGenerator.generate(dxf_path)
        except Exception:
            logger.exception("生成 DXF 预览失败")
            return None

    def get_supported_formats(self) -> list:
        """获取支持的格式（适配 DrawingService）"""
        return SUPPORTED_FORMATS

    def add_version(self, drawing_id: int, file_path: str, comment: str = "") -> Optional[int]:
        """添加版本（适配 DrawingService）"""
        if 1 <= drawing_id <= len(self._drawings):
            d = self._drawings[drawing_id - 1]
            old_ver = d.version
            try:
                ver_parts = old_ver.split(".")
                ver_parts[-1] = str(int(ver_parts[-1]) + 1)
                new_ver = ".".join(ver_parts)
            except Exception:
                new_ver = str(float(old_ver) + 0.1)
            d.version = new_ver
            d.file_path = file_path
            d.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._save_drawings()
            return drawing_id
        return None

    def get_versions(self, drawing_id: int) -> list:
        """获取版本列表（适配 DrawingService）"""
        if 1 <= drawing_id <= len(self._drawings):
            d = self._drawings[drawing_id - 1]
            return [{"version": d.version, "created_at": d.created_at, "comment": "初始版本"}]
        return []

    def search_drawings(self, keyword: str) -> list:
        """搜索图纸（适配 DrawingService，返回dict列表）"""
        keyword = keyword.lower()
        results = []
        for i, d in enumerate(self._drawings):
            if keyword in d.name.lower() or keyword in d.description.lower():
                results.append(self._dict_with_aliases(d, i + 1))
        return results

    def get_all_drawings(self) -> List[DrawingInfo]:
        """获取所有图纸"""
        return self._drawings

    def get_drawing_by_name(self, name: str) -> Optional[DrawingInfo]:
        """按名称查找图纸"""
        for d in self._drawings:
            if d.name == name:
                return d
        return None

    def classify_drawing(self, drawing_name: str) -> str:
        """自动分类图纸"""
        lower_name = drawing_name.lower()
        for category, keywords in self.DRAWING_CATEGORIES.items():
            for kw in keywords:
                if kw.lower() in lower_name:
                    return category
        return "其他"

    def is_wear_part(self, drawing_name: str) -> bool:
        """识别易损件"""
        lower_name = drawing_name.lower()
        for kw in self.WEAR_PART_KEYWORDS:
            if kw.lower() in lower_name:
                return True
        return False

    def is_high_speed_part(self, drawing_name: str) -> bool:
        """识别高速冲压件"""
        lower_name = drawing_name.lower()
        for kw in self.HIGH_SPEED_KEYWORDS:
            if kw.lower() in lower_name:
                return True

        # 额外的精度判断
        if re.search(r'\b(IT[5-7]|H[5-7]|±0\.00[1-5])\b', lower_name):
            return True

        return False

    def version_management(self, drawing_name: str,
                           action: str = "get",
                           new_version: str = None) -> dict:
        """版本管理

        Args:
            drawing_name: 图纸名称
            action: 操作 (get/upgrade)
            new_version: 新版本号
        """
        for drawing in self._drawings:
            if drawing.name == drawing_name:
                if action == "get":
                    return {
                        "name": drawing.name,
                        "version": drawing.version,
                        "updated_at": drawing.updated_at
                    }
                elif action == "upgrade" and new_version:
                    # 修正(P1-21): 先保存旧版本号，再更新，避免previous_version恒等于new_version
                    old_version = drawing.version
                    drawing.version = new_version
                    drawing.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    self._save_drawings()
                    return {
                        "name": drawing.name,
                        "version": drawing.version,
                        "previous_version": old_version,  # 修正: 使用保存的旧版本号
                        "updated_at": drawing.updated_at
                    }

        return {"name": drawing_name, "version": "1.0", "status": "new"}

    # ------------------------------------------------------------------
    # 数据持久化
    # ------------------------------------------------------------------

    def _load_drawings(self) -> None:
        """从JSON文件加载图纸数据"""
        if not os.path.exists(self._data_file):
            return
        try:
            with open(self._data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            for item in data:
                drawing = DrawingInfo(
                    name=item.get("name", ""),
                    drawing_type=item.get("drawing_type", "零件图"),
                    description=item.get("description", ""),
                    version=item.get("version", "1.0"),
                    created_at=item.get("created_at", ""),
                    updated_at=item.get("updated_at", ""),
                    is_wear_part=item.get("is_wear_part", False),
                    is_high_speed=item.get("is_high_speed", False),
                    category=item.get("category", "其他"),
                    file_path=item.get("file_path", ""),
                    file_size=item.get("file_size", 0),
                    last_modified=item.get("last_modified", ""),
                    thumbnail=item.get("thumbnail", ""),
                )
                self._drawings.append(drawing)
        except Exception as e:
            logger.warning(f"图纸数据JSON解析失败: {e}")

    def _save_drawings(self) -> None:
        """保存图纸数据到JSON文件"""
        try:
            data = [asdict(d) for d in self._drawings]
            with open(self._data_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            logger.exception("图纸数据保存失败")