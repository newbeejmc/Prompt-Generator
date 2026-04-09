from __future__ import annotations

import re
from dataclasses import dataclass

from prompter_app.services.ai_service import AIService


@dataclass
class BuildOptions:
    language: str
    template: str
    skill_context: str = ""
    skill_hash: str = ""


class QuestionBuilder:
    def build_questions(self, source_text: str, options: BuildOptions, ai: AIService | None = None) -> str:
        if ai and ai.is_ready():
            text = self._build_questions_by_ai(source_text, options, ai)
        else:
            text = self._build_questions_locally(source_text, options)
        return self._sanitize(text)

    def build_final_prompt(
        self,
        source_text: str,
        questions_text: str,
        options: BuildOptions,
        ai: AIService | None = None,
    ) -> str:
        if ai and ai.is_ready():
            text = self._build_prompt_by_ai(source_text, questions_text, options, ai)
        else:
            text = self._build_prompt_locally(source_text, questions_text, options)
        return self._sanitize(text)

    def _build_questions_by_ai(self, source_text: str, options: BuildOptions, ai: AIService) -> str:
        lang = "中文" if options.language == "zh" else "English"
        system = (
            f"你是需求分析专家，请用{lang}输出稳定、结构化的问题树。"
            "必须遵循固定格式："
            "\n## 目标##\nQ:...\nQ:..."
            "\n## 边界##\nQ:..."
            "\n## 约束##\nQ:..."
            "\n## 验收##\nQ:..."
            "\n每部分至少1个问题，总计8-12个问题。"
            "\n禁止输出<think>和解释性废话。"
        )
        user = (
            f"模板: {options.template}\n"
            f"skill_hash: {options.skill_hash}\n"
            f"技能关键段:\n{options.skill_context[:1800]}\n\n"
            f"需求:\n{source_text[:12000]}"
        )
        return ai.chat([{"role": "system", "content": system}, {"role": "user", "content": user}], temperature=0.05)

    def _build_prompt_by_ai(self, source_text: str, questions_text: str, options: BuildOptions, ai: AIService) -> str:
        lang = "中文" if options.language == "zh" else "English"
        system = (
            f"你是提示词工程专家，请用{lang}输出稳定的最终提示词。"
            "必须严格包含以下6个章节：角色、目标、输入、约束、输出格式、验收标准。"
            "同类输入应保持风格与结构一致。"
            "禁止输出<think>和额外说明。"
        )
        user = (
            f"模板: {options.template}\n"
            f"skill_hash: {options.skill_hash}\n"
            f"技能关键段:\n{options.skill_context[:1800]}\n\n"
            f"原始需求:\n{source_text[:10000]}\n\n"
            f"问题树文档:\n{questions_text[:7000]}"
        )
        return ai.chat([{"role": "system", "content": system}, {"role": "user", "content": user}], temperature=0.05)

    def _build_questions_locally(self, source_text: str, options: BuildOptions) -> str:
        if options.language == "en":
            return (
                "## Goals##\n"
                "Q:What is the one core success metric?\n"
                "Q:Who is the primary user and first pain point?\n\n"
                "## Scope##\n"
                "Q:What is mandatory in MVP?\n"
                "Q:What is explicitly out of scope?\n\n"
                "## Constraints##\n"
                "Q:What are constraints on stack, timeline and quality?\n"
                "Q:What failure fallback should be kept?\n\n"
                "## Acceptance##\n"
                "Q:How to verify quality and usability?\n"
                "Q:What output structure must be delivered?"
            )
        return (
            "## 目标##\n"
            "Q:这个项目唯一的成功指标是什么？\n"
            "Q:首要目标用户是谁，优先解决什么痛点？\n\n"
            "## 边界##\n"
            "Q:MVP 必须交付哪些能力？\n"
            "Q:MVP 明确不做哪些内容？\n\n"
            "## 约束##\n"
            "Q:技术栈、周期、质量上的硬约束是什么？\n"
            "Q:失败场景下的兜底策略是什么？\n\n"
            "## 验收##\n"
            "Q:如何验证输出质量可用？\n"
            "Q:最终交付物必须包含哪些结构？"
        )

    def _build_prompt_locally(self, source_text: str, questions_text: str, options: BuildOptions) -> str:
        if options.language == "en":
            return (
                "# Role\nYou are a senior AI product engineer.\n\n"
                "# Goal\nDeliver an executable implementation prompt.\n\n"
                "# Input\n"
                f"{source_text[:3500]}\n\n"
                "# Constraints\n- Keep architecture modular and maintainable.\n\n"
                "# Output Format\n- Structured implementation plan\n\n"
                "# Acceptance Criteria\n- Clear, testable, and executable outcomes."
            )
        return (
            "# 角色\n你是一名资深 AI 产品与工程架构师。\n\n"
            "# 目标\n输出可直接执行开发的稳定提示词。\n\n"
            "# 输入\n"
            f"{source_text[:3500]}\n\n"
            "# 约束\n- 架构模块化，可维护。\n\n"
            "# 输出格式\n- 结构化实施方案\n\n"
            "# 验收标准\n- 结果清晰、可测试、可执行。"
        )

    def _sanitize(self, text: str) -> str:
        if not text:
            return ""
        text = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.I)
        text = re.sub(r"```(?:markdown|text)?\n([\s\S]*?)```", r"\1", text)
        return text.strip()
