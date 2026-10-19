"""Register every ORM model on the shared SQLAlchemy metadata."""

from clarivo.modules.learning_progress.infrastructure import models as progress_models  # noqa: F401
from clarivo.modules.lectures.infrastructure import models as lecture_models  # noqa: F401
from clarivo.modules.tutoring.infrastructure import models as tutoring_models  # noqa: F401
from clarivo.modules.users.infrastructure import models as user_models  # noqa: F401
