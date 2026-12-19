from functools import partial
from typing import Literal

from langgraph.graph import END, START, StateGraph

from csv_agent.model import Model, ask
from csv_agent.nodes.agent import Selector, agent, select_tool
from csv_agent.nodes.context_manager import context_manager, stop_reason
from csv_agent.nodes.final_answer import final_answer
from csv_agent.nodes.planner import planner
from csv_agent.nodes.tool_executor import tool_executor
from csv_agent.state import AgentInput, AgentState


def after_agent(state: AgentState) -> Literal["tool_executor", "final_answer"]:
    return "tool_executor" if state.call else "final_answer"


def after_step(state: AgentState) -> Literal["agent", "final_answer"]:
    return "final_answer" if stop_reason(state.steps) else "agent"


def build_graph(model: Model = ask, choose: Selector = select_tool):
    graph = StateGraph(AgentState, input_schema=AgentInput)
    graph.add_node("planner", partial(planner, model=model))
    graph.add_node("agent", partial(agent, choose=choose, model=model))
    graph.add_node("tool_executor", tool_executor)
    graph.add_node("context_manager", context_manager)
    graph.add_node("final_answer", partial(final_answer, model=model))

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "agent")
    graph.add_conditional_edges("agent", after_agent)
    graph.add_edge("tool_executor", "context_manager")
    graph.add_conditional_edges("context_manager", after_step)
    graph.add_edge("final_answer", END)
    return graph.compile()
