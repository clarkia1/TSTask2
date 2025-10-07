from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional

@dataclass
class Item:
    title: str
    type: str
    fields: Dict[str, Any] = field(default_factory=dict)
    children: List["Item"] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "type": self.type,
            "fields": self.fields,
            "children": [c.to_dict() for c in self.children],
        }

@dataclass
class ExportBundle:
    items: List[Item]
    types: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "types": self.types,
            "items": [i.to_dict() for i in self.items],
        }
