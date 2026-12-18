from functools import partial

from langgraph.graph import END, START, StateGraph

from csv_agent.model import Model, ask
from csv_agent.nodes.check_result import check_result
from csv_agent.nodes.code_executor import code_executor
from csv_agent.nodes.code_generator import code_generator
from csv_agent.nodes.final_answer import final_answer
from csv_agent.nodes.planner import planner
from csv_agent.state import AgentInput, AgentState


def build_graph(model: Model = ask):
    graph = StateGraph(AgentState, input_schema=AgentInput)
    graph.add_node("planner", partial(planner, model=model))
    graph.add_node("code_generator", partial(code_generator, model=model))
    graph.add_node("code_executor", code_executor)
    graph.add_node("check_result", check_result)
    graph.add_node("final_answer", partial(final_answer, model=model))

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "code_generator")
    graph.add_edge("code_generator", "code_executor")
    graph.add_edge("code_executor", "check_result")
    graph.add_edge("final_answer", END)
    return graph.compile()
