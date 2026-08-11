from __future__ import annotations

import json
import random
import re
from collections.abc import Mapping, Sequence
from typing import Any, cast

from cuttlefish.domain import (
    CompletionContext,
    CompletionResult,
    FinishReason,
    GeneratedToolCall,
    ToolDefinition,
)
from cuttlefish.errors import CuttlefishError


def latest_user_text(context: CompletionContext) -> str:
    return next(
        (
            message.content.strip()
            for message in reversed(context.messages)
            if message.role == "user" and message.content and message.content.strip()
        ),
        "",
    )


class EchoStrategy:
    name = "echo"

    async def complete(
        self, context: CompletionContext, config: Mapping[str, Any]
    ) -> CompletionResult:
        text = latest_user_text(context) or str(
            config.get("empty_fallback", "Say something and I will echo it.")
        )
        maximum = int(config.get("maximum_characters", 65_536))
        if config.get("include_role_label"):
            text = f"user: {text}"
        return CompletionResult(
            content=f"{config.get('prefix', '')}{text[:maximum]}{config.get('suffix', '')}"
        )


class FixedStrategy:
    name = "fixed"

    async def complete(
        self, context: CompletionContext, config: Mapping[str, Any]
    ) -> CompletionResult:
        del context
        return CompletionResult(
            content=str(config.get("content", "This is a deterministic Cuttlefish response."))
        )


_REFLECTIONS = {
    "am": "are",
    "are": "am",
    "i": "you",
    "i'd": "you would",
    "i'll": "you will",
    "i'm": "you are",
    "me": "you",
    "my": "your",
    "myself": "yourself",
    "was": "were",
    "you": "I",
    "you'd": "I would",
    "you'll": "I will",
    "you're": "I am",
    "your": "my",
    "yours": "mine",
}


def _reflect_with(phrase: str, reflections: Mapping[str, str]) -> str:
    words = re.findall(r"[\w'’]+|[^\w'’]+", phrase.strip(), re.UNICODE)
    return "".join(reflections.get(word.lower(), word) for word in words).strip(" .?!")


def reflect(phrase: str) -> str:
    return _reflect_with(phrase, _REFLECTIONS)


_ELIZA_RULES: tuple[tuple[re.Pattern[str], tuple[str, ...]], ...] = (
    (
        re.compile(r"^\s*(?:hello|hi|hey)\b", re.I),
        ("Hello. What would you like to test today?", "Hello. What is on your mind?"),
    ),
    (
        re.compile(r"\bI\s+(?:am|'m)\s+(.+?)[.!?]*$", re.I),
        ("How long have you been {0}?", "What makes being {0} significant to you?"),
    ),
    (
        re.compile(r"\bI\s+feel\s+(.+?)[.!?]*$", re.I),
        ("What leads you to feel {0}?", "When do you most notice feeling {0}?"),
    ),
    (
        re.compile(r"\bI\s+(?:want|wish|need)\s+(.+?)[.!?]*$", re.I),
        ("What would it mean if you had {0}?", "What is one step toward {0}?"),
    ),
    (
        re.compile(r"\bbecause\s+(.+?)[.!?]*$", re.I),
        ("Is {0} the main reason?", "What else follows from {0}?"),
    ),
    (
        re.compile(r"\b(?:mother|father|family|sister|brother)\b", re.I),
        ("Tell me more about the people close to you.",),
    ),
    (
        re.compile(r"\b(?:computer|machine|server|pipeline|test)\b", re.I),
        ("What concerns you most about that system?", "How does that affect your testing?"),
    ),
    (re.compile(r"\b(always|never)\b", re.I), ("Can you think of an exception to '{0}'?",)),
    (
        re.compile(r"^(.+\?)\s*$", re.I),
        ("What answer would be most useful to you?", "What makes that question important now?"),
    ),
)

_GERMAN_REFLECTIONS = {
    "bin": "bist",
    "bist": "bin",
    "dich": "mich",
    "dein": "mein",
    "deine": "meine",
    "deinem": "meinem",
    "deinen": "meinen",
    "deiner": "meiner",
    "deines": "meines",
    "dir": "mir",
    "du": "ich",
    "habe": "hast",
    "hast": "habe",
    "ich": "du",
    "mein": "dein",
    "meine": "deine",
    "meinem": "deinem",
    "meinen": "deinen",
    "meiner": "deiner",
    "meines": "deines",
    "mich": "dich",
    "mir": "dir",
    "werde": "wirst",
    "wirst": "werde",
}

