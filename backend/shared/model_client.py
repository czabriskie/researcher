"""LLM routing adapter – Claude (Anthropic) and OpenAI."""
from __future__ import annotations

import json
import os
from typing import Optional

import boto3

from .correlation import get_logger

logger = get_logger(__name__)

_secrets_cache: dict[str, dict] = {}


def _get_llm_secrets() -> dict:
    secret_arn = os.environ["LLM_SECRET_ARN"]
    if secret_arn in _secrets_cache:
        return _secrets_cache[secret_arn]
    client = boto3.client("secretsmanager")
    resp = client.get_secret_value(SecretId=secret_arn)
    secrets = json.loads(resp["SecretString"])
    _secrets_cache[secret_arn] = secrets
    return secrets


def call_model(task_type: str, prompt: str, system: Optional[str] = None) -> str:
    """Route to Claude or OpenAI based on task_type and return text response."""
    secrets = _get_llm_secrets()

    if task_type in ("planning", "scoring"):
        return _call_claude(
            api_key=secrets["anthropic_key"],
            model="claude-3-5-haiku-20241022",
            prompt=prompt,
            system=system,
        )
    # default: cheap tasks via gpt-4o-mini
    return _call_openai(
        api_key=secrets["openai_key"],
        model="gpt-4o-mini",
        prompt=prompt,
        system=system,
    )


def _call_claude(api_key: str, model: str, prompt: str, system: Optional[str]) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=api_key)
    kwargs: dict = {
        "model": model,
        "max_tokens": 4096,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        kwargs["system"] = system

    response = client.messages.create(**kwargs)
    input_tokens = response.usage.input_tokens
    output_tokens = response.usage.output_tokens
    cost = input_tokens * 0.000001 + output_tokens * 0.000005  # haiku pricing approx
    logger.info(
        "Claude %s | in=%d out=%d tokens | est_cost=$%.6f",
        model,
        input_tokens,
        output_tokens,
        cost,
    )
    return response.content[0].text


def _call_openai(api_key: str, model: str, prompt: str, system: Optional[str]) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=api_key)
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    response = client.chat.completions.create(model=model, messages=messages)
    usage = response.usage
    cost = usage.prompt_tokens * 0.00000015 + usage.completion_tokens * 0.0000006
    logger.info(
        "OpenAI %s | in=%d out=%d tokens | est_cost=$%.6f",
        model,
        usage.prompt_tokens,
        usage.completion_tokens,
        cost,
    )
    return response.choices[0].message.content
