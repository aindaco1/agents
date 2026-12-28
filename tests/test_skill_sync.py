from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


codex_sync = load_module("sync_codex_skills", ROOT / "scripts" / "sync_codex_skills.py")
portable_sync = load_module(
    "sync_portable_skills", ROOT / "scripts" / "sync_portable_skills.py"
)


def test_repo_portable_skills_are_cross_compatible():
    skills = portable_sync.discover_portable_skills(ROOT)
    names = {skill.name for skill in skills}

    assert names == {
        "alonso-film-feedback",
        "anti-machine-writing-editorial-pass",
        "build-iterated-agentic-loop",
        "design-control-loop",
        "development-task",
        "dustwave-design-references",
        "open-design-studio",
        "dustwave-equipment-intake",
        "dustwave-flowplan-equipment-intake",
        "flowplan-business-card",
        "flowplan-daily-brief",
        "flowplan-meeting",
        "flowplan-opportunity",
        "flowplan-workspace",
        "notion-migrate",
        "review-development-lessons",
        "improve-agent-instructions",
        "interface-interaction-review",
        "user-delight",
        "buyer-panel-simulation",
        "campaign-brief",
        "competitor-ad-review",
        "customer-feedback-audit",
        "narrow-react-prop-types",
        "show-me",
        "visual-pr",
        "constrained-humanization-editing",
        "desktop-app-updater-release-validation",
        "humanizer",
        "film-subtitle-editing",
        "gonzo-reference-rewrite-pass",
        "reference-style-rewriting",
        "writing-craft-library",
        "iterative-ai-detector-humanization",
        "jev-evaluation",
        "macos-dmg-release-validation",
        "research-paper-authoring",
        "public-web-capture",
        "search-performance-review",
        "reviewer-panel",
        "wiki-research",
        "rough-sketch-vectorization",
        "vector-artwork-reconstruction",
        "web-application-builder",
    }
    for skill in skills:
        frontmatter = portable_sync.validate_skill_dir(skill.source, skill.category)
        related = frontmatter.metadata["hermes"]["related_skills"]
        assert set(related) <= names


def test_portable_skill_profile_links_match_aggregate_roster():
    aggregate = {
        entry["role_id"]: entry
        for entry in json.loads((ROOT / "roster.json").read_text(encoding="utf-8"))[
            "agents"
        ]
    }
    expected_links = {
        "notion-architect": ["notion-migrate"],
        "flowplan-architect": ["flowplan-workspace", "dustwave-flowplan-equipment-intake", "notion-migrate"],
        "core-development-generalist": ["development-task", "visual-pr", "show-me"],
        "senior-code-reviewer": ["development-task", "visual-pr"],
        "design-director": ["reviewer-panel", "dustwave-design-references", "open-design-studio"],
        "design-generalist": ["dustwave-design-references", "open-design-studio"],
        "frontend-developer": ["dustwave-design-references", "open-design-studio", "user-delight"],
        "motion-designer": ["dustwave-design-references", "open-design-studio", "user-delight"],
        "visual-designer": ["dustwave-design-references", "open-design-studio"],
        "ui-designer": ["interface-interaction-review", "dustwave-design-references", "open-design-studio", "user-delight"],
        "ui-ux-engineer": ["interface-interaction-review", "dustwave-design-references", "open-design-studio", "user-delight"],
        "presentation-designer": ["open-design-studio"],
        "market-researcher": ["buyer-panel-simulation", "reviewer-panel", "customer-feedback-audit"],
        "competitive-intelligence-analyst": ["reviewer-panel", "competitor-ad-review"],
        "marketing-generalist": ["campaign-brief"],
        "paid-ads-manager": ["campaign-brief", "competitor-ad-review"],
        "product-marketing-manager": ["reviewer-panel", "campaign-brief"],
        "email-marketer": ["campaign-brief"],
        "social-media-manager": ["campaign-brief"],
        "tiktok-reels-strategist": ["campaign-brief"],
        "growth-marketer": ["campaign-brief"],
        "copywriter": ["campaign-brief"],
        "data-researcher": ["public-web-capture"],
        "academic-writer": ["research-paper-authoring", "humanizer"],
        "academic-researcher": ["research-paper-authoring", "humanizer", "reviewer-panel"],
        "research-analyst": ["reviewer-panel", "wiki-research"],
        "vector-reconstruction-designer": ["vector-artwork-reconstruction", "rough-sketch-vectorization"],
        "agent-performance-analyst": ["jev-evaluation", "review-development-lessons"],
        "ai-workflow-designer": ["jev-evaluation", "review-development-lessons"],
        "prompt-engineer": ["jev-evaluation"],
        "web-application-builder": ["web-application-builder"],
        "desktop-application-builder": [
            "desktop-app-updater-release-validation",
            "macos-dmg-release-validation",
        ],
        "devops-engineer": [
            "desktop-app-updater-release-validation",
            "macos-dmg-release-validation",
        ],
    }
    for slug, skills in expected_links.items():
        profile = json.loads(
            (ROOT / slug / "roster_entry.json").read_text(encoding="utf-8")
        )
        assert profile == aggregate[slug]
        assert profile["hermes_skills"] == skills

    for slug in (
        "desktop-application-builder",
        "product-marketing-docs-builder",
        "mac-app-licensing-engineer",
    ):
        profile = json.loads(
            (ROOT / slug / "roster_entry.json").read_text(encoding="utf-8")
        )
        assert profile == aggregate[slug]
        assert f"${slug}" in profile["codex_interface"]["default_prompt"]


