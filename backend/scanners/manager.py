import os
import plistlib
from typing import List, Dict, Optional, Tuple
from .base_scanner import BaseScanner
from .launch_agents_scanner import LaunchAgentsScanner
from .launch_daemons_scanner import LaunchDaemonsScanner
from .login_items_scanner import LoginItemsScanner
from .helper_tools_scanner import HelperToolsScanner
from backend.models.startup_item import StartupItem, StartupItemType
from backend.utils.command import run_command, run_command_as_root


class StartupItemManager:
    def __init__(self):
        self.scanners: List[BaseScanner] = [
            LaunchAgentsScanner(),
            LaunchDaemonsScanner(),
            LoginItemsScanner(),
            HelperToolsScanner()
        ]
        self._items_cache: Dict[str, StartupItem] = {}
        self._deep_scanned_ids: set = set()
    
    def scan_all(self, refresh: bool = False, deep_scan: bool = False) -> List[StartupItem]:
        if not refresh and self._items_cache:
            return list(self._items_cache.values())
        
        all_items: List[StartupItem] = []
        
        for scanner in self.scanners:
            try:
                items = scanner.scan()
                all_items.extend(items)
            except Exception as e:
                print(f"Scanner {scanner.__class__.__name__} failed: {e}")
                continue
        
        seen_ids = set()
        unique_items = []
        for item in all_items:
            if item.id not in seen_ids:
                seen_ids.add(item.id)
                unique_items.append(item)
                self._items_cache[item.id] = item
        
        if deep_scan:
            self._deep_scan_items(unique_items)
        
        return unique_items
    
    def _deep_scan_items(self, items: List[StartupItem]):
        for item in items:
            if item.id not in self._deep_scanned_ids:
                try:
                    for scanner in self.scanners:
                        scanner.enrich_item_deep(item)
                    self._deep_scanned_ids.add(item.id)
                except Exception:
                    pass
    
    def get_by_id(self, item_id: str, deep_scan: bool = True) -> Optional[StartupItem]:
        item = self._items_cache.get(item_id)
        
        if item and deep_scan and item.id not in self._deep_scanned_ids:
            try:
                for scanner in self.scanners:
                    scanner.enrich_item_deep(item)
                self._deep_scanned_ids.add(item.id)
            except Exception:
                pass
        
        return item
    
    def get_by_type(self, item_type: StartupItemType) -> List[StartupItem]:
        return [item for item in self.scan_all() if item.type == item_type]
    
    def disable_item(self, item_id: str) -> Tuple[bool, str]:
        item = self.get_by_id(item_id, deep_scan=False)
        if not item:
            return False, "Item not found"
        
        if item.type in [StartupItemType.LAUNCH_AGENT, StartupItemType.LAUNCH_DAEMON]:
            return self._disable_launchd_item(item)
        elif item.type == StartupItemType.LOGIN_ITEM:
            return self._disable_login_item(item)
        elif item.type == StartupItemType.HELPER_TOOL:
            return self._disable_helper_tool(item)
        
        return False, "Unsupported item type"
    
    def enable_item(self, item_id: str) -> Tuple[bool, str]:
        item = self.get_by_id(item_id, deep_scan=False)
        if not item:
            return False, "Item not found"
        
        if item.type in [StartupItemType.LAUNCH_AGENT, StartupItemType.LAUNCH_DAEMON]:
            return self._enable_launchd_item(item)
        elif item.type == StartupItemType.LOGIN_ITEM:
            return self._enable_login_item(item)
        elif item.type == StartupItemType.HELPER_TOOL:
            return self._enable_helper_tool(item)
        
        return False, "Unsupported item type"
    
    def _disable_launchd_item(self, item: StartupItem) -> Tuple[bool, str]:
        if not item.plist_path or not os.path.exists(item.plist_path):
            return False, "Plist file not found"
        
        try:
            with open(item.plist_path, 'rb') as f:
                plist_data = plistlib.load(f)
            
            plist_data['Disabled'] = True
            
            needs_sudo = "/System/" in item.plist_path or "/Library/LaunchDaemons" in item.plist_path
            
            if needs_sudo:
                tmp_path = f"/tmp/{os.path.basename(item.plist_path)}"
                with open(tmp_path, 'wb') as f:
                    plistlib.dump(plist_data, f)
                
                code, _, error = run_command_as_root(
                    f"mv {tmp_path} {item.plist_path}"
                )
                if code != 0:
                    return False, f"Permission denied: {error}"
            else:
                with open(item.plist_path, 'wb') as f:
                    plistlib.dump(plist_data, f)
            
            if item.bundle_id:
                run_command(f"launchctl unload {item.plist_path} 2>/dev/null", shell=True)
            
            item.disabled = True
            item.enabled = False
            
            return True, "Item disabled successfully"
            
        except Exception as e:
            return False, str(e)
    
    def _enable_launchd_item(self, item: StartupItem) -> Tuple[bool, str]:
        if not item.plist_path or not os.path.exists(item.plist_path):
            return False, "Plist file not found"
        
        try:
            with open(item.plist_path, 'rb') as f:
                plist_data = plistlib.load(f)
            
            plist_data['Disabled'] = False
            
            needs_sudo = "/System/" in item.plist_path or "/Library/LaunchDaemons" in item.plist_path
            
            if needs_sudo:
                tmp_path = f"/tmp/{os.path.basename(item.plist_path)}"
                with open(tmp_path, 'wb') as f:
                    plistlib.dump(plist_data, f)
                
                code, _, error = run_command_as_root(
                    f"mv {tmp_path} {item.plist_path}"
                )
                if code != 0:
                    return False, f"Permission denied: {error}"
            else:
                with open(item.plist_path, 'wb') as f:
                    plistlib.dump(plist_data, f)
            
            if item.bundle_id:
                run_command(f"launchctl load {item.plist_path} 2>/dev/null", shell=True)
            
            item.disabled = False
            item.enabled = True
            
            return True, "Item enabled successfully"
            
        except Exception as e:
            return False, str(e)
    
    def _disable_login_item(self, item: StartupItem) -> Tuple[bool, str]:
        try:
            script = f'''
            tell application "System Events"
                set loginItems to get every login item
                repeat with loginItem in loginItems
                    if name of loginItem is "{item.name}" then
                        set hidden of loginItem to true
                    end if
                end repeat
            end tell
            '''
            code, _, error = run_command(f"osascript -e '{script}'", shell=True)
            if code != 0:
                return False, f"AppleScript failed: {error}"
            
            item.disabled = True
            item.enabled = False
            
            return True, "Login item disabled successfully"
        except Exception as e:
            return False, str(e)
    
    def _enable_login_item(self, item: StartupItem) -> Tuple[bool, str]:
        try:
            script = f'''
            tell application "System Events"
                set loginItems to get every login item
                repeat with loginItem in loginItems
                    if name of loginItem is "{item.name}" then
                        set hidden of loginItem to false
                    end if
                end repeat
            end tell
            '''
            code, _, error = run_command(f"osascript -e '{script}'", shell=True)
            if code != 0:
                return False, f"AppleScript failed: {error}"
            
            item.disabled = False
            item.enabled = True
            
            return True, "Login item enabled successfully"
        except Exception as e:
            return False, str(e)
    
    def _disable_helper_tool(self, item: StartupItem) -> Tuple[bool, str]:
        if item.plist_path and os.path.exists(item.plist_path):
            return self._disable_launchd_item(item)
        
        try:
            if item.executable_path and os.path.exists(item.executable_path):
                if "/System/" in item.executable_path:
                    return False, "Cannot disable system helper tool"
                
                backup_path = item.executable_path + ".disabled"
                if not os.path.exists(backup_path):
                    code, _, error = run_command_as_root(
                        f"mv {item.executable_path} {backup_path}"
                    )
                    if code != 0:
                        return False, f"Permission denied: {error}"
                
                item.disabled = True
                item.enabled = False
                
                return True, "Helper tool disabled successfully"
        except Exception as e:
            return False, str(e)
        
        return False, "Cannot disable this helper tool"
    
    def _enable_helper_tool(self, item: StartupItem) -> Tuple[bool, str]:
        if item.plist_path and os.path.exists(item.plist_path):
            return self._enable_launchd_item(item)
        
        try:
            if item.executable_path:
                backup_path = item.executable_path + ".disabled"
                if os.path.exists(backup_path):
                    code, _, error = run_command_as_root(
                        f"mv {backup_path} {item.executable_path}"
                    )
                    if code != 0:
                        return False, f"Permission denied: {error}"
                    
                    item.disabled = False
                    item.enabled = True
                    
                    return True, "Helper tool enabled successfully"
        except Exception as e:
            return False, str(e)
        
        return False, "Cannot enable this helper tool"
    
    def refresh_process_info(self, item: StartupItem) -> StartupItem:
        from backend.utils.process_monitor import get_process_monitor
        monitor = get_process_monitor()
        
        pid, cpu, memory, running = monitor.get_process_info(
            item.executable_path, item.bundle_id
        )
        item.pid = pid
        item.cpu_percent = cpu
        item.memory_mb = memory
        item.running = running
        
        return item
    
    def get_statistics(self) -> dict:
        items = self.scan_all()
        
        stats = {
            "total": len(items),
            "by_type": {},
            "by_signature": {},
            "by_running": {
                "running": 0,
                "stopped": 0
            },
            "by_impact": {
                "high": 0,
                "medium": 0,
                "low": 0
            },
            "enabled": 0,
            "disabled": 0
        }
        
        for item in items:
            type_key = item.type.value
            stats["by_type"][type_key] = stats["by_type"].get(type_key, 0) + 1
            
            sig_key = item.signature_status.value
            stats["by_signature"][sig_key] = stats["by_signature"].get(sig_key, 0) + 1
            
            if item.running:
                stats["by_running"]["running"] += 1
            else:
                stats["by_running"]["stopped"] += 1
            
            stats["by_impact"][item.impact_level] = stats["by_impact"].get(item.impact_level, 0) + 1
            
            if item.enabled:
                stats["enabled"] += 1
            else:
                stats["disabled"] += 1
        
        return stats


_startup_manager = StartupItemManager()


def get_startup_manager() -> StartupItemManager:
    return _startup_manager
