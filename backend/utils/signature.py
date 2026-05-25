import os
import re
from typing import Tuple, Optional
from backend.models.startup_item import SignatureStatus
from backend.utils.command import run_command


def verify_signature(path: Optional[str]) -> Tuple[SignatureStatus, Optional[str], Optional[str], Optional[str]]:
    if not path or not os.path.exists(path):
        return SignatureStatus.UNKNOWN, None, None, None
    
    code, output, error = run_command(f'codesign -dv --verbose=4 "{path}" 2>&1')
    
    if code != 0:
        if "code object is not signed at all" in error or "code object is not signed at all" in output:
            return SignatureStatus.NOT_SIGNED, None, None, None
        return SignatureStatus.INVALID, None, None, None
    
    signing_authority = None
    team_identifier = None
    details = []
    
    for line in output.split("\n"):
        line = line.strip()
        
        if "Authority=" in line:
            authority = line.split("=", 1)[1].strip()
            if signing_authority is None:
                signing_authority = authority
        
        if "TeamIdentifier=" in line:
            team_identifier = line.split("=", 1)[1].strip()
        
        if line.startswith("Identifier="):
            details.append(f"Bundle: {line.split('=', 1)[1]}")
        elif line.startswith("Format="):
            details.append(f"Format: {line.split('=', 1)[1]}")
    
    code2, output2, error2 = run_command(f'codesign -v "{path}" 2>&1')
    if code2 != 0:
        return SignatureStatus.INVALID, "\n".join(details), signing_authority, team_identifier
    
    status = SignatureStatus.VALID
    
    if signing_authority:
        if "Apple Code Signing" in signing_authority or "Apple Inc" in signing_authority:
            status = SignatureStatus.APPLE_SIGNED
        elif "Developer ID Application" in signing_authority or "Developer ID Installer" in signing_authority:
            status = SignatureStatus.DEVELOPER_SIGNED
    
    return status, "\n".join(details) if details else None, signing_authority, team_identifier


def verify_gatekeeper(path: Optional[str]) -> Tuple[bool, Optional[str]]:
    if not path or not os.path.exists(path):
        return False, None
    
    code, output, error = run_command(f'spctl -a -v "{path}" 2>&1')
    
    accepted = code == 0
    assessment = output + error
    
    return accepted, assessment.strip() if assessment.strip() else None
