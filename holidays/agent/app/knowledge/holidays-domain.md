# Redletter domain knowledge

What the objects in this domain are and what a person is deciding when they ask about one. Facts
and the decisions that hang on them, never what a screen should contain.

---

## The objects

- **A country** is identified by its ISO 3166-1 alpha-2 code, two capital letters: `JP`, `DE`,
  `US`. A city names the country it is in. Redletter covers about two hundred countries; some are
  listed with no holidays, and for those it has none to show.
- **A public holiday** is a day a country's law or custom keeps as a day off. It has a date and an
  English name, as Nager.Date gives them. Nager.Date also lists bank, school, authorities,
  optional and observance days; Redletter's tools return public holidays alone.
- **A regional holiday** holds in some of a country's regions only, each named by its ISO 3166-2
  code, such as `DE-BY` for Bavaria. A traveller in another region has a working day. Redletter
  shows the codes as given and never names a region itself.
- **A year's holidays** are a country's public holidays from 1 January to 31 December. Redletter
  has them for the years Nager.Date answers.

## What a request is deciding

- **"Are there holidays in <country> on <days>?"** The person is deciding whether shops, banks or
  offices will be closed while they are there. The days they name are the ones to show; a
  holiday that holds only in some regions may not touch them.
- **"When is the next holiday in <country>?"** The person is planning around the coming days off.
- **A trip to <city>** The city's country is the one to show, over the days of the trip.
- **A country chosen** The person is looking at the same days in another country.
