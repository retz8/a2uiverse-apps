"""The app's AgentCard document: what Gazetteer can be asked for, in a traveller's words.

A hub routes on this document, so it says what the agent does for a person, never how it is
built. Every run mode presents this same card.
"""

from a2a.types import AgentSkill

APP_NAME = "Gazetteer"

# The card's version, which the User-Agent of every request to Wikipedia carries too.
VERSION = "0.1.0"

APP_DESCRIPTION = (
    "Gazetteer shows the places to see in a city, each with its photo and a line about it, from "
    "Wikipedia."
)

SKILLS = [
    AgentSkill(
        id="places-to-see",
        name="Places to see",
        description=(
            "Shows the places to see in a city or a town: temples, museums, parks, castles, "
            "markets and the like, each with a photo and Wikipedia's line about it, its name "
            "opening its Wikipedia article, and more of them on request."
        ),
        tags=["places to see", "sightseeing", "attractions", "travel"],
        examples=[
            "What should I see in Kyoto?",
            "Places to visit in Lisbon",
            "I'm in Seoul from 28 April to 6 May, what is there to see?",
            "What are the sights in Paris?",
        ],
    ),
]
