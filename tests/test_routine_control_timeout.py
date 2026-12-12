"""RoutineControl response-wait timeout forwarding.

A long routine -- a full-module erase, say -- replies NRC 0x78 (ResponsePending)
and the final positive 0x71 can be seconds away. ``set_timeout()`` only moves the
ISO-TP frame timeouts, not the per-exchange response wait in ``_send_raw``, so
``routine_control`` takes an explicit ``timeout_ms`` and forwards it. Omitted, it
must fall through to ``_send_raw``'s own default rather than pass ``None``.
"""
from uds_local.client import UdsSession


def _stub_session(calls):
    """A UdsSession with I/O stubbed: _send_raw records its args, no CAN bus."""
    sess = object.__new__(UdsSession)  # skip __init__

    def _send_raw(payload, *args):
        calls.append((list(payload), args))
        # Minimal positive response: 71 <sub> <rid hi> <rid lo> <result...>
        return [0x71, payload[1], payload[2], payload[3], 0xAB]

    sess._send_raw = _send_raw
    sess._check_positive = lambda resp, sid: None
    return sess


def test_timeout_ms_is_forwarded_to_send_raw():
    calls = []
    sess = _stub_session(calls)
    out = sess.routine_control(0xFF00, b"\x01", timeout_ms=30000)
    payload, extra = calls[0]
    assert payload == [0x31, 0x01, 0xFF, 0x00, 0x01]
    assert extra == (30000,), "timeout_ms must be passed positionally to _send_raw"
    assert out == b"\xab"  # resp[4:] -- the result bytes after the routine id


def test_default_does_not_pass_a_timeout_argument():
    calls = []
    sess = _stub_session(calls)
    sess.routine_control(0xFF00)
    payload, extra = calls[0]
    assert payload == [0x31, 0x01, 0xFF, 0x00]
    assert extra == (), "omitting timeout_ms must leave _send_raw's own default in force"
