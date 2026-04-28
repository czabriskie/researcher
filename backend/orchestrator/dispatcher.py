"""Dispatch a step to a worker via SQS."""
from __future__ import annotations

import json

import boto3

from shared.correlation import get_logger
from shared.models import AgentStep

logger = get_logger(__name__)

_sqs_client = None


def _get_sqs():
    global _sqs_client
    if _sqs_client is None:
        _sqs_client = boto3.client("sqs")
    return _sqs_client


def dispatch_step(step: AgentStep, task_queue_url: str) -> None:
    """Send an SQS message to trigger the worker for the given step."""
    message = {
        "run_id": step.run_id,
        "step_id": step.id,
        "tool": step.tool,
        "input": step.input_data,
    }
    _get_sqs().send_message(
        QueueUrl=task_queue_url,
        MessageBody=json.dumps(message, default=str),
        MessageAttributes={
            "tool": {
                "StringValue": step.tool,
                "DataType": "String",
            }
        },
    )
    logger.info("Dispatched step %s (tool=%s) to queue", step.id, step.tool)