def test_portable_skill_sync_round_trip(tmp_path: Path):
    skill = next(
        skill
        for skill in portable_sync.discover_portable_skills(ROOT)
        if skill.name == "desktop-app-updater-release-validation"
    )
    destination = tmp_path / "skills" / skill.name

    assert portable_sync.sync_package(skill, destination, check=False) == "created"
    assert portable_sync.sync_package(skill, destination, check=True) == "unchanged"
    assert (destination / "SKILL.md").read_bytes() == (
        skill.source / "SKILL.md"
    ).read_bytes()
    assert (destination / "agents" / "openai.yaml").is_file()


def test_portable_skill_rejects_codex_incompatible_frontmatter(tmp_path: Path):
    skill_dir = tmp_path / "software-development" / "bad-skill"
    (skill_dir / "agents").mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: bad-skill\n"
        'description: "Use when testing a bad skill."\n'
        'author: "Top-level author is not portable"\n'
        "metadata:\n"
        "  hermes:\n"
        "    tags: [test]\n"
        "    related_skills: []\n"
        "---\n\n"
        "# Bad Skill\n",
        encoding="utf-8",
    )
    (skill_dir / "agents" / "openai.yaml").write_text(
        "interface:\n"
        '  display_name: "Bad Skill"\n'
        '  short_description: "Test an intentionally invalid skill"\n'
        '  default_prompt: "Use $bad-skill to test."\n',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Codex-incompatible frontmatter"):
        portable_sync.validate_skill_dir(skill_dir, "software-development")


def test_codex_interface_overrides_generated_ui_metadata():
    entry = {
        "role_id": "desktop-application-builder",
        "role_name": "Desktop Application Builder",
        "codex_interface": {
            "display_name": "Desktop Application Builder",
            "short_description": "Build complete cross-platform desktop apps",
            "default_prompt": (
                "Use $desktop-application-builder to build a desktop app."
            ),
        },
    }

    generated = codex_sync.default_openai_yaml(entry)

    assert 'default_prompt: "Use $desktop-application-builder' in generated
    assert "Build complete cross-platform desktop apps" in generated


def test_codex_mirror_exposes_procedure_links_without_inlining_packages(tmp_path: Path):
    profile = tmp_path / "test-agent"
    profile.mkdir()
    (profile / "IDENTITY_SUMMARY.md").write_text("# Test\n\nShort identity.")
    (profile / "IDENTITY.md").write_text("# Test\n\nFull identity.")
    entry = {
        "role_id": "test-agent", "display_name": "Test", "role_name": "Tester",
        "emoji": "", "hermes_skills": ["jev-evaluation", "jev-evaluation"],
    }
    body = codex_sync.build_body(tmp_path, entry)
    assert "## Procedure Skills" in body
    assert body.count("$jev-evaluation") == 1
    assert "Load only when relevant" in body
    assert "Full identity." in body


def test_codex_interface_requires_explicit_skill_invocation():
    entry = {
        "role_id": "desktop-application-builder",
        "role_name": "Desktop Application Builder",
        "codex_interface": {
            "display_name": "Desktop Application Builder",
            "short_description": "Build complete cross-platform desktop apps",
            "default_prompt": "Build a desktop app.",
        },
    }

    with pytest.raises(SystemExit, match=r"must mention \$desktop-application-builder"):
        codex_sync.default_openai_yaml(entry)


def test_codex_sync_repairs_missing_ui_metadata(tmp_path: Path):
    repo = tmp_path / "repo"
    destination = tmp_path / "codex-skills"
    profile = repo / "test-agent"
    profile.mkdir(parents=True)
    entry = {
        "role_id": "test-agent",
        "slug": "test-agent",
        "display_name": "Test Agent",
        "role_name": "Test Agent",
        "emoji": "🧪",
        "tagline": "Exercises the skill synchronizer",
        "skills": [],
        "avoid_for": [],
        "handoff_rules": {"delegate_to": []},
        "codex_interface": {
            "display_name": "Test Agent",
            "short_description": "Exercise Codex skill synchronization",
            "default_prompt": "Use $test-agent to exercise this test task.",
        },
    }
    (repo / "roster.json").write_text(
        json.dumps({"agents": [entry]}), encoding="utf-8"
    )
    (profile / "IDENTITY_SUMMARY.md").write_text(
        "# Test Agent\n\nCompact identity.", encoding="utf-8"
    )
    (profile / "IDENTITY.md").write_text(
        "# Test Agent\n\nFull identity.", encoding="utf-8"
    )
    (profile / "roster_entry.json").write_text(
        json.dumps(entry), encoding="utf-8"
    )

    skill_dir = destination / "test-agent"
    skill_dir.mkdir(parents=True)
    skill_content = (
        codex_sync.build_frontmatter(entry)
        + "\n"
        + codex_sync.build_body(repo, entry)
    )
    (skill_dir / "SKILL.md").write_text(skill_content, encoding="utf-8")

    command = [
        sys.executable,
        str(ROOT / "scripts" / "sync_codex_skills.py"),
        "--repo",
        str(repo),
        "--dest",
        str(destination),
    ]
    planned = subprocess.run(command + ["--plan"], text=True, capture_output=True, check=False)
    assert planned.returncode == 0, planned.stderr
    synced = subprocess.run(command + ["--apply", json.loads(planned.stdout)["plan_hash"]], text=True, capture_output=True, check=False)
    assert synced.returncode == 0, synced.stderr
    metadata = (skill_dir / "agents" / "openai.yaml").read_text(encoding="utf-8")
    assert "Use $test-agent" in metadata

    checked = subprocess.run(
        command + ["--check"], text=True, capture_output=True, check=False
    )
    assert checked.returncode == 0, checked.stdout + checked.stderr


@pytest.mark.parametrize('slug', ['core-development-generalist', 'senior-code-reviewer'])
def test_evidence_pilot_profile_guidance_reaches_both_runtimes(slug):
    roster = load_module('evidence_roster', ROOT / 'scripts' / 'hermes_agent_roster.py')
    profile = ROOT / slug
    entry = json.loads((profile / 'roster_entry.json').read_text())
    summary = (profile / 'IDENTITY_SUMMARY.md').read_text()
    identity = (profile / 'IDENTITY.md').read_text()
    codex = codex_sync.build_body(ROOT, entry)
    hermes = roster.build_agent_context(entry, summary, identity)
    for rendered in (codex, hermes):
        assert summary.strip() in rendered
        for skill in entry['hermes_skills']:
            assert skill in rendered
    packages = {s.name: s for s in portable_sync.discover_portable_skills(ROOT)}
    for skill in entry['hermes_skills']:
        assert skill in packages
    source = packages['development-task'].source
    assert (source / 'references' / 'acceptance-evidence.md').is_file()
    assert 'references/acceptance-evidence.md' in (source / 'SKILL.md').read_text()
