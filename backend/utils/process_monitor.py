import psutil
import os
from typing import Dict, Optional, Tuple, List
from backend.utils.command import run_command


class ProcessMonitor:
    def __init__(self):
        self._processes_cache: List[dict] = []
        self._last_cache_time: float = 0
        self._cache_ttl: float = 5.0
    
    def _refresh_process_cache(self):
        import time
        current_time = time.time()
        
        if current_time - self._last_cache_time < self._cache_ttl and self._processes_cache:
            return
        
        processes = []
        try:
            for proc in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
                try:
                    info = {
                        'pid': proc.pid,
                        'name': proc.info.get('name', ''),
                        'exe': proc.info.get('exe', ''),
                        'cmdline': proc.info.get('cmdline', []) or []
                    }
                    processes.append(info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception:
            pass
        
        self._processes_cache = processes
        self._last_cache_time = current_time
    
    def get_process_info(self, executable_path: Optional[str], bundle_id: Optional[str] = None) -> Tuple[Optional[int], float, float, bool]:
        if not executable_path and not bundle_id:
            return None, 0.0, 0.0, False
        
        self._refresh_process_cache()
        
        pid = None
        cpu_percent = 0.0
        memory_mb = 0.0
        running = False
        
        try:
            exe_basename = os.path.basename(executable_path) if executable_path else None
            norm_exe_path = os.path.normpath(executable_path) if executable_path else None
            
            for proc_info in self._processes_cache:
                proc_exe = proc_info.get('exe', '')
                proc_cmdline = proc_info.get('cmdline', [])
                proc_name = proc_info.get('name', '')
                
                matches = False
                
                if norm_exe_path and proc_exe and os.path.normpath(proc_exe) == norm_exe_path:
                    matches = True
                
                if not matches and exe_basename:
                    if proc_name == exe_basename or exe_basename in proc_cmdline:
                        matches = True
                
                if matches:
                    pid = proc_info['pid']
                    running = True
                    
                    try:
                        proc = psutil.Process(pid)
                        cpu_percent = proc.cpu_percent()
                        mem_info = proc.memory_info()
                        memory_mb = mem_info.rss / 1024 / 1024
                    except:
                        pass
                    
                    break
                        
        except Exception:
            pass
        
        return pid, cpu_percent, memory_mb, running
    
    def get_process_by_pid(self, pid: int) -> Optional[psutil.Process]:
        try:
            return psutil.Process(pid)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None
    
    def get_all_processes(self) -> list:
        self._refresh_process_cache()
        return self._processes_cache
    
    def force_refresh(self):
        self._last_cache_time = 0
        self._refresh_process_cache()


_process_monitor = ProcessMonitor()


def get_process_monitor() -> ProcessMonitor:
    return _process_monitor
