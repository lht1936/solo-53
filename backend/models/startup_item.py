from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, List


class StartupItemType(Enum):
    LAUNCH_AGENT = "LaunchAgent"
    LAUNCH_DAEMON = "LaunchDaemon"
    LOGIN_ITEM = "LoginItem"
    HELPER_TOOL = "HelperTool"


class SignatureStatus(Enum):
    VALID = "Valid"
    INVALID = "Invalid"
    NOT_SIGNED = "Not Signed"
    UNKNOWN = "Unknown"
    APPLE_SIGNED = "Apple Signed"
    DEVELOPER_SIGNED = "Developer Signed"


@dataclass
class StartupItem:
    id: str
    name: str
    type: StartupItemType
    plist_path: Optional[str] = None
    executable_path: Optional[str] = None
    bundle_id: Optional[str] = None
    source_app: Optional[str] = None
    source_app_path: Optional[str] = None
    enabled: bool = True
    disabled: bool = False
    
    signature_status: SignatureStatus = SignatureStatus.UNKNOWN
    signature_details: Optional[str] = None
    signing_authority: Optional[str] = None
    team_identifier: Optional[str] = None
    
    pid: Optional[int] = None
    cpu_percent: float = 0.0
    memory_mb: float = 0.0
    running: bool = False
    
    impact_description: str = ""
    impact_level: str = "low"
    dependencies: List[str] = field(default_factory=list)
    
    description: Optional[str] = None
    program_arguments: List[str] = field(default_factory=list)
    watch_paths: List[str] = field(default_factory=list)
    start_interval: Optional[int] = None
    run_at_load: bool = False
    keep_alive: bool = False
    
    @property
    def type_display(self) -> str:
        return self.type.value
    
    @property
    def signature_display(self) -> str:
        return self.signature_status.value
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type.value,
            "type_display": self.type_display,
            "plist_path": self.plist_path,
            "executable_path": self.executable_path,
            "bundle_id": self.bundle_id,
            "source_app": self.source_app,
            "source_app_path": self.source_app_path,
            "enabled": self.enabled,
            "disabled": self.disabled,
            "signature_status": self.signature_status.value,
            "signature_display": self.signature_display,
            "signature_details": self.signature_details,
            "signing_authority": self.signing_authority,
            "team_identifier": self.team_identifier,
            "pid": self.pid,
            "cpu_percent": round(self.cpu_percent, 2),
            "memory_mb": round(self.memory_mb, 2),
            "running": self.running,
            "impact_description": self.impact_description,
            "impact_level": self.impact_level,
            "dependencies": self.dependencies,
            "description": self.description,
            "program_arguments": self.program_arguments,
            "watch_paths": self.watch_paths,
            "start_interval": self.start_interval,
            "run_at_load": self.run_at_load,
            "keep_alive": self.keep_alive
        }
