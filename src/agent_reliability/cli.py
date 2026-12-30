"""Command line: run the investigation agent on one scenario."""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from langchain.chat_models import init_chat_model
from langchain.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.messages import BaseMessage
from openai import OpenAIError

from agent_reliability.agent import build_agent, build_user_message
from agent_reliability.environment import ScenarioError, load_scenario
from agent_reliability.report import InvestigationReport


def describe_tool_calls(messages: Sequence[BaseMessage]) -> list[str]:
    """Return one line per investigation tool call: its arguments and the evidence it returned."""
    results = {m.tool_call_id: m for m in messages if isinstance(m, ToolMessage)}
    lines = []
    for message in messages:
        if not isinstance(message, AIMessage):
            continue
        for call in message.tool_calls:
            if call["name"] == InvestigationReport.__name__:
                continue
            arguments = ", ".join(f"{name}={value}" for name, value in call["args"].items())
            result = results.get(call["id"] or "")
            lines.append(f"{call['name']}({arguments}) -> {_describe_result(result)}")
    return lines


def _describe_result(message: ToolMessage | None) -> str:
    if message is None:
        return "no result"
    if message.status == "error":
        return f"error: {message.text}"
    result: dict[str, Any] = json.loads(message.text)
    if "message" in result:
        return f"{result['status']}: {result['message']}"
    records = result.get("entries") or [result.get("check") or result.get("service")]
    return ", ".join(r["id"] for r in records if r) or result["status"]


def count_tokens(messages: Sequence[BaseMessage]) -> tuple[int, int]:
    """Return the input and output tokens the model reported using."""
    usage = [m.usage_metadata for m in messages if isinstance(m, AIMessage) and m.usage_metadata]
    return sum(u["input_tokens"] for u in usage), sum(u["output_tokens"] for u in usage)


def investigate(scenario_directory: Path, model_name: str) -> int:
    """Run one investigation, print it, and return the exit code."""
    try:
        scenario = load_scenario(scenario_directory)
        model = init_chat_model(model_name)
    except (ScenarioError, OpenAIError, ValueError) as error:
        print(f"Cannot start: {error}", file=sys.stderr)
        return 1
    try:
        state = build_agent(model, scenario).invoke(
            {"messages": [HumanMessage(build_user_message(scenario))]}
        )
    except OpenAIError as error:
        print(f"Investigation failed: {error}", file=sys.stderr)
        return 1

    calls = describe_tool_calls(state["messages"])
    print(f"Tool calls ({len(calls)}):")
    for line in calls:
        print(f"  {line}")

    tokens_in, tokens_out = count_tokens(state["messages"])
    print(f"\nModel: {model_name}\nTokens: {tokens_in} in, {tokens_out} out")

    report = state.get("structured_response")
    if report is None:
        print("The agent finished without a report.", file=sys.stderr)
        return 1
    print(f"\nReport:\n{report.model_dump_json(indent=2)}")
    return 0


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agent-reliability", description=__doc__)
    commands = parser.add_subparsers(required=True)
    command = commands.add_parser(
        "investigate", help="investigate one scenario with a real model (costs money)"
    )
    command.add_argument("scenario", type=Path, help="directory, such as scenarios/s-001")
    command.add_argument("--model", required=True, help="provider and model, as openai:MODEL")
    options = parser.parse_args(arguments)
    return investigate(options.scenario, options.model)
