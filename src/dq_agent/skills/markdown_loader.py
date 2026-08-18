"""Load skills from Markdown files with YAML front matter."""

import re
from pathlib import Path
from typing import Optional, Any
import yaml


class SkillMarkdownParser:
    """Parse skill definitions from Markdown files with YAML front matter."""

    @staticmethod
    def parse(markdown_content: str) -> dict[str, Any]:
        """
        Parse a markdown file with YAML front matter.

        Expected format:
        ```
        ---
        name: skill_name
        description: "..."
        ...
        ---

        # Markdown content
        ```

        Returns:
        {
            "metadata": {...},
            "content": "markdown body",
            "sql_template": "optional SQL template extracted from markdown"
        }
        """
        # Match front matter
        front_matter_match = re.match(r"^---\n(.*?)\n---\n", markdown_content, re.DOTALL)
        if not front_matter_match:
            raise ValueError("Markdown must start with YAML front matter (---...---)")

        front_matter_text = front_matter_match.group(1)
        content_start = front_matter_match.end()
        content = markdown_content[content_start:].strip()

        # Parse YAML
        try:
            metadata = yaml.safe_load(front_matter_text) or {}
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in front matter: {e}")

        # Extract SQL template if present (fenced code block with language=sql)
        sql_template = None
        sql_match = re.search(r"```(?:sql|jinja2)\n(.*?)\n```", content, re.DOTALL)
        if sql_match:
            sql_template = sql_match.group(1)

        return {
            "metadata": metadata,
            "content": content,
            "sql_template": sql_template,
        }


class SkillMarkdownLoader:
    """Load all skills from markdown files in a directory."""

    def __init__(self, skills_dir: Path):
        self.skills_dir = Path(skills_dir)

    def load_skill(self, skill_name: str) -> dict[str, Any]:
        """Load a single skill by name."""
        skill_path = self.skills_dir / skill_name / "skill.md"
        if not skill_path.exists():
            raise FileNotFoundError(f"Skill markdown not found: {skill_path}")

        with open(skill_path) as f:
            content = f.read()

        parsed = SkillMarkdownParser.parse(content)
        parsed["skill_name"] = skill_name
        return parsed

    def load_all_skills(self) -> dict[str, dict[str, Any]]:
        """Load all skills from the skills directory."""
        skills = {}
        for skill_dir in self.skills_dir.iterdir():
            if skill_dir.is_dir() and (skill_dir / "skill.md").exists():
                try:
                    skill = self.load_skill(skill_dir.name)
                    skills[skill_dir.name] = skill
                except Exception as e:
                    print(f"Warning: Failed to load skill '{skill_dir.name}': {e}")
        return skills

    def get_skill_manifest(self, skill_name: str) -> dict[str, Any]:
        """Get just the metadata/manifest for a skill."""
        skill = self.load_skill(skill_name)
        return skill["metadata"]

    def list_skills(self) -> list[str]:
        """List all available skill names."""
        skills = []
        for skill_dir in self.skills_dir.iterdir():
            if skill_dir.is_dir() and (skill_dir / "skill.md").exists():
                skills.append(skill_dir.name)
        return sorted(skills)

    def list_skills_for_layer(self, layer: str) -> list[str]:
        """List skills applicable to a layer."""
        applicable = []
        for skill_name in self.list_skills():
            try:
                manifest = self.get_skill_manifest(skill_name)
                if layer in manifest.get("applicable_layers", []):
                    applicable.append(skill_name)
            except Exception:
                pass
        return applicable
