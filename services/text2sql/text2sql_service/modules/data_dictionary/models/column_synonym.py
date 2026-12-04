from uuid import UUID

from sqlalchemy import ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from text2sql_service.base_model import AuditedModel


class ColumnSynonym(AuditedModel):
    __tablename__ = "tb_column_synonyms"
    __table_args__ = (UniqueConstraint("column_dictionary_id", "synonym"),)

    column_dictionary_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tb_column_dictionaries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    synonym: Mapped[str] = mapped_column(String(100), nullable=False)
