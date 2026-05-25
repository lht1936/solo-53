import os
import plistlib
from typing import List, Optional
from .base_scanner import BaseScanner
from backend.models.startup_item import StartupItem, StartupItemType
from backend.utils.command import run_command, parse_plist_value


class LoginItemsScanner(BaseScanner):
    def __init__(self):
        super().__init__(StartupItemType.LOGIN_ITEM)
    
    def scan(self) -> List[StartupItem]:
        items = []
        items.extend(self._scan_login_items_plist())
        items.extend(self._scan_launchservices_login_items())
        return items
    
    def _scan_login_items_plist(self) -> List[StartupItem]:
        results = []
        plist_paths = [
            os.path.expanduser("~/Library/Preferences/com.apple.loginitems.plist"),
            "/Library/Preferences/com.apple.loginitems.plist"
        ]
        
        for plist_path in plist_paths:
            if not os.path.exists(plist_path):
                continue
            
            try:
                plist_data = self._read_plist(plist_path)
                if not plist_data:
                    continue
                
                session_items = plist_data.get("SessionItems", {})
                custom_list_items = session_items.get("CustomListItems", [])
                
                for item in custom_list_items:
                    try:
                        name = item.get("Name", "")
                        path = item.get("Path", "")
                        
                        if not name and not path:
                            continue
                        
                        executable = path
                        if path.endswith(".app"):
                            executable = os.path.join(path, "Contents/MacOS")
                            if os.path.exists(executable):
                                for f in os.listdir(executable):
                                    executable = os.path.join(executable, f)
                                    break
                        
                        startup_item = StartupItem(
                            id=self._generate_id(self.item_type.value, name, path),
                            name=name or os.path.basename(path),
                            type=self.item_type,
                            plist_path=plist_path,
                            executable_path=executable if os.path.exists(executable) else None,
                            source_app_path=path if path.endswith(".app") else None,
                            source_app=os.path.basename(path).replace(".app", "") if path.endswith(".app") else None
                        )
                        
                        startup_item = self._enrich_item(startup_item)
                        results.append(startup_item)
                        
                    except Exception:
                        continue
                        
            except Exception:
                continue
        
        return results
    
    def _scan_launchservices_login_items(self) -> List[StartupItem]:
        results = []
        
        code, output, error = run_command(
            'osascript -e \'tell application "System Events" to get the name, path, hidden of every login item\' 2>/dev/null',
            shell=True
        )
        
        if code != 0 or not output.strip():
            return results
        
        try:
            lines = output.strip().split("\n")
            for line in lines:
                parts = line.split(", ")
                if len(parts) >= 2:
                    name = parts[0].strip()
                    path = parts[1].strip().strip('"')
                    
                    if not name or not path:
                        continue
                    
                    executable = None
                    if path.endswith(".app") and os.path.exists(path):
                        macos_dir = os.path.join(path, "Contents/MacOS")
                        if os.path.exists(macos_dir):
                            for f in os.listdir(macos_dir):
                                executable = os.path.join(macos_dir, f)
                                break
                    
                    startup_item = StartupItem(
                        id=self._generate_id(self.item_type.value, name, path),
                        name=name,
                        type=self.item_type,
                        executable_path=executable,
                        source_app_path=path,
                        source_app=name
                    )
                    
                    startup_item = self._enrich_item(startup_item)
                    results.append(startup_item)
                    
        except Exception:
            pass
        
        return results
