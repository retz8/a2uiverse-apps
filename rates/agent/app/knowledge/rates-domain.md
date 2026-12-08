# Florin domain knowledge

What the objects in this domain are and what a person is deciding when they ask about one. Facts
and the decisions that hang on them, never what a screen should contain.

---

## The objects

- **A currency** is identified by its ISO 4217 code, three capital letters: `USD`, `EUR`, `JPY`,
  `KRW`. Its name is what a person calls it. Frankfurter lists cryptocurrencies and metals too;
  Florin's tools return currencies alone.
- **A pair** is two currencies in an order: the `base`, converted from, and the `quote`,
  converted to. Its `rate` is how much of the quote one unit of the base buys. The reversed pair's
  rate is not to be worked out by hand: ask the tool for it.
- **A rate has a date.** Frankfurter publishes reference rates once a day, from central banks and
  other public sources. A rate is not a price a bank or a card will give: it is the day's
  reference.
- **The days of a pair** are its rate on each day of a range. A day the sources published nothing
  for is not in the answer; a weekend can carry a rate.

## What a request is deciding

- **"How much is X in Y?"** The person is deciding what an amount is worth over there. The amount
  they name is the one to convert; they will change it as they think.
- **"What's the rate from X to Y?"** The same converter, at the default amount.
- **"Before a trip to <place>"** The person is deciding how much money to take or change. The
  place's currency is the one to convert to; how the rate moved over the last days tells them
  whether today is an ordinary day to change money.
- **A currency chosen, or the swap** The person is looking at another pair. The amount they typed
  stays theirs.
