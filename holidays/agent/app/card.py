"""The app's AgentCard document: what Redletter can be asked for, in a traveller's words.

A hub routes on this document, so it says what the agent does for a person, never how it is
built. Every run mode presents this same card.
"""

from a2a.types import AgentSkill

APP_NAME = "Redletter"

APP_DESCRIPTION = (
    "Redletter shows a country's public holidays on the days you ask about, and how many the "
    "year holds, from Nager.Date's public holiday data."
)

SKILLS = [
    AgentSkill(
        id="public-holidays",
        name="Public holidays",
        description=(
            "Shows the public holidays of a country on the days you name, or its next ones, each "
            "with its date and its name, and whether it holds only in some regions, for about two "
            "hundred countries."
        ),
        tags=["public holidays", "calendar", "days off", "travel"],
        examples=[
            "Are there public holidays in Japan during Golden Week?",
            "What holidays are there in Germany between 1 and 10 May?",
            "When is the next public holiday in the United States?",
            "I'm in Tokyo from 28 April to 6 May, is anything closed for a holiday?",
        ],
    ),
]
