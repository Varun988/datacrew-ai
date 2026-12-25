"""Offline session ID and dataset reference validation tests."""
from uuid import uuid4
import pytest
from backend.app.services.conversation_sessions import validate_dataset_id
from backend.app.services.conversation_memory import validate_session_id


def test_dataset_id_format():
    valid = uuid4().hex
    assert validate_dataset_id(valid) == valid
    for bad in ('../data', 'not-a-uuid', '', 'A' * 32):
        with pytest.raises(ValueError):
            validate_dataset_id(bad)


def test_session_uuid_format():
    value = str(uuid4())
    assert validate_session_id(value) == value
    with pytest.raises(ValueError):
        validate_session_id('fake-session')
