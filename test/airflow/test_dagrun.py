"""Tests for the dagrun module."""

from unittest.mock import MagicMock, patch

import pytest
from fastmcp import Client, FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.tools import Tool

from src.airflow.dagrun import get_all_functions, post_dag_run
from src.server import RejectUnknownArguments


@pytest.fixture
def mock_dag_run_api():
    with patch("src.airflow.dagrun.dag_run_api") as mock_api:
        mock_api.post_dag_run.return_value = MagicMock(to_dict=lambda: {"dag_run_id": "r1"})
        yield mock_api


@pytest.mark.asyncio
async def test_post_dag_run_sends_conf(mock_dag_run_api):
    await post_dag_run(dag_id="d", dag_run_id="r1", conf={"dry_run": True})

    sent = mock_dag_run_api.post_dag_run.call_args.kwargs["dag_run"]
    assert sent.conf == {"dry_run": True}


@pytest.mark.asyncio
async def test_post_dag_run_without_conf_sends_no_conf_key(mock_dag_run_api):
    await post_dag_run(dag_id="d", dag_run_id="r1")

    sent = mock_dag_run_api.post_dag_run.call_args.kwargs["dag_run"]
    assert "conf" not in sent.to_dict()


def test_post_dag_run_schema_types_conf_as_object():
    schema = Tool.from_function(post_dag_run).parameters["properties"]["conf"]
    assert any(branch.get("type") == "object" for branch in schema["anyOf"])


@pytest.mark.asyncio
async def test_unknown_argument_raises(mock_dag_run_api):
    app = FastMCP("t")
    app.add_middleware(RejectUnknownArguments())
    for func, name, description, _ in get_all_functions():
        app.add_tool(Tool.from_function(func, name=name, description=description))

    async with Client(app) as client:
        with pytest.raises(ToolError, match=r"Unknown argument\(s\) for tool 'post_dag_run': dryrun"):
            await client.call_tool("post_dag_run", {"dag_id": "d", "dryrun": True})
        mock_dag_run_api.post_dag_run.assert_not_called()

        await client.call_tool("post_dag_run", {"dag_id": "d", "conf": {"dry_run": True}})
        mock_dag_run_api.post_dag_run.assert_called_once()
