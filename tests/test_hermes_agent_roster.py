from __future__ import annotations

import importlib.util
from pathlib import Path
import re

import pytest


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "hermes_agent_roster.py"
spec = importlib.util.spec_from_file_location("hermes_agent_roster", SCRIPT_PATH)
module = importlib.util.module_from_spec(spec)
assert spec is not None and spec.loader is not None
spec.loader.exec_module(module)


def test_first_target_agents_selects_exactly_first_50_alphabetical_agents():
    selected = module.first_target_agents()
    discovered = module.discover_agents()

    assert len(selected) == 50
    assert selected == discovered[:50]


def test_published_reviewer_directory_routes_to_existing_profiles():
    directory = SCRIPT_PATH.parents[1] / "skills/research/reviewer-panel/references/reviewers.md"
    rows = re.findall(r"^\| `([\w-]+)` \| ([^|]+) \| `([\w-]+)` \|", directory.read_text(), re.M)
    assert len({role for role, _, _ in rows}) == 20
    entries = [module.validate_agent_dir(path) for path in module.discover_agents()]
    for role, name, owner in rows:
        for prompt in (role, f"Assess this draft as the {name}"):
            assert module.route_prompt(prompt, entries, top_n=1)[0]["slug"] == owner


def test_mentioning_reviewer_as_recipient_does_not_select_that_perspective():
    entry = {"slug": "market-researcher", "reviewer_aliases": ["enterprise-buyer"]}
    result = module.route_prompt("Write an email to an enterprise buyer", [entry])[0]
    assert "reviewer:enterprise-buyer" not in result["matched_terms"]


@pytest.mark.parametrize(("request_text", "owner"), [
    ("$campaign-brief", "marketing-generalist"),
    ("Build a cross-channel campaign brief", "marketing-generalist"),
    ("Coordinate email and social for our product launch", "marketing-generalist"),
    ("Plan a product launch", "product-marketing-manager"),
    ("Plan a product launch email sequence", "email-marketer"),
    ("Use the campaign brief to draft a launch email sequence", "email-marketer"),
    ("Write a launch email sequence", "email-marketer"),
    ("Draft an email to my dentist", "email-manager"),
    ("Compare two campaign headlines", "copywriter"),
    ("Review campaign headlines as the brand strategist", "product-marketing-manager"),
    ("Plan a social media calendar", "social-media-manager"),
    ("Plan a short-form video campaign", "tiktok-reels-strategist"),
    ("/customer-feedback-audit", "market-researcher"),
    ("Audit the customer feedback from tickets and churn interviews", "market-researcher"),
    ("Analyze customer feedback for a new product launch", "market-researcher"),
    ("$competitor-ad-review", "competitive-intelligence-analyst"),
    ("Compare a competitor’s ads and landing pages", "competitive-intelligence-analyst"),
    ("Analyze paid ad performance", "paid-ads-manager"),
    ("Prioritize this week and delegate the product launch", "chief-of-staff"),
])
def test_campaign_routing_by_deliverable(request_text, owner):
    assert module.route_agents(request_text, top_n=1)[0]["slug"] == owner


def test_routing_cues_match_whole_words_and_do_not_stack():
    entry = {"slug": "example", "routing_phrases": ["competitor ad", "ad review"],
             "routing_topics": ["review"]}
    assert module.route_prompt("competitor advice", [entry])[0]["score"] == 0
    both = module.route_prompt("competitor-ad-review", [entry])[0]
    assert both["score"] == module.route_prompt("ad review", [entry])[0]["score"]
    assert both["score"] > module.route_prompt("review", [entry])[0]["score"] > 0


