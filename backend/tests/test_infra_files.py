"""Cheap smoke tests on the deployable artefacts.

These catch the class of mistake that only shows up at deploy time: a missing
substitution, a function with no handler, an ASL state that does not exist.
"""

import json
import os
import re

import pytest

yaml = pytest.importorskip("yaml")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class CfnLoader(yaml.SafeLoader):
    pass


def _any_tag(loader, suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return loader.construct_mapping(node)


CfnLoader.add_multi_constructor("!", _any_tag)


def load_template():
    with open(os.path.join(ROOT, "template.yaml")) as handle:
        return yaml.load(handle, Loader=CfnLoader)


def load_asl():
    with open(os.path.join(ROOT, "statemachine", "pipeline.asl.json")) as handle:
        return json.load(handle)


def test_template_parses_and_has_the_expected_functions():
    template = load_template()
    functions = [k for k, v in template["Resources"].items() if v["Type"] == "AWS::Serverless::Function"]
    assert len(functions) == 10
    assert "AgentStepsFunction" in functions


def test_every_zip_function_has_a_handler_file():
    template = load_template()
    for name, resource in template["Resources"].items():
        if resource["Type"] != "AWS::Serverless::Function":
            continue
        props = resource["Properties"]
        if props.get("PackageType") == "Image":
            continue
        handler = props["Handler"]  # e.g. api.create_job.app.handler
        path = os.path.join(ROOT, "src", *handler.split(".")[:-1]) + ".py"
        assert os.path.exists(path), f"{name}: handler file missing at {path}"


def test_asl_states_are_all_reachable_and_declared():
    asl = load_asl()
    states = asl["States"]
    referenced = set()
    for state in states.values():
        if "Next" in state:
            referenced.add(state["Next"])
        for choice in state.get("Choices", []):
            referenced.add(choice["Next"])
        if "Default" in state:
            referenced.add(state["Default"])
        for catcher in state.get("Catch", []):
            referenced.add(catcher["Next"])
    assert referenced <= set(states), f"undefined states: {referenced - set(states)}"

    # Every state must be reachable from StartAt by walking the graph.
    def edges(name):
        state = states[name]
        out = []
        if "Next" in state:
            out.append(state["Next"])
        out += [c["Next"] for c in state.get("Choices", [])]
        if "Default" in state:
            out.append(state["Default"])
        out += [c["Next"] for c in state.get("Catch", [])]
        return out

    seen, stack = set(), [asl["StartAt"]]
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        seen.add(name)
        stack.extend(edges(name))
    assert seen == set(states), f"unreachable states: {set(states) - seen}"


def test_every_asl_placeholder_is_substituted():
    asl_text = open(os.path.join(ROOT, "statemachine", "pipeline.asl.json")).read()
    placeholders = set(re.findall(r"\$\{(\w+)\}", asl_text))
    declared = set(load_template()["Resources"]["Pipeline"]["Properties"]["DefinitionSubstitutions"])
    assert placeholders <= declared, f"unsubstituted: {placeholders - declared}"
