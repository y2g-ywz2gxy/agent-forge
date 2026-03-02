from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class TemplateMetadata:
    name: str
    version: str
    scope: str
    description: str


class TemplateRegistry:
    def __init__(self) -> None:
        self._templates: Dict[str, TemplateMetadata] = {}

    def register(self, template: TemplateMetadata) -> None:
        self._templates[template.name] = template

    def get(self, name: str) -> TemplateMetadata:
        if name not in self._templates:
            supported = ", ".join(sorted(self._templates.keys()))
            raise ValueError(f"Unknown template '{name}'. Available: {supported}")
        return self._templates[name]

    def list(self) -> List[TemplateMetadata]:
        return [self._templates[key] for key in sorted(self._templates.keys())]


def create_default_registry() -> TemplateRegistry:
    registry = TemplateRegistry()
    registry.register(
        TemplateMetadata(
            name="runtime-minimal",
            version="1.0.0",
            scope="runtime-first-starter",
            description="Runtime-first minimum starter with AgentApp lifecycle hooks.",
        )
    )
    return registry
