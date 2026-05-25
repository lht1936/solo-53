import os
import re
from typing import Tuple
from backend.models.startup_item import StartupItem, StartupItemType, SignatureStatus


IMPACT_KEYWORDS = {
    "high": [
        "update", "sync", "cloud", "backup", "antivirus", "security",
        "firewall", "vpn", "networkfilter", "kext", "driver", "daemon",
        "system", "launchd", "core", "service", "helper"
    ],
    "medium": [
        "menu", "status", "notifier", "notification", "agent",
        "tracker", "watcher", "monitor", "scan", "auto",
        "check", "refresh", "upload", "download"
    ],
    "low": [
        "quicklook", "spotlight", "mdworker", "icon", "cache",
        "thumbnail", "preview", "extension", "plugin"
    ]
}

IMPACT_DESCRIPTIONS = {
    StartupItemType.LAUNCH_AGENT: {
        "low": "用户级代理程序，禁用后可能影响该应用的部分后台功能。",
        "medium": "用户级代理程序，禁用后可能导致应用的通知、同步或后台更新功能失效。",
        "high": "重要的用户级代理程序，禁用后可能导致关联应用无法正常运行或系统功能异常。"
    },
    StartupItemType.LAUNCH_DAEMON: {
        "low": "系统级守护进程，禁用后对系统运行影响较小。",
        "medium": "系统级守护进程，禁用后可能影响某些系统服务或第三方软件的核心功能。",
        "high": "关键的系统级守护进程，禁用后可能导致严重的系统稳定性问题或安全功能失效。"
    },
    StartupItemType.LOGIN_ITEM: {
        "low": "登录启动项，禁用后仅影响该应用的自动启动功能。",
        "medium": "登录启动项，禁用后可能需要手动启动应用才能使用其功能。",
        "high": "重要的登录启动项，禁用后可能影响系统安全性或关键应用的后台功能。"
    },
    StartupItemType.HELPER_TOOL: {
        "low": "辅助工具，禁用后仅影响特定应用的高级功能。",
        "medium": "辅助工具，禁用后可能导致关联应用无法正常完成某些操作。",
        "high": "关键的辅助工具，禁用后可能导致关联应用核心功能失效或系统异常。"
    }
}


class ImpactAnalyzer:
    @staticmethod
    def analyze(item: StartupItem) -> Tuple[str, str]:
        name = (item.name or "").lower()
        executable = (item.executable_path or "").lower()
        description = (item.description or "").lower()
        bundle_id = (item.bundle_id or "").lower()
        
        combined_text = f"{name} {executable} {description} {bundle_id}"
        
        score = 0
        matched_high = []
        matched_medium = []
        matched_low = []
        
        for keyword in IMPACT_KEYWORDS["high"]:
            if keyword in combined_text:
                score += 3
                matched_high.append(keyword)
        
        for keyword in IMPACT_KEYWORDS["medium"]:
            if keyword in combined_text:
                score += 2
                matched_medium.append(keyword)
        
        for keyword in IMPACT_KEYWORDS["low"]:
            if keyword in combined_text:
                score += 1
                matched_low.append(keyword)
        
        if item.keep_alive:
            score += 2
        
        if item.run_at_load:
            score += 2
        
        if item.signature_status == SignatureStatus.NOT_SIGNED:
            score += 2
        
        if item.signature_status == SignatureStatus.INVALID:
            score += 3
        
        if item.type == StartupItemType.LAUNCH_DAEMON:
            score += 2
        
        if item.start_interval and item.start_interval < 300:
            score += 1
        
        if item.watch_paths and len(item.watch_paths) > 0:
            score += 1
        
        if score >= 7:
            impact_level = "high"
        elif score >= 4:
            impact_level = "medium"
        else:
            impact_level = "low"
        
        descriptions = IMPACT_DESCRIPTIONS.get(item.type, {})
        base_description = descriptions.get(impact_level, "禁用后可能影响关联应用的功能。")
        
        extra_info = []
        
        if matched_high:
            extra_info.append(f"检测到高风险关键词: {', '.join(matched_high)}")
        
        if matched_medium:
            extra_info.append(f"检测到中风险关键词: {', '.join(matched_medium)}")
        
        if item.keep_alive:
            extra_info.append("该进程配置为持续运行")
        
        if item.run_at_load:
            extra_info.append("该服务在加载时自动运行")
        
        if item.signature_status == SignatureStatus.NOT_SIGNED:
            extra_info.append("警告：该可执行文件未签名")
        
        if item.signature_status == SignatureStatus.INVALID:
            extra_info.append("警告：该可执行文件签名无效，可能已被篡改")
        
        if item.watch_paths:
            extra_info.append(f"监视 {len(item.watch_paths)} 个路径的变化")
        
        if item.start_interval:
            interval = item.start_interval
            if interval < 60:
                freq = f"{interval}秒"
            elif interval < 3600:
                freq = f"{interval//60}分钟"
            else:
                freq = f"{interval//3600}小时"
            extra_info.append(f"每 {freq} 自动运行一次")
        
        impact_description = base_description
        if extra_info:
            impact_description += " " + "；".join(extra_info) + "。"
        
        return impact_level, impact_description
    
    @staticmethod
    def get_dependencies(item: StartupItem) -> list:
        deps = []
        
        if item.watch_paths:
            for path in item.watch_paths:
                if "/Library/" in path or "/System/" in path:
                    deps.append(f"监视: {path}")
        
        if item.program_arguments:
            for arg in item.program_arguments:
                if arg.startswith("/") and os.path.exists(arg) and arg != item.executable_path:
                    deps.append(f"依赖: {arg}")
        
        return deps
