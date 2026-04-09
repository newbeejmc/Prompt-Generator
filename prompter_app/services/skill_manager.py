from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class SkillSelection:
    template_name: str
    primary_path: str
    secondary_paths: list[str]
    skill_context: str
    skill_hash: str


class SkillManager:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.skills_dir = root / "skills"
        self.mapping_file = self.skills_dir / "skill_mapping.json"
        self._mapping = self._load_mapping()

    def resolve(self, template_name: str) -> SkillSelection:
        mapping = self._mapping
        default_skill = mapping.get("default_skill", "general.md")
        templates = mapping.get("templates", {})
        entry = templates.get(template_name, {})

        primary = entry.get("primary", default_skill)
        secondary = entry.get("secondary", [])
        if not isinstance(secondary, list):
            secondary = []
        secondary = secondary[:2]

        primary_file = self._safe_file(primary, fallback=default_skill)
        secondary_files = [self._safe_file(name, fallback=default_skill) for name in secondary]
        secondary_files = [p for p in secondary_files if p != primary_file]

        primary_text = self._extract_key_sections(primary_file.read_text(encoding="utf-8", errors="ignore"))
        secondary_texts = []
        for f in secondary_files:
            secondary_texts.append(self._extract_key_sections(f.read_text(encoding="utf-8", errors="ignore")))

        context_blocks = [
            f"[Primary Skill: {primary_file.name}]",
            primary_text,
        ]
        for idx, txt in enumerate(secondary_texts):
            context_blocks.extend([f"[Secondary Skill {idx + 1}: {secondary_files[idx].name}]", txt])

        context = "\n\n".join([b.strip() for b in context_blocks if b.strip()]).strip()
        skill_hash = self._hash(primary_file.read_text(encoding="utf-8", errors="ignore") + "\n".join(
            [f.read_text(encoding="utf-8", errors="ignore") for f in secondary_files]
        ))

        return SkillSelection(
            template_name=template_name,
            primary_path=str(primary_file),
            secondary_paths=[str(p) for p in secondary_files],
            skill_context=context[:2000],
            skill_hash=skill_hash,
        )

    def _load_mapping(self) -> dict:
        if not self.mapping_file.exists():
            return {"default_skill": "general.md", "templates": {}}
        try:
            raw = self.mapping_file.read_text(encoding="utf-8-sig")
            payload = json.loads(raw)
            if isinstance(payload, dict):
                return payload
        except Exception:
            pass
        return {"default_skill": "general.md", "templates": {}}

    def _safe_file(self, name: str, fallback: str) -> Path:
        if not name:
            name = fallback
        file_path = self.skills_dir / name
        if file_path.exists():
            return file_path
        fallback_path = self.skills_dir / fallback
        if fallback_path.exists():
            return fallback_path
        # Ensure hard fallback always exists.
        fallback_path.write_text(
            "## 目标\n输出结构化结果。\n\n## 约束\n保证可执行与可验证。\n\n## 输出\n按章节组织。\n",
            encoding="utf-8",
        )
        return fallback_path

    def _extract_key_sections(self, text: str) -> str:
        lines = text.splitlines()
        sections: list[tuple[str, list[str]]] = []
        current_title = "root"
        current_body: list[str] = []
        for line in lines:
            if line.strip().startswith("##"):
                if current_body:
                    sections.append((current_title, current_body))
                current_title = line.strip().lstrip("#").strip()
                current_body = []
            else:
                current_body.append(line)
        if current_body:
            sections.append((current_title, current_body))

        keys = ("目标", "约束", "输出", "验收", "流程", "goal", "constraint", "output", "accept", "flow")
        picked: list[str] = []
        for title, body in sections:
            t = title.lower()
            if any(k in t for k in keys):
                block = f"## {title}\n" + "\n".join(body).strip()
                picked.append(block.strip())

        if not picked:
            cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
            return cleaned[:1200]

        joined = "\n\n".join(picked).strip()
        return joined[:1600]

    def _hash(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
