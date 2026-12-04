"""What other parts of the service may import from glossary_management."""

from text2sql_service.modules.glossary_management.models import (
    GlossaryLink,
    GlossaryRevision,
    GlossaryTerm,
)
from text2sql_service.modules.glossary_management.routes.router_glossary import (
    router,
)
from text2sql_service.modules.glossary_management.services import (
    GlossaryService,
)

__all__ = [
    "GlossaryLink",
    "GlossaryRevision",
    "GlossaryService",
    "GlossaryTerm",
    "router",
]
