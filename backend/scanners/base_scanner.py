import os
import glob
import hashlib
import plistlib
from typing import List, Optional
from abc import ABC, abstractmethod

from backend.models.startup_item import StartupItem, StartupItemType
from backend.utils.command import find_owner_app, parse_plist_value
from backend.utils.signature import verify_signature
from backend.utils.process_monitor import get_process_monitor
from backend.utils.impact_analyzer import ImpactAnalyzer


class BaseScanner(ABC):
    def __init__(self, item_type: StartupItemType):
        self.item_type = item_type
        self.process_monitor = get_process_monitor()
    
    @abstractmethod
    def scan(self) -> List[StartupItem]:
        pass
    
    def _generate_id(self, *parts: str) -> str:
        combined = "_".join([str(p) for p in parts if p])
        return hashlib.md5(combined.encode()).hexdigest()[:16]
    
    def _read_plist(self, plist_path: str) -> Optional[dict]:
        if not os.path.exists(plist_path):
            return None
        
        try:
            with open(plist_path, 'rb') as f:
                data = plistlib.load(f)
            return parse_plist_value(data)
        except Exception:
            try:
                import biplist
                data = biplist.readPlist(plist_path)
                return parse_plist_value(data)
            except Exception:
                return None
    
    def _get_executable_from_plist(self, plist_data: dict) -> Optional[str]:
        if not plist_data:
            return None
        
        program = plist_data.get("Program")
        if program:
            return program
        
        program_args = plist_data.get("ProgramArguments", [])
        if program_args and isinstance(program_args, list) and len(program_args) > 0:
            return program_args[0]
        
        return None
    
    def _enrich_item(self, item: StartupItem, plist_data: Optional[dict] = None, deep_scan: bool = False) -> StartupItem:
        if plist_data:
            item.description = plist_data.get("Label") or plist_data.get("BundleIdentifier")
            item.bundle_id = plist_data.get("BundleIdentifier") or plist_data.get("Label")
            
            program_args = plist_data.get("ProgramArguments", [])
            if isinstance(program_args, list):
                item.program_arguments = program_args
            
            watch_paths = plist_data.get("WatchPaths", [])
            if isinstance(watch_paths, list):
                item.watch_paths = watch_paths
            
            item.start_interval = plist_data.get("StartInterval")
            item.run_at_load = bool(plist_data.get("RunAtLoad", False))
            item.keep_alive = bool(plist_data.get("KeepAlive", False))
            item.disabled = bool(plist_data.get("Disabled", False))
            item.enabled = not item.disabled
        
        if deep_scan and item.executable_path and os.path.exists(item.executable_path):
            app_name, app_path = find_owner_app(item.executable_path)
            if app_name:
                item.source_app = app_name
            if app_path:
                item.source_app_path = app_path
            
            sig_status, sig_details, signing_auth, team_id = verify_signature(item.executable_path)
            item.signature_status = sig_status
            item.signature_details = sig_details
            item.signing_authority = signing_auth
            item.team_identifier = team_id
        
        pid, cpu, memory, running = self.process_monitor.get_process_info(
            item.executable_path, item.bundle_id
        )
        item.pid = pid
        item.cpu_percent = cpu
        item.memory_mb = memory
        item.running = running
        
        impact_level, impact_description = ImpactAnalyzer.analyze(item)
        item.impact_level = impact_level
        item.impact_description = impact_description
        item.dependencies = ImpactAnalyzer.get_dependencies(item)
        
        return item
    
    def enrich_item_deep(self, item: StartupItem) -> StartupItem:
        if item.executable_path and os.path.exists(item.executable_path):
            app_name, app_path = find_owner_app(item.executable_path)
            if app_name:
                item.source_app = app_name
            if app_path:
                item.source_app_path = app_path
            
            sig_status, sig_details, signing_auth, team_id = verify_signature(item.executable_path)
            item.signature_status = sig_status
            item.signature_details = sig_details
            item.signing_authority = signing_auth
            item.team_identifier = team_id
        
        return item