_GERMAN_ELIZA_RULES: tuple[tuple[re.Pattern[str], tuple[str, ...]], ...] = (
    (
        re.compile(r"^\s*(?:hallo|hi|hey|guten\s+tag)\b", re.I),
        ("Hallo. Worüber möchtest du heute sprechen?", "Hallo. Was beschäftigt dich?"),
    ),
    (
        re.compile(r"\bich\s+bin\s+(.+?)[.!?]*$", re.I),
        ("Seit wann bist du {0}?", "Was bedeutet es für dich, {0} zu sein?"),
    ),
    (
        re.compile(r"\bich\s+fühle\s+mich\s+(.+?)[.!?]*$", re.I),
        ("Was führt dazu, dass du dich {0} fühlst?", "Wann fühlst du dich besonders {0}?"),
    ),
    (
        re.compile(r"\bich\s+(?:will|möchte|brauche|wünsche\s+mir)\s+(.+?)[.!?]*$", re.I),
        (
            "Was würde es für dich bedeuten, {0} zu bekommen?",
            "Was wäre ein Schritt in Richtung {0}?",
        ),
    ),
    (
        re.compile(r"\bweil\s+(.+?)[.!?]*$", re.I),
        ("Ist {0} der wichtigste Grund?", "Was folgt noch daraus, dass {0}?"),
    ),
    (
        re.compile(r"\b(?:mutter|vater|familie|schwester|bruder)\b", re.I),
        ("Erzähl mir mehr über die Menschen, die dir nahestehen.",),
    ),
    (
        re.compile(r"\b(?:computer|maschine|server|pipeline|test|tests)\b", re.I),
        (
            "Was beunruhigt dich an diesem System am meisten?",
            "Wie wirkt sich das auf deine Tests aus?",
        ),
    ),
    (
        re.compile(r"\b(immer|nie)\b", re.I),
        ("Fällt dir eine Ausnahme zu „{0}“ ein?",),
    ),
    (
        re.compile(r"^(.+\?)\s*$", re.I),
        ("Welche Antwort wäre für dich am hilfreichsten?", "Warum ist diese Frage gerade wichtig?"),
    ),
)

_FRENCH_REFLECTIONS = {
    "ai": "avez",
    "avez": "ai",
    "êtes": "suis",
    "j'ai": "vous avez",
    "j'aimerais": "vous aimeriez",
    "je": "vous",
    "ma": "votre",
    "me": "vous",
    "mes": "vos",
    "moi": "vous",
    "mon": "votre",
    "suis": "êtes",
    "toi": "moi",
    "ton": "mon",
    "ta": "ma",
    "tes": "mes",
    "tu": "je",
    "votre": "mon",
    "vos": "mes",
    "vous": "je",
}

_FRENCH_ELIZA_RULES: tuple[tuple[re.Pattern[str], tuple[str, ...]], ...] = (
    (
        re.compile(r"^\s*(?:bonjour|salut|bonsoir|coucou)\b", re.I),
        (
            "Bonjour. De quoi souhaitez-vous parler aujourd’hui ?",
            "Bonjour. Qu’est-ce qui vous préoccupe ?",
        ),
    ),
    (
        re.compile(r"\bje\s+suis\s+(.+?)[.!?]*$", re.I),
        ("Depuis quand êtes-vous {0} ?", "Que signifie pour vous le fait d’être {0} ?"),
    ),
    (
        re.compile(r"\bje\s+me\s+sens\s+(.+?)[.!?]*$", re.I),
        (
            "Qu’est-ce qui vous amène à vous sentir {0} ?",
            "Quand vous sentez-vous particulièrement {0} ?",
        ),
    ),
    (
        re.compile(
            r"\b(?:je\s+(?:veux|voudrais|souhaite|désire)|j['’]ai\s+besoin\s+de)\s+(.+?)[.!?]*$",
            re.I,
        ),
        (
            "Que représenterait pour vous le fait d’obtenir {0} ?",
            "Quel serait un premier pas vers {0} ?",
        ),
    ),
    (
        re.compile(r"\bparce\s+que\s+(.+?)[.!?]*$", re.I),
        (
            "Est-ce la raison principale : {0} ?",
            "Quelles autres conséquences voyez-vous dans le fait que {0} ?",
        ),
    ),
    (
        re.compile(r"\b(?:mère|père|famille|sœur|soeur|frère|frere)\b", re.I),
        ("Parlez-moi davantage des personnes qui vous sont proches.",),
    ),
    (
        re.compile(r"\b(?:ordinateur|machine|serveur|pipeline|test|tests)\b", re.I),
        (
            "Qu’est-ce qui vous préoccupe le plus dans ce système ?",
            "Quel effet cela a-t-il sur vos tests ?",
        ),
    ),
    (
        re.compile(r"\b(toujours|jamais)\b", re.I),
        ("Pouvez-vous imaginer une exception à « {0} » ?",),
    ),
    (
        re.compile(r"^(.+\?)\s*$", re.I),
        (
            "Quelle réponse vous serait la plus utile ?",
            "Pourquoi cette question est-elle importante maintenant ?",
        ),
    ),
)


