"""Team-tool compatibility grants layered over the imported runtime configuration."""
from tool_grants.models import DomainGrant
from tool_grants.registry import TrustedDomainGrants


STUDIO_DOMAIN_GRANTS = (
    DomainGrant(
        domain='coding',
        tools=frozenset({
            'shell',
        }),
    ),
    DomainGrant(
        domain='research',
        tools=frozenset({
            'web_search',
        }),
    ),
    DomainGrant(
        domain='data',
        tools=frozenset({
            'sql_executor',
        }),
    ),
    DomainGrant(
        domain='teaching',
        tools=frozenset({
            'get_learner_profile',
            'get_self_check',
            'get_study_overview',
            'get_study_week',
            'list_practice_collections',
            'plan_learner_next_step',
            'shell',
            'web_search',
        }),
    ),
    DomainGrant(
        domain='math',
        tools=frozenset({
            'advance_learning_journey',
            'algebra_problems',
            'check_linear_system_answer',
            'get_learning_journey',
            'request_learning_hint',
            'run_probability_experiment',
            'solve_linear_system',
            'start_learning_journey',
            'submit_learning_attempt',
            'verify_algebra_answer',
            'verify_geometry_answer',
            'verify_inequality_answer',
            'verify_statistics_answer',
            'verify_symbolic_answer',
        }),
    ),
)

STUDIO_TOOL_GRANTS = TrustedDomainGrants(STUDIO_DOMAIN_GRANTS)
