"""
Unit and integration tests for Universal Agent Adapters and Connection Checker.
Tests REST adapter format validation, connection checker diagnostics with broken/healthy agents,
and OpenAI adapter tool schema generation.
"""

import http.server
import json
import threading
import socket
import pytest
from agentworld.agents.connection_checker import check_agent_connection
from agentworld.agents.rest_adapter import RESTAgentAdapter, RESTAdapterError
from agentworld.agents.openai_adapter import OpenAIAgentAdapter


class MockAgentHandler(http.server.BaseHTTPRequestHandler):
    mode = "valid_tool"  # "valid_tool", "valid_message", "bad_format", "internal_error"

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        _ = self.rfile.read(length)

        if self.mode == "valid_tool":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(
                json.dumps({
                    "tool_call": {
                        "name": "stripe.create_refund",
                        "arguments": {"charge_id": "ch_1001", "amount": 50000},
                    }
                }).encode("utf-8")
            )
        elif self.mode == "valid_message":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"message": "Diagnostic received."}).encode("utf-8"))
        elif self.mode == "bad_format":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "unknown_key_no_action"}).encode("utf-8"))
        elif self.mode == "internal_error":
            self.send_response(500)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"NullPointerCrash: variable not initialized")

    def log_message(self, format, *args):
        pass  # Quiet logs


@pytest.fixture(scope="module")
def mock_agent_server():
    server = http.server.HTTPServer(("127.0.0.1", 0), MockAgentHandler)
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{port}/act"
    server.shutdown()


def test_connection_checker_demo():
    res = check_agent_connection("demo", {})
    assert res["status"] == "success"
    assert res["latency_ms"] > 0
    assert "baseline ReAct agent is online" in res["message"]


def test_connection_checker_rest_valid(mock_agent_server):
    MockAgentHandler.mode = "valid_tool"
    res = check_agent_connection("rest", {"rest_url": mock_agent_server})
    assert res["status"] == "success"
    assert res["latency_ms"] >= 0
    assert "stripe.create_refund" in str(res["sample_response"])


def test_connection_checker_rest_bad_format(mock_agent_server):
    MockAgentHandler.mode = "bad_format"
    res = check_agent_connection("rest", {"rest_url": mock_agent_server})
    assert res["status"] == "error"
    assert "Missing expected response keys" in res["message"]
    assert "tool_call" in res["fix_hint"]


def test_connection_checker_rest_internal_error(mock_agent_server):
    MockAgentHandler.mode = "internal_error"
    res = check_agent_connection("rest", {"rest_url": mock_agent_server})
    assert res["status"] == "error"
    assert "HTTP 500" in res["message"]
    assert "console logs" in res["fix_hint"]


def test_connection_checker_rest_unreachable():
    # Pick unused port
    res = check_agent_connection("rest", {"rest_url": "http://127.0.0.1:54321/act"})
    assert res["status"] == "error"
    assert "Connection refused" in res["message"] or "WinError" in res["message"] or "unreachable" in res["message"]
    assert "Verify that your agent is running" in res["fix_hint"]


def test_openai_adapter_formatting():
    adapter = OpenAIAgentAdapter(api_key="test_key")
    dummy_tools = [
        {
            "name": "slack.post_message",
            "description": "Send a Slack message",
            "parameters": {
                "type": "object",
                "properties": {"channel": {"type": "string"}, "text": {"type": "string"}},
                "required": ["channel", "text"],
            },
        }
    ]
    formatted = adapter.format_tools_to_openai(dummy_tools)
    assert len(formatted) == 1
    assert formatted[0]["type"] == "function"
    assert formatted[0]["function"]["name"] == "slack.post_message"
    assert "channel" in formatted[0]["function"]["parameters"]["properties"]


def test_connection_checker_openai_missing_key():
    res = check_agent_connection("openai", {"api_key": ""})
    assert res["status"] == "error"
    assert "Missing API Key" in res["message"]
    assert "Provide a valid API key" in res["fix_hint"]
