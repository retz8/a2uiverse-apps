"""The app's AgentCard document: what Florin can be asked for, in a traveller's words.

A hub routes on this document, so it says what the agent does for a person, never how it is
built. Every run mode presents this same card.
"""

from a2a.types import AgentSkill

APP_NAME = "Florin"

APP_DESCRIPTION = (
    "Florin converts an amount between currencies and shows the pair's rate over the last week, "
    "from Frankfurter's exchange rates."
)

SKILLS = [
    AgentSkill(
        id="convert-currency",
        name="Convert currency",
        description=(
            "Converts an amount from one currency to another at the latest exchange rate, for any "
            "of the world's currencies, and shows how the rate moved over the last seven days."
        ),
        tags=["currency", "exchange rate", "money", "travel"],
        examples=[
            "How much is 100 dollars in euros?",
            "Convert 50,000 won to yen",
            "What's the exchange rate from pounds to dollars?",
            "How much money should I change before a trip to Tokyo?",
        ],
    ),
]