def _eliza_completion(
    context: CompletionContext,
    *,
    rules: tuple[tuple[re.Pattern[str], tuple[str, ...]], ...],
    reflections: Mapping[str, str],
    empty_response: str,
    fallbacks: tuple[str, ...],
) -> CompletionResult:
    text = latest_user_text(context)
    if not text:
        return CompletionResult(content=empty_response)
    rng = random.Random(context.seed)
    for pattern, templates in rules:
        match = pattern.search(text)
        if match:
            captured = _reflect_with(match.group(1), reflections) if match.lastindex else ""
            return CompletionResult(
                content=templates[rng.randrange(len(templates))].format(captured)
            )
    return CompletionResult(content=fallbacks[rng.randrange(len(fallbacks))])


class ElizaStrategy:
    name = "eliza"

    async def complete(
        self, context: CompletionContext, config: Mapping[str, Any]
    ) -> CompletionResult:
        del config
        return _eliza_completion(
            context,
            rules=_ELIZA_RULES,
            reflections=_REFLECTIONS,
            empty_response="What would you like to talk about?",
            fallbacks=(
                "Please tell me more about that.",
                "What part of that stands out to you?",
                "How does that connect to what you said before?",
                "What would you like to happen next?",
            ),
        )


class GermanElizaStrategy:
    name = "eliza_german"

    async def complete(
        self, context: CompletionContext, config: Mapping[str, Any]
    ) -> CompletionResult:
        del config
        return _eliza_completion(
            context,
            rules=_GERMAN_ELIZA_RULES,
            reflections=_GERMAN_REFLECTIONS,
            empty_response="Worüber möchtest du sprechen?",
            fallbacks=(
                "Bitte erzähl mir mehr davon.",
                "Welcher Teil davon fällt dir besonders auf?",
                "Wie hängt das mit dem zusammen, was du zuvor gesagt hast?",
                "Was soll als Nächstes geschehen?",
            ),
        )


class FrenchElizaStrategy:
    name = "eliza_french"

    async def complete(
        self, context: CompletionContext, config: Mapping[str, Any]
    ) -> CompletionResult:
        del config
        return _eliza_completion(
            context,
            rules=_FRENCH_ELIZA_RULES,
            reflections=_FRENCH_REFLECTIONS,
            empty_response="De quoi souhaitez-vous parler ?",
            fallbacks=(
                "Pouvez-vous m’en dire davantage ?",
                "Quelle partie de cela vous paraît la plus importante ?",
                "Quel lien voyez-vous avec ce que vous avez dit auparavant ?",
                "Que souhaiteriez-vous voir se produire ensuite ?",
            ),
        )


class JsonStrategy:
    name = "json"

    async def complete(
        self, context: CompletionContext, config: Mapping[str, Any]
    ) -> CompletionResult:
        value = config.get("object", {"message": latest_user_text(context), "mock": True})
        return CompletionResult(
            content=json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        )


def _schema_value(schema: Mapping[str, Any], *, depth: int, max_depth: int, name: str) -> Any:
    if depth > max_depth:
        raise CuttlefishError(
            "Tool schema exceeds the configured maximum depth.",
            param="tools",
            code="tool_schema_too_deep",
        )
    enum = schema.get("enum")
    if isinstance(enum, Sequence) and not isinstance(enum, (str, bytes)) and enum:
        return enum[0]
    kind = schema.get("type")
    if isinstance(kind, list):
        kind = next((item for item in kind if item != "null"), "string")
    if kind == "integer":
        return int(schema.get("minimum", 1))
    if kind == "number":
        return float(schema.get("minimum", 1.0))
    if kind == "boolean":
        return True
    if kind == "array":
        items = schema.get("items", {})
        return [
            _schema_value(
                items if isinstance(items, Mapping) else {},
                depth=depth + 1,
                max_depth=max_depth,
                name=name,
            )
        ]
    if kind == "object" or "properties" in schema:
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        if not isinstance(properties, Mapping) or not isinstance(required, list):
            raise CuttlefishError(
                "Invalid object tool schema.", param="tools", code="invalid_tool_schema"
            )
        return {
            key: _schema_value(
                value if isinstance(value, Mapping) else {},
                depth=depth + 1,
                max_depth=max_depth,
                name=str(key),
            )
            for key, value in properties.items()
            if key in required
        }
    if name in {"city", "location"}:
        return "Mock City"
    if name.endswith("_id") or name == "id":
        return "mock-id"
    return "mock-value"


