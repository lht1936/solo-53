import subprocess
import shlex
from typing import Tuple, Optional


def run_command(
    command: str,
    shell: bool = False,
    timeout: int = 30,
    capture_output: bool = True
) -> Tuple[int, str, str]:
    try:
        if shell:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=capture_output,
                text=True,
                timeout=timeout
            )
        else:
            args = shlex.split(command)
            result = subprocess.run(
                args,
                capture_output=capture_output,
                text=True,
                timeout=timeout
            )
        return result.returncode, result.stdout or "", result.stderr or ""
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except Exception as e:
        return -1, "", str(e)


def run_command_as_root(command: str) -> Tuple[int, str, str]:
    return run_command(f"sudo -n {command}", shell=True)


def find_owner_app(executable_path: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    if not executable_path:
        return None, None
    
    path = executable_path
    while path and path != "/":
        if path.endswith(".app"):
            app_name = path.split("/")[-1].replace(".app", "")
            return app_name, path
        path = "/".join(path.split("/")[:-1])
    
    if executable_path:
        code, output, _ = run_command(f"mdls -name kMDItemCFBundleIdentifier -name kMDItemDisplayName -raw \"{executable_path}\" 2>/dev/null")
        if code == 0 and output and output.strip():
            lines = output.strip().split("\n")
            if len(lines) >= 2:
                bundle_id = lines[0].strip() if lines[0].strip() != "(null)" else None
                display_name = lines[1].strip() if len(lines) > 1 and lines[1].strip() != "(null)" else None
                if display_name:
                    return display_name, executable_path
    
    return None, None


def parse_plist_value(value) -> any:
    from datetime import datetime
    if isinstance(value, dict):
        return {k: parse_plist_value(v) for k, v in value.items()}
    elif isinstance(value, list):
        return [parse_plist_value(v) for v in value]
    elif isinstance(value, datetime):
        return value.isoformat()
    elif isinstance(value, bytes):
        return value.hex()
    return value
