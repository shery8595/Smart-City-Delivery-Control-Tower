"""Team configuration and universal stamp helper for CS-370 OEL.

Every plot, table, console log, UI screen, and report figure MUST print stamp(MEMBERS).
"""
import sys
from typing import List, Tuple, Optional

# Default Team Members with 4 CMS IDs
MEMBERS: List[Tuple[str, str]] = [
    ("Shehryar", "486677"),
    ("Jamshaid", "457145"),
    ("Danish", "466331"),
    ("Ibrar", "487085")
]

def stamp(members: Optional[List[Tuple[str, str]]] = None) -> str:
    """Return formatted member identification string for all outputs.
    
    Format: 'Name 1 (ID1) | Name 2 (ID2) | Name 3 (ID3)'
    """
    if members is None:
        members = MEMBERS
    return " | ".join(f"{name} ({cms})" for name, cms in members)

def set_members(member_list: List[Tuple[str, str]]) -> None:
    """Dynamically set group members."""
    global MEMBERS
    MEMBERS = member_list

def get_cms_ids() -> List[str]:
    """Return list of CMS IDs."""
    return [cms for _, cms in MEMBERS]

