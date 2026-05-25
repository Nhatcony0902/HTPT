"""Quản lý nhóm chat — state local, fan-out từ sender."""
from __future__ import annotations
import uuid
from typing import Dict, List, Set

class GroupManager:
    def __init__(self, local_id: str):
        self.local_id = local_id
        self._groups: Dict[str, dict] = {}

    def create_group(self, name: str, members: List[str]) -> str:
        gid = str(uuid.uuid4())[:8]
        member_set = set(members)
        member_set.add(self.local_id)
        self._groups[gid] = {"name": name, "members": member_set}
        return gid

    def add_group(self, group_id: str, name: str, members: List[str]) -> None:
        self._groups[group_id] = {"name": name, "members": set(members)}

    def get_group(self, group_id: str) -> dict | None:
        return self._groups.get(group_id)

    def list_groups(self) -> list:
        return [{"group_id": gid, "name": g["name"], "members": sorted(g["members"])} for gid, g in self._groups.items()]

    def members_except_self(self, group_id: str) -> List[str]:
        g = self._groups.get(group_id)
        if not g:
            return []
        return [m for m in g["members"] if m != self.local_id]
