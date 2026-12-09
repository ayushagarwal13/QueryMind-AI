from unittest.mock import Mock, MagicMock
from uuid import uuid4

import pytest

from app.services import admin_service as service

from app.repositories.admin_repository import (
    AdminAccessDeniedError
)


@pytest.mark.parametrize(
    "allowed",
    [True, False]
)
def test_authorization_precedes_operation(
    monkeypatch,
    allowed
):

    actor_id = uuid4()

    engine = MagicMock()

    connection = Mock()

    engine.begin.return_value \
        .__enter__.return_value = connection

    authorization = Mock()

    operation = Mock(
        return_value={"ok": True}
    )

    if not allowed:

        authorization.side_effect = (
            AdminAccessDeniedError()
        )

    monkeypatch.setattr(
        service,
        "get_app_engine",
        lambda: engine
    )

    monkeypatch.setattr(
        service.repo,
        "require_admin",
        authorization
    )

    if allowed:

        result = service.admin_operation(
            actor_id,
            operation
        )

        assert result == {"ok": True}

        operation.assert_called_once_with(
            connection
        )

    else:

        with pytest.raises(
            AdminAccessDeniedError
        ):

            service.admin_operation(
                actor_id,
                operation
            )

        operation.assert_not_called()

    authorization.assert_called_once_with(
        connection,
        actor_id
    )
