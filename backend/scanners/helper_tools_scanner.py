import os
import glob
from typing import List
from .base_scanner import BaseScanner
from backend.models.startup_item import StartupItem, StartupItemType


class HelperToolsScanner(BaseScanner):
    def __init__(self):
        super().__init__(StartupItemType.HELPER_TOOL)
    
    def scan(self) -> List[StartupItem]:
        items = []
        
        helper_paths = [
            "/Library/PrivilegedHelperTools",
            "/Library/LaunchDaemons",
            os.path.expanduser("~/Library/Application Support")
        ]
        
        found_executables = {}
        
        for helper_path in helper_paths:
            if not os.path.exists(helper_path):
                continue
            
            if helper_path == "/Library/PrivilegedHelperTools":
                for entry in os.listdir(helper_path):
                    full_path = os.path.join(helper_path, entry)
                    if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                        found_executables[entry] = full_path
            
            elif helper_path == "/Library/LaunchDaemons":
                plist_files = glob.glob(os.path.join(helper_path, "*.plist"))
                for plist_file in plist_files:
                    try:
                        plist_data = self._read_plist(plist_file)
                        if plist_data:
                            label = plist_data.get("Label", "")
                            executable = self._get_executable_from_plist(plist_data)
                            
                            if label and "helper" in label.lower() and executable:
                                if os.path.exists(executable):
                                    found_executables[label] = executable
                    except:
                        continue
            
            else:
                for root, dirs, files in os.walk(helper_path):
                    for file in files:
                        if "helper" in file.lower() and not file.endswith(".plist"):
                            full_path = os.path.join(root, file)
                            if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                                found_executables[file] = full_path
                    if len(found_executables) > 50:
                        break
                    if "/.Trash/" in root or "/Cache/" in root:
                        dirs[:] = []
        
        for name, executable_path in found_executables.items():
            try:
                plist_path = self._find_associated_plist(executable_path, name)
                plist_data = self._read_plist(plist_path) if plist_path else None
                
                item = StartupItem(
                    id=self._generate_id(self.item_type.value, name, executable_path),
                    name=name,
                    type=self.item_type,
                    plist_path=plist_path,
                    executable_path=executable_path
                )
                
                item = self._enrich_item(item, plist_data)
                items.append(item)
                
            except Exception:
                continue
        
        return items
    
    def _find_associated_plist(self, executable_path: str, name: str) -> str | None:
        plist_search_paths = [
            "/Library/LaunchDaemons",
            "/Library/LaunchAgents",
            os.path.expanduser("~/Library/LaunchAgents"),
            "/System/Library/LaunchDaemons",
            "/System/Library/LaunchAgents"
        ]
        
        for search_path in plist_search_paths:
            if not os.path.exists(search_path):
                continue
            
            for plist_file in glob.glob(os.path.join(search_path, "*.plist")):
                plist_name = os.path.basename(plist_file).lower()
                if name.lower() in plist_name:
                    return plist_file
                
                try:
                    plist_data = self._read_plist(plist_file)
                    if plist_data:
                        exe = self._get_executable_from_plist(plist_data)
                        if exe and exe == executable_path:
                            return plist_file
                except:
                    continue
        
        return None