@pytest.mark.parametrize(("brief", "owner"), [
    ("Use Open Design to make a reusable visual design system from these references", "visual-designer"),
    ("OpenDesign pitch deck", "presentation-designer"),
    ("Use Open Design for a motion study with a seamless loop", "motion-designer"),
    ("Use Open Design to prototype keyboard focus and recovery for our mobile wireframe", "ui-ux-engineer"),
    ("Build the backend API for an Open Design integration", "backend-architect"),
])
def test_open_design_routes_by_deliverable(brief, owner):
    assert module.route_agents(brief, top_n=1)[0]["slug"] == owner


@pytest.mark.parametrize("brief", [
    "Use $notion-migrate to transfer my project tasks and verify attachments",
    "Use /notion-migrate to check a database export with missing links",
    "Migrate my linked databases to Flowplan",
    "Move my workspace to Nootion",
])
def test_notion_migration_routes_to_notion_architect(brief):
    assert module.route_agents(brief, top_n=1)[0]["slug"] == "notion-architect"


def test_user_delight_invocation_reaches_the_linked_specialists():
    matches = module.route_agents("user-delight", top_n=4)
    assert {match["slug"] for match in matches} == {
        "ui-designer", "ui-ux-engineer", "frontend-developer", "motion-designer",
    }


@pytest.mark.parametrize(("brief", "owner"), [
    ("Add user delight to the empty state", "ui-designer"),
    ("Make the empty state feel more personal", "ui-designer"),
    ("Add personality to a working interface", "ui-designer"),
    ("Use /user-delight for feedback after saving a draft", "ui-ux-engineer"),
    ("Use $user-delight to implement microinteractions in React", "frontend-developer"),
    ("Use user-delight for a success animation with reduced motion", "motion-designer"),
    ("Write a customer delight email campaign", "email-marketer"),
    ("Rewrite user delight email copy", "email-marketer"),
])
def test_user_delight_routes_by_deliverable(brief, owner):
    assert module.route_agents(brief, top_n=1)[0]["slug"] == owner


def test_install_launchers_writes_expected_wrappers(tmp_path: Path):
    wrapper_dir = tmp_path / "bin"
    script_path = Path("/tmp/fake_roster.py")

    written = module.install_launchers(wrapper_dir=wrapper_dir, script_path=script_path)

    assert sorted(p.name for p in written) == ["agent-compile", "agent-list", "agent-route", "agent-run"]
    run_wrapper = wrapper_dir / "agent-run"
    compile_wrapper = wrapper_dir / "agent-compile"

    assert run_wrapper.exists()
    assert compile_wrapper.exists()
    assert run_wrapper.stat().st_mode & 0o111
    assert compile_wrapper.stat().st_mode & 0o111
    assert str(script_path) in run_wrapper.read_text(encoding="utf-8")
    assert "run \"$@\"" in run_wrapper.read_text(encoding="utf-8")
    assert "compile \"$@\"" in compile_wrapper.read_text(encoding="utf-8")


def test_select_profile_runtime_uses_openai_recommendation_and_prefers_anthropic_fallback():
    base_cfg = {
        "model": {"provider": "openai-codex", "default": "gpt-5.4"},
        "fallback_providers": [{"provider": "gemini", "model": "gemma-3-27b-it"}],
    }
    entry = {
        "model_recommendations": {
            "openai": {"model": "gpt-5.4-mini", "reasoning": "medium"},
            "anthropic": {"model": "claude-sonnet-4-6", "thinking": "medium"},
            "google": {"model": "gemini-2.5-pro", "thinking": "enabled"},
        },
        "model_behavior_hints": {"reasoning_effort": "high"},
    }

    runtime = module.select_profile_runtime(entry, base_cfg)

    assert runtime["provider"] == "openai-codex"
    assert runtime["model"] == "gpt-5.4-mini"
    assert runtime["reasoning_effort"] == "medium"
    assert runtime["fallback_providers"][0]["provider"] == "anthropic"
    assert runtime["fallback_providers"][0]["model"] == "claude-sonnet-4-6"
    assert not any(item["provider"] == "gemini" for item in runtime["fallback_providers"])


