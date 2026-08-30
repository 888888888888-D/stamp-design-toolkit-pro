"""导航蓝图 —— /api/nav

导出 app.nav_config 中的 PRO_NAV_CONFIG 与 _STANDALONE_NAV_ITEMS，
作为前后端共享的单一导航数据源。
"""

from __future__ import annotations

import logging

from flask import Blueprint

from webapp.response import fail, ok

logger = logging.getLogger(__name__)
bp = Blueprint("nav", __name__)


@bp.route("/nav", methods=["GET"])
def get_nav():
    try:
        from app.nav_config import (
            _STANDALONE_NAV_ITEMS,
            NAV_ITEMS,
            PAGE_NAMES,
            PRO_NAV_CONFIG,
        )
        return ok({
            "groups": PRO_NAV_CONFIG,
            "standalone": _STANDALONE_NAV_ITEMS,
            "items": NAV_ITEMS,
            "page_names": PAGE_NAMES,
        })
    except Exception:
        logger.exception("获取导航失败")
        return fail("获取导航失败", 500)
