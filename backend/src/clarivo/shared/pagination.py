from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import and_, or_


def before_cursor(
    created_at_column: Any,
    id_column: Any,
    *,
    created_at: datetime,
    resource_id: UUID,
) -> Any:
    """Return the stable descending keyset predicate for rows after a page cursor."""
    return or_(
        created_at_column < created_at,
        and_(created_at_column == created_at, id_column < resource_id),
    )

