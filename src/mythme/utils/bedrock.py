from typing import Any, Literal, cast
import json
import boto3
import time
from dataclasses import asdict
from botocore.config import Config
from mypy_boto3_bedrock_runtime import BedrockRuntimeClient
from mypy_boto3_bedrock_runtime.type_defs import InvokeModelResponseTypeDef
from mythme.model.chat import ChatContent, ChatMessage, ChatResponse
from mythme.utils.config import config
from mythme.utils.log import logger


def invoke_chat(
    model: str,
    messages: list[ChatMessage],
    system_prompt: str,
    context: str | None = None,
    effort: Literal["low", "medium", "high"] = "low",
) -> ChatResponse:

    bedrock_runtime = cast(
        BedrockRuntimeClient,
        boto3.client(  # type: ignore
            service_name="bedrock-runtime",
            config=Config(read_timeout=600, connect_timeout=60),  # type: ignore
        ),
    )

    system: list[dict[str, str | dict[str, str]]] = [
        {"type": "text", "text": system_prompt}
    ]
    if context is not None:
        system.append(
            {
                "type": "text",
                "text": context,
                "cache_control": {"type": "ephemeral", "ttl": "1h"},
            }
        )

    request: dict[str, Any] = {
        "anthropic_version": config.chat.anthropic_version,
        "max_tokens": config.chat.max_tokens,
        "messages": [asdict(message) for message in messages],
        "system": system,
    }
    if model == "claude_sonnet_46":
        request["thinking"] = {"type": "adaptive"}
        request["output_config"] = {"effort": effort}

    body = json.dumps(request)

    logger.info("Sending Bedrock request...")
    before = time.time()

    response: InvokeModelResponseTypeDef = bedrock_runtime.invoke_model(
        body=body, modelId=config.chat.bedrock_models[model]
    )  # type: ignore[reportUnknownMemberType]

    logger.info(f"Bedrock response time: {(time.time() - before) * 1000:.2f} ms")

    response_dict = json.loads(response.get("body").read())
    logger.debug(f"Bedrock response: {response_dict}")

    text = next(
        (
            content["text"]
            for content in response_dict["content"]
            if content.get("type") == "text"
        ),
        None,
    )
    if text is None:
        logger.error(
            "No text content found in Bedrock response, checking for thinking content..."
        )
        text = next(
            (
                content["thinking"]
                for content in response_dict["content"]
                if content.get("type") == "thinking"
            ),
            None,
        )
        if text is not None:
            text = f"**[TOKENS EXCEEDED -- THINKING ONLY]**\n\n{text}\n\n**[TOKENS EXCEEDED -- THINKING ONLY]**"

    if text is None:
        raise ValueError("No text or thinking field found in Bedrock response.")

    if "usage" in response_dict:
        logger.debug(
            "Bedrock token usage:\n",
            response_dict["usage"],
        )

    return ChatResponse(
        id=response_dict["id"],
        model=response_dict["model"],
        type=response_dict["type"],
        role=response_dict["role"],
        content=ChatContent(
            type="text",
            text=text,
        ),
    )


def cache_context(context: str):
    # make a test call to validate and establish cache
    resp = invoke_chat(
        model=config.chat.mythme_models["recommender"],
        messages=[
            ChatMessage(
                role="user",
                content="Acknowledge that you have access to ratings data for username=Skip.",
            )
        ],
        system_prompt=config.chat.recommender.system_prompt,
        context=context,
    )

    logger.debug(f"Cache ack response: {resp.content.text}")