def test_select_profile_runtime_uses_model_map_hint_and_fallback_chain():
    base_cfg = {"agent": {"reasoning_effort": "medium"}}
    entry = {
        "model_recommendations": {"tier": "strong-general"},
        "hermes_model_hint": {
            "tier": "strong-general",
            "alias": "premium",
            "fallback_chain": ["premium", "local", "codex"],
        },
        "model_behavior_hints": {"reasoning_effort": "high"},
    }
    model_map = {
        "aliases": {
            "premium": {"provider": "openrouter", "model": "anthropic/claude-sonnet-4.6"},
            "local": {"provider": "mlx-local", "model": "local-model"},
            "codex": {"provider": "openai-codex", "model": "gpt-5.6-sol"},
        },
        "tier_to_alias": {"strong-general": "premium"},
        "fallback_chain": {"strong-general": ["premium", "local", "codex"]},
    }

    runtime = module.select_profile_runtime(entry, base_cfg, model_map=model_map)

    assert runtime["alias"] == "premium"
    assert runtime["tier"] == "strong-general"
    assert runtime["provider"] == "openrouter"
    assert runtime["model"] == "anthropic/claude-sonnet-4.6"
    assert runtime["reasoning_effort"] == "high"
    assert runtime["fallback_providers"] == [
        {"provider": "mlx-local", "model": "local-model"},
        {"provider": "openai-codex", "model": "gpt-5.6-sol"},
    ]


def test_select_profile_runtime_alias_override_wins_over_profile_hint():
    entry = {
        "model_recommendations": {"tier": "strong-general"},
        "hermes_model_hint": {"tier": "strong-general", "alias": "premium"},
    }
    model_map = {
        "aliases": {
            "premium": {"provider": "openrouter", "model": "premium-model"},
            "codex": {"provider": "openai-codex", "model": "gpt-5.6-sol"},
        },
        "tier_to_alias": {"strong-general": "premium"},
        "fallback_chain": {"strong-general": ["premium", "codex"]},
    }

    runtime = module.select_profile_runtime(
        entry,
        {},
        model_map=model_map,
        alias_override="codex",
    )

    assert runtime["alias"] == "codex"
    assert runtime["provider"] == "openai-codex"
    assert runtime["model"] == "gpt-5.6-sol"


def test_select_profile_runtime_normalizes_legacy_off_reasoning_to_none():
    entry = {
        "model_recommendations": {"tier": "creative-writing"},
        "hermes_model_hint": {"tier": "creative-writing", "alias": "claude"},
        "model_behavior_hints": {"reasoning_effort": "off"},
    }
    model_map = {
        "aliases": {
            "claude": {"provider": "openrouter", "model": "claude-model"},
        },
        "tier_to_alias": {"creative-writing": "claude"},
        "fallback_chain": {"creative-writing": ["claude"]},
    }

    runtime = module.select_profile_runtime(entry, {}, model_map=model_map)

    assert runtime["reasoning_effort"] == "none"


def test_build_agent_context_contains_sharper_sections():
    entry = {
        "display_name": "Test Agent",
        "role_name": "Workflow Designer",
        "tagline": "Designs systems that reduce chaos.",
        "category": "operations",
        "subcategory": "design",
        "identity_summary": "A concise identity summary.",
        "invocation_hints": ["Use for workflow design.", "Use for routing logic."],
        "avoid_for": ["Do not use for deep legal review."],
        "handoff_rules": {"delegate_to": [{"role_id": "chief-of-staff", "when": "Need leadership triage."}]},
        "skills": ["Workflow mapping", "Triage system design"],
    }
    identity_md = "# Test Agent\n\n## Working Style\n\nClear and operational."

    text = module.build_agent_context(entry, "A concise identity summary.", identity_md)

    assert "## Best Fit" in text
    assert "## Poor Fit" in text
    assert "## Handoff Rules" in text
    assert "## Default Output Expectations" in text
    assert "## Preferred Hermes Skills" in text
    assert "## Discouraged Hermes Skills" in text
    assert "Use for workflow design." in text
    assert "Do not use for deep legal review." in text


