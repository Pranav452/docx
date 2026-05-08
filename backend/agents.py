"""Phase 3 multi-agent orchestration with LangGraph and CRDT streaming."""

import asyncio
import os
from typing import TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph

try:
    from langgraph.graph import START
except ImportError:
    START = None

from crdt_manager import CRDTManager

load_dotenv()


class AgentState(TypedDict):
    prompt: str
    room_name: str
    sections: list[str]


def _has_openai_key() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))


async def _mock_generator(text: str):
    words = text.split(" ")
    for word in words:
        yield f"{word} "
        await asyncio.sleep(0.05)


async def _llm_generator(prompt: str):
    llm = ChatOpenAI(model="gpt-4.1-nano", streaming=True)
    async for chunk in llm.astream([HumanMessage(content=prompt)]):
        if chunk.content:
            yield chunk.content


async def planner_node(state: AgentState) -> dict:
    planning_crdt = CRDTManager(room_name=state["room_name"])
    planner_prompt = (
        "Create a concise document outline with 3 sections for the topic below. "
        "Return section titles on separate lines.\n\n"
        f"Topic: {state['prompt']}"
    )

    if _has_openai_key():
        generator = _llm_generator(planner_prompt)
    else:
        generator = _mock_generator(
            "Planning outline: Introduction. Key Concepts. Conclusion."
        )

    await planning_crdt.stream_text(generator, agent_name="Planner_Agent")

    # Keep a deterministic section plan for stable behavior in mock and LLM paths.
    return {"sections": ["Introduction", "Key Concepts", "Conclusion"]}


async def _write_section(
    prompt: str,
    room_name: str,
    section_name: str,
    writer_index: int,
) -> None:
    writer_crdt = CRDTManager(room_name=room_name)
    writer_prompt = (
        f"Write the '{section_name}' section for the following topic.\n\n"
        f"Topic: {prompt}\n\n"
        "Keep the section focused and readable."
    )

    if _has_openai_key():
        generator = _llm_generator(writer_prompt)
    else:
        generator = _mock_generator(
            f"{section_name}: simulated content for topic '{prompt}'."
        )

    await writer_crdt.stream_text(generator, agent_name=f"Writer_Agent_{writer_index}")


async def writers_node(state: AgentState) -> dict:
    tasks = [
        _write_section(
            prompt=state["prompt"],
            room_name=state["room_name"],
            section_name=section_name,
            writer_index=index + 1,
        )
        for index, section_name in enumerate(state["sections"])
    ]
    await asyncio.gather(*tasks)
    # LangGraph requires each node to write at least one declared state key.
    # Preserve the existing state values to satisfy update validation.
    return {
        "prompt": state["prompt"],
        "room_name": state["room_name"],
        "sections": state["sections"],
    }


def _build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("planner", planner_node)
    graph.add_node("writers", writers_node)
    if START is None:
        graph.set_entry_point("planner")
    else:
        graph.add_edge(START, "planner")
    graph.add_edge("planner", "writers")
    graph.add_edge("writers", END)
    return graph.compile()


async def run_writer_agent(prompt: str, room_name: str) -> None:
    initial_state: AgentState = {
        "prompt": prompt,
        "room_name": room_name,
        "sections": [],
    }
    compiled_graph = _build_graph()
    await compiled_graph.ainvoke(initial_state)
