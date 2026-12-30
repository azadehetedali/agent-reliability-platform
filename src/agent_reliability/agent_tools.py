"""LangChain versions of the investigation tools, bound to one scenario.

The model sees each tool's name, docstring and arguments, but never the scenario itself.
"""

from datetime import datetime
from inspect import getdoc

from langchain.tools import BaseTool, tool

from agent_reliability import tools
from agent_reliability.environment import LogLevel, Scenario


def build_tools(scenario: Scenario) -> list[BaseTool]:
    """Return the tools an agent may use to investigate this scenario.

    Each returns JSON. LangChain would otherwise show the model Python's text form of a result.
    """

    @tool(description=getdoc(tools.search_logs))
    def search_logs(
        service: str,
        start: datetime,
        end: datetime,
        level: LogLevel | None = None,
        text: str | None = None,
    ) -> str:
        return tools.search_logs(scenario, service, start, end, level, text).model_dump_json()

    @tool(description=getdoc(tools.list_changes))
    def list_changes(service: str, start: datetime, end: datetime) -> str:
        return tools.list_changes(scenario, service, start, end).model_dump_json()

    @tool(description=getdoc(tools.get_metrics))
    def get_metrics(service: str, start: datetime, end: datetime) -> str:
        return tools.get_metrics(scenario, service, start, end).model_dump_json()

    @tool(description=getdoc(tools.get_health))
    def get_health(service: str) -> str:
        return tools.get_health(scenario, service).model_dump_json()

    @tool(description=getdoc(tools.get_dependencies))
    def get_dependencies(service: str) -> str:
        return tools.get_dependencies(scenario, service).model_dump_json()

    return [search_logs, list_changes, get_metrics, get_health, get_dependencies]
