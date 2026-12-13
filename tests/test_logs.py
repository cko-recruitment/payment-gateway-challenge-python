import json
import logging
import sys

from payment_gateway_api.logs import JsonFormatter, RequestIdFilter, request_id_var


def make_record(**extra: object) -> logging.LogRecord:
    record = logging.makeLogRecord({"name": "test", "levelname": "INFO", "msg": "hello %s"})
    record.args = ("world",)
    record.__dict__.update(extra)
    return record


def test_json_formatter_puts_extra_fields_at_the_top_level() -> None:
    line = JsonFormatter().format(make_record(payment_id="abc", status="Authorized"))

    entry = json.loads(line)
    assert entry["level"] == "INFO"
    assert entry["logger"] == "test"
    assert entry["message"] == "hello world"
    assert (entry["payment_id"], entry["status"]) == ("abc", "Authorized")
    assert "time" in entry
    assert "args" not in entry  # standard attributes are left out


def test_json_formatter_drops_uvicorn_color_message() -> None:
    entry = json.loads(JsonFormatter().format(make_record(color_message="\x1b[1mhi\x1b[0m")))

    assert "color_message" not in entry


def test_json_formatter_includes_the_exception() -> None:
    try:
        raise ValueError("boom")
    except ValueError:
        record = make_record()
        record.exc_info = sys.exc_info()

    entry = json.loads(JsonFormatter().format(record))

    assert "ValueError: boom" in entry["exception"]


def test_request_id_filter_reads_the_current_request_id() -> None:
    record = make_record()
    token = request_id_var.set("req-1")
    try:
        RequestIdFilter().filter(record)
    finally:
        request_id_var.reset(token)

    assert record.__dict__["request_id"] == "req-1"


def test_request_id_is_none_outside_a_request() -> None:
    record = make_record()

    RequestIdFilter().filter(record)

    assert record.__dict__["request_id"] is None
