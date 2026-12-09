import json

from mythme.model.chat import ChatMessage
from mythme.data.lists import ListData
from mythme.utils.bedrock import invoke_chat
from mythme.utils.config import config


def do_chat(prompt: str) -> str:
    resp = invoke_chat(
        model=config.chat.mythme_models["recommender"],
        messages=[
            ChatMessage(
                role="user",
                content=prompt,
            )
        ],
        system_prompt=config.chat.recommender.system_prompt,
        context=ListData.get_context(),
        effort="low",
    )
    return resp.content.text


def predict_rating(wiki_md: str) -> tuple[float, str]:
    """Return a predicted rating and a brief explanation of its basis."""
    response = do_chat(
        prompt=f"""I am user Skip. Predict my rating for the item described in the following
    Wikipedia markdown summary:\n```markdown\n{wiki_md}\n```
    Respond only with a JSON object containing "rating" as a number between 0 and 5
    in 0.5 increments, and "explanation" as a string briefly explaining the prediction.
    Do not include markdown or any text outside the JSON object. Refer to me (Skip) in
    the second person in the explanation."""
    )
    try:
        prediction = json.loads(response)
    except json.JSONDecodeError as exc:
        raise ValueError("Rating prediction is not valid JSON") from exc

    if not isinstance(prediction, dict):
        raise ValueError("Rating prediction must be a JSON object")

    rating = prediction.get("rating")
    if (
        isinstance(rating, bool)
        or not isinstance(rating, (int, float))
        or not 0 <= rating <= 5
        or rating * 2 % 1 != 0
    ):
        raise ValueError("Rating must be a number from 0 to 5 in 0.5 increments")

    explanation = prediction.get("explanation")
    if not isinstance(explanation, str) or not explanation.strip():
        raise ValueError("Rating explanation must be a non-empty string")

    return float(rating), explanation