def test_infer_skill_guidance_for_content_strategy_profile():
    entry = {
        "role_name": "Content Strategist",
        "category": "marketing",
        "subcategory": "strategy",
        "slug": "content-strategist",
    }
    guidance = module.infer_skill_guidance(entry)
    assert "notion" in guidance["preferred"]
    assert "writing-plans" in guidance["discouraged"]
    assert "plan" in guidance["discouraged"]


def test_infer_skill_guidance_includes_explicit_roster_skills():
    entry = {
        "role_name": "Mac App Licensing Engineer",
        "category": "engineering",
        "subcategory": "macos-payments",
        "slug": "mac-app-licensing-engineer",
        "hermes_skills": ["mac-app-direct-licensing"],
    }

    guidance = module.infer_skill_guidance(entry)

    assert "mac-app-direct-licensing" in guidance["preferred"]


@pytest.mark.parametrize("negative_metadata", [
    {"avoid_for": ["Compliance audits belong elsewhere."]},
    {"handoff_rules": {"delegate_to": [{"role_id": "compliance-specialist"}]}},
    {"handoff_rules": {"delegate_to": [{"when": "Compliance audits need a specialist."}]}},
])
def test_route_prompt_does_not_reward_negative_metadata(negative_metadata):
    entry = {"slug": "copywriter", "role_name": "Copywriter", **negative_metadata}

    ranked = module.route_prompt("compliance", [entry])

    assert ranked[0]["score"] == 0
    assert ranked[0]["matched_terms"] == []


@pytest.mark.parametrize("token", ["qa", "sql", "rag"])
@pytest.mark.parametrize("field", ["role_name", "slug", "skills"])
def test_route_prompt_preserves_short_domain_tokens(token, field):
    specialist = {
        "slug": "z-specialist",
        "role_name": "Specialist",
        field: [token] if field == "skills" else token,
    }
    decoy = {"slug": "a-decoy", "skills": ["qatar nosql fragments"]}

    ranked = module.route_prompt(token.upper(), [decoy, specialist], top_n=2)

    assert ranked[0]["slug"] == specialist["slug"]
    assert ranked[0]["score"] > 0
    assert ranked[1]["score"] == 0
    assert ranked[1]["matched_terms"] == []


def test_route_prompt_prefers_chief_of_staff_for_planning_and_delegation_prompt():
    entries = [
        {
            "slug": "chief-of-staff",
            "role_name": "Chief of Staff",
            "category": "operations",
            "invocation_hints": ["Use for prioritization, sequencing, and delegation."],
            "skills": ["prioritization", "delegation"],
        },
        {
            "slug": "backend-architect",
            "role_name": "Backend Architect",
            "category": "engineering",
            "invocation_hints": ["Use for API, system design, and infrastructure decisions."],
            "skills": ["backend systems", "architecture"],
        },
    ]

    ranked = module.route_prompt("I need help prioritizing this week, sequencing work, and deciding what to delegate.", entries, top_n=2)

    assert ranked[0]["slug"] == "chief-of-staff"
    assert ranked[0]["score"] > ranked[1]["score"]


def test_route_prompt_prefers_backend_architect_for_api_system_design_prompt():
    entries = [
        {
            "slug": "chief-of-staff",
            "role_name": "Chief of Staff",
            "category": "operations",
            "invocation_hints": ["Use for prioritization, sequencing, and delegation."],
            "skills": ["prioritization", "delegation"],
        },
        {
            "slug": "backend-architect",
            "role_name": "Backend Architect",
            "category": "engineering",
            "invocation_hints": ["Use for API, system design, and infrastructure decisions."],
            "skills": ["backend systems", "architecture"],
        },
    ]

    ranked = module.route_prompt("Design an API and backend architecture for a lightweight workflow service.", entries, top_n=2)

    assert ranked[0]["slug"] == "backend-architect"
    assert ranked[0]["score"] > ranked[1]["score"]