def selected_tool(context: CompletionContext) -> ToolDefinition | None:
    choice = context.tool_choice
    if choice == "none":
        return None
    requested: str | None = None
    if isinstance(choice, Mapping):
        function = choice.get("function")
        if isinstance(function, Mapping) and isinstance(function.get("name"), str):
            requested = function["name"]
    ordered = sorted(context.tools, key=lambda tool: tool.name)
    if requested:
        selected = next((tool for tool in ordered if tool.name == requested), None)
        if selected is None:
            raise CuttlefishError(
                f"The requested tool '{requested}' was not supplied.",
                param="tool_choice",
                code="tool_not_found",
            )
        return selected
    return ordered[0] if ordered else None


class ToolCallStrategy:
    name = "tool_call"

    async def complete(
        self, context: CompletionContext, config: Mapping[str, Any]
    ) -> CompletionResult:
        tool = selected_tool(context)
        if tool is None:
            if context.tool_choice == "none":
                return CompletionResult(
                    content=str(config.get("none_content", "No tool was requested."))
                )
            raise CuttlefishError(
                "The tool-call model requires at least one function tool.",
                param="tools",
                code="tools_required",
            )
        arguments = _schema_value(
            tool.parameters,
            depth=0,
            max_depth=int(context.metadata.get("max_tool_schema_depth", 12)),
            name=tool.name,
        )
        call_id = str(context.metadata["tool_call_id"])
        return CompletionResult(
            content=None,
            tool_calls=(
                GeneratedToolCall(
                    id=call_id,
                    name=tool.name,
                    arguments=json.dumps(
                        arguments, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                    ),
                ),
            ),
            finish_reason="tool_calls",
        )


class ScriptedStrategy:
    name = "scripted"

    async def complete(
        self, context: CompletionContext, config: Mapping[str, Any]
    ) -> CompletionResult:
        text = latest_user_text(context)
        steps = config.get("steps", [])
        if not isinstance(steps, list):
            raise CuttlefishError(
                "Scripted steps must be a list.",
                status=500,
                error_type="server_error",
                code="invalid_scenario",
            )
        for step in steps:
            if not isinstance(step, Mapping):
                continue
            exact = step.get("when") or step.get("exact")
            regex = step.get("regex")
            if exact is not None and text != exact:
                continue
            if regex is not None and re.search(str(regex), text) is None:
                continue
            if "reply" in step:
                return CompletionResult(
                    content=str(step["reply"]),
                    finish_reason=cast(FinishReason, str(step.get("finish_reason", "stop"))),
                )
            tool_call = step.get("tool_call")
            if isinstance(tool_call, Mapping) and isinstance(tool_call.get("name"), str):
                arguments = tool_call.get("arguments", {})
                return CompletionResult(
                    content=None,
                    tool_calls=(
                        GeneratedToolCall(
                            id=str(context.metadata["tool_call_id"]),
                            name=tool_call["name"],
                            arguments=json.dumps(
                                arguments,
                                sort_keys=True,
                                separators=(",", ":"),
                                ensure_ascii=False,
                            ),
                        ),
                    ),
                    finish_reason="tool_calls",
                )
        fallback = config.get("fallback", "No scripted response matched.")
        return CompletionResult(content=str(fallback))


STRATEGIES = {
    strategy.name: strategy
    for strategy in (
        EchoStrategy(),
        FixedStrategy(),
        ElizaStrategy(),
        GermanElizaStrategy(),
        FrenchElizaStrategy(),
        JsonStrategy(),
        ToolCallStrategy(),
        ScriptedStrategy(),
    )
}


def strategy_for(name: str) -> Any:
    try:
        return STRATEGIES[name]
    except KeyError as exc:
        raise ValueError(f"unknown strategy {name!r}") from exc
