import psutil
import os
from typing import Dict, Optional, Tuple
from backend.utils.command import run_command


class ProcessMonitor:
    def __init__(self):
        self._process_cache: Dict[str, psutil.Process] = {}
    
    def get_process_info(self, executable_path: Optional[str], bundle_id: Optional[str] = None) -> Tuple[Optional[int], float, float, bool]:
        if not executable_path and not bundle_id:
            return None, 0.0, 0.0, False
        
        pid = None
        cpu_percent = 0.0
        memory_mb = 0.0
        running = False
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'exe', 'cmdline', 'cpu_percent', 'memory_info']):
                try:
                    proc_exe = proc.info.get('exe')
                    proc_cmdline = proc.info.get('cmdline', []) or []
                    proc_name = proc.info.get('name', '')
                    
                    matches = False
                    
                    if executable_path and proc_exe and os.path.normpath(proc_exe) == os.path.normpath(executable_path):
                        matches = True
                    
                    if not matches and executable_path:
                        exe_base = os.path.basename(executable_path)
                        if exe_base and (proc_name == exe_base or exe_base in proc_cmdline):
                            matches = True
                    
                    if not matches and bundle_id:
                        try:
                            code, output, _ = run_command(f'ps -eo pid,comm | grep -i "{bundle_id.split(".")[-1]}" 2>/dev/null | head -1')
                            if code == 0 and output.strip():
                                parts = output.strip().split()
                                if parts and parts[0].isdigit():
                                    if int(parts[0]) == proc.pid:
                                        matches = True
                        except:
                            pass
                    
                    if matches:
                        pid = proc.pid
                        running = True
                        
                        try:
                            proc.cpu_percent(interval=0.1)
                            cpu_percent = proc.cpu_percent(interval=0.1)
                        except:
                            cpu_percent = proc.info.get('cpu_percent', 0.0) or 0.0
                        
                        try:
                            mem_info = proc.memory_info()
                            memory_mb = mem_info.rss / 1024 / 1024
                        except:
                            mem_info = proc.info.get('memory_info')
                            if mem_info:
                                memory_mb = mem_info.rss / 1024 / 1024
                        
                        break
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception:
            pass
        
        return pid, cpu_percent, memory_mb, running
    
    def get_process_by_pid(self, pid: int) -> Optional[psutil.Process]:
        try:
            return psutil.Process(pid)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None
    
    def get_all_processes(self) -> list:
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'exe', 'cpu_percent', 'memory_info']):
            try:
                mem_info = proc.info.get('memory_info')
                memory_mb = mem_info.rss / 1024 / 1024 if mem_info else 0.0
                processes.append({
                    'pid': proc.pid,
                    'name': proc.info.get('name'),
                    'exe': proc.info.get('exe'),
                    'cpu_percent': proc.info.get('cpu_percent', 0.0) or 0.0,
                    'memory_mb': round(memory_mb, 2)
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return processes


_process_monitor = ProcessMonitor()


def get_process_monitor() -> ProcessMonitor:
    return _process_monitor