@pytest.mark.parametrize("prompt", [
    "Review this pull request",
    "pull request review",
    "Review these pull requests",
])
def test_real_roster_pull_request_review_prefers_code_reviewer(prompt):
    ranked = module.route_agents(prompt, limit_to_first_50=False)

    assert ranked[0]["slug"] == "senior-code-reviewer"
    assert ranked[0]["score"] > ranked[1]["score"]


def test_in_git_repo_returns_false_when_git_is_unavailable(monkeypatch):
    def fake_run(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(module.subprocess, "run", fake_run)

    assert module.in_git_repo() is False


def test_build_run_command_uses_worktree_for_delegated_runs_inside_git_repo(monkeypatch):
    monkeypatch.setattr(module, "in_git_repo", lambda cwd=None: True)

    cmd = module.build_run_command("chief-of-staff", "Start with the top 3 priorities", delegated=True)

    assert cmd == ["hermes", "-w", "-p", "chief-of-staff", "chat", "-q", "Start with the top 3 priorities"]


def test_build_run_command_skips_worktree_for_delegated_runs_outside_git_repo(monkeypatch):
    monkeypatch.setattr(module, "in_git_repo", lambda cwd=None: False)

    cmd = module.build_run_command("chief-of-staff", "Start with the top 3 priorities", delegated=True)

    assert cmd == ["hermes", "-p", "chief-of-staff", "chat", "-q", "Start with the top 3 priorities"]


def test_run_profile_uses_delegated_command(monkeypatch):
    called = []

    def fake_call(cmd):
        called.append(cmd)
        return 0

    monkeypatch.setattr(module, "in_git_repo", lambda cwd=None: True)
    monkeypatch.setattr(module.subprocess, "call", fake_call)
    monkeypatch.setattr(module, "load_yaml", lambda path: {})
    monkeypatch.setattr(
        module,
        "load_model_map",
        lambda: {
            "aliases": {
                "premium": {"provider": "openrouter", "model": "premium-model"},
                "codex": {"provider": "openai-codex", "model": "gpt-5.6-sol"},
            },
            "tier_to_alias": {"strong-general": "premium"},
            "fallback_chain": {"strong-general": ["premium", "codex"]},
        },
    )

    result = module.run_profile("chief-of-staff", "Start with the top 3 priorities", delegated=True)

    assert result == 0
    assert called == [[
        "hermes", "-w", "-p", "chief-of-staff",
        "--provider", "openrouter", "--model", "premium-model",
        "chat", "-q", "Start with the top 3 priorities",
    ]]


def test_run_routed_profile_executes_top_match(monkeypatch):
    calls = []

    def fake_route_agents(prompt: str, top_n: int = 3, limit_to_first_50: bool = True):
        assert prompt == "Plan my week and tell me what to delegate"
        assert top_n == 3
        assert limit_to_first_50 is False
        return [
            {"slug": "chief-of-staff", "score": 20},
            {"slug": "account-manager", "score": 8},
        ]

    def fake_run_profile(
        slug: str,
        query: str | None,
        delegated: bool = False,
        alias_override: str | None = None,
        tier_override: str | None = None,
        dry_run: bool = False,
    ):
        calls.append((slug, query, delegated, alias_override, tier_override, dry_run))
        return 0

    monkeypatch.setattr(module, "route_agents", fake_route_agents)
    monkeypatch.setattr(module, "run_profile", fake_run_profile)

    result = module.run_routed_profile("Plan my week and tell me what to delegate", query="Start with the top 3 priorities", delegated=True)

    assert result == 0
    assert calls == [("chief-of-staff", "Start with the top 3 priorities", True, None, None, False)]


def test_run_routed_profile_uses_prompt_as_query_when_query_is_missing(monkeypatch):
    calls = []

    monkeypatch.setattr(module, "route_agents", lambda prompt, top_n=3, limit_to_first_50=True: [{"slug": "chief-of-staff", "score": 20}])

    def fake_run_profile(
        slug: str,
        query: str | None,
        delegated: bool = False,
        alias_override: str | None = None,
        tier_override: str | None = None,
        dry_run: bool = False,
    ):
        calls.append((slug, query, delegated, alias_override, tier_override, dry_run))
        return 0

    monkeypatch.setattr(module, "run_profile", fake_run_profile)

    result = module.run_routed_profile("Plan my week and tell me what to delegate", delegated=True)

    assert result == 0
    assert calls == [("chief-of-staff", "Plan my week and tell me what to delegate", True, None, None, False)]


@pytest.mark.parametrize("limit_to_first_50", [True, False])
@pytest.mark.parametrize("dry_run", [False, True])
def test_real_roster_nonsense_refuses_automatic_execution(monkeypatch, limit_to_first_50, dry_run):
    prompt = "flibbertigibbet zqxjkv nonsense"
    calls = []
    monkeypatch.setattr(module, "run_profile", lambda *args, **kwargs: calls.append((args, kwargs)))

    # Recommendations retain their public shape and deterministic zero-score ordering.
    ranked = module.route_agents(prompt, limit_to_first_50=limit_to_first_50)
    assert len(ranked) == 3
    assert all(item["score"] == 0 and item["matched_terms"] == [] for item in ranked)
    assert [item["slug"] for item in ranked] == sorted(item["slug"] for item in ranked)

    with pytest.raises(SystemExit, match="No matching agent found"):
        module.run_routed_profile(prompt, limit_to_first_50=limit_to_first_50, dry_run=dry_run)

    assert calls == []


@pytest.mark.parametrize("command", [["route", "task"], ["run", "--route", "task"]])
@pytest.mark.parametrize("top", ["0", "-1"])
def test_parse_args_rejects_nonpositive_top(monkeypatch, capsys, command, top):
    monkeypatch.setattr(module.sys, "argv", [str(SCRIPT_PATH), *command, "--top", top])

    with pytest.raises(SystemExit) as exc:
        module.parse_args()

    assert exc.value.code == 2
    assert "--top must be a positive integer" in capsys.readouterr().err


def test_run_routed_profile_raises_when_no_matches(monkeypatch):
    monkeypatch.setattr(module, "route_agents", lambda prompt, top_n=3, limit_to_first_50=True: [])

    try:
        module.run_routed_profile("Unrouteable task")
    except SystemExit as exc:
        assert "No matching agent found" in str(exc)
    else:
        raise AssertionError("Expected SystemExit when no matches are returned")


def test_default_routing_covers_specialists_beyond_first_50():
    assert module.route_agents("frontend developer responsive components")[0]["slug"] == "frontend-developer"
    assert module.route_agents("frontend developer responsive components") == module.route_agents("frontend developer responsive components", limit_to_first_50=False)


@pytest.mark.parametrize("brief,expected", [
    ("Design a Flowplan database with calendar views", "flowplan-architect"),
    ("Read the Dust Wave Flowplan wiki", "flowplan-architect"),
    ("Design a Notion workspace", "notion-architect"),
    ("Import my data from Notion to Flowplan", "notion-architect"),
])
def test_destination_specific_workspace_routing(brief, expected):
    assert module.route_agents(brief, top_n=1)[0]["slug"] == expected


def test_workspace_guidance_keeps_notion_and_shares_the_new_procedure():
    entry = module.validate_agent_dir(SCRIPT_PATH.parents[1] / "content-strategist")
    preferred = module.infer_skill_guidance(entry)["preferred"]
    assert {"notion", "flowplan-workspace"} <= set(preferred)
    text = module.build_agent_context(entry, "Summary", "Identity")
    assert "Clarify ambiguous writes" in text and "Never switch providers" in text
