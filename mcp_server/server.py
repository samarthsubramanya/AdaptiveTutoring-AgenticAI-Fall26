"""KernelAI MCP server."""

from mcp.server import MCPServer
from mcp_server.tools.capabilities import check_skill_library, find_skill_methods, inspect_skill_method, preview_tool_budget
from mcp_server.tools.study import get_study_overview, list_practice_collections, get_self_check, get_study_week
from mcp_server.tools.skill_catalog import discover_skills, read_skill_instructions, discover_skill_domains
from mcp_server.tools.journeys import (start_learning_journey, get_learning_journey, submit_learning_attempt, request_learning_hint, advance_learning_journey)
from mcp_server.tools.math_studio import verify_inequality_answer, verify_statistics_answer
from mcp_server.tools.algebra import algebra_problems, verify_algebra_answer, verify_symbolic_answer
from mcp_server.tools.web_search import web_search
from mcp_server.tools.sql_executor import sql_executor
from mcp_server.tools.shell import shell
from mcp_server.tools.linear_systems import solve_linear_system, check_linear_system_answer
from mcp_server.tools.probability import run_probability_experiment
from mcp_server.tools.geometry import verify_geometry_answer
from mcp_server.tools.learners import get_learner_profile, plan_learner_next_step, get_learner_progress


mcp = MCPServer("KernelAI Tools")

for tool in (check_skill_library, find_skill_methods, inspect_skill_method, preview_tool_budget):
    mcp.tool()(tool)

for tool in (get_study_overview, list_practice_collections, get_self_check, get_study_week):
    mcp.tool()(tool)

for tool in (discover_skills, read_skill_instructions, discover_skill_domains):
    mcp.tool()(tool)

mcp.tool()(verify_inequality_answer)
mcp.tool()(verify_statistics_answer)
mcp.tool()(solve_linear_system)
mcp.tool()(check_linear_system_answer)
mcp.tool()(run_probability_experiment)
mcp.tool()(verify_geometry_answer)
mcp.tool()(get_learner_profile)
mcp.tool()(get_learner_progress)
mcp.tool()(plan_learner_next_step)
for tool in (start_learning_journey, get_learning_journey, submit_learning_attempt, request_learning_hint, advance_learning_journey):
    mcp.tool()(tool)

mcp.tool()(web_search)
mcp.tool()(sql_executor)
mcp.tool()(shell)
mcp.tool()(algebra_problems)
mcp.tool()(verify_algebra_answer)
mcp.tool()(verify_symbolic_answer)

if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=8001,
    )