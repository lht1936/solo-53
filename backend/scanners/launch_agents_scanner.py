import os
import glob
from typing import List
from .base_scanner import BaseScanner
from backend.models.startup_item import StartupItem, StartupItemType


class LaunchAgentsScanner(BaseScanner):
    def __init__(self):
        super().__init__(StartupItemType.LAUNCH_AGENT)
    
    def scan(self) -> List[StartupItem]:
        items = []
        search_paths = [
            "/System/Library/LaunchAgents",
            "/Library/LaunchAgents",
            os.path.expanduser("~/Library/LaunchAgents")
        ]
        
        for search_path in search_paths:
            if not os.path.exists(search_path):
                continue
            
            plist_files = glob.glob(os.path.join(search_path, "*.plist"))
            
            for plist_path in plist_files:
                try:
                    plist_data = self._read_plist(plist_path)
                    if not plist_data:
                        continue
                    
                    label = plist_data.get("Label", "")
                    if not label:
                        continue
                    
                    executable = self._get_executable_from_plist(plist_data)
                    name = os.path.basename(plist_path).replace(".plist", "")
                    
                    item = StartupItem(
                        id=self._generate_id(self.item_type.value, label, plist_path),
                        name=name,
                        type=self.item_type,
                        plist_path=plist_path,
                        executable_path=executable,
                        bundle_id=label
                    )
                    
                    item = self._enrich_item(item, plist_data)
                    items.append(item)
                    
                except Exception as e:
                    continue
        
        return items
