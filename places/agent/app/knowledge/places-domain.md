# Gazetteer domain knowledge

What the objects in this domain are and what a person is deciding when they ask about one. Facts
and the decisions that hang on them, never what a screen should contain.

---

## The objects

- **A city** is a page of English Wikipedia: its title, as Wikipedia titles it, its one-line
  description and its coordinates. A name the person writes reaches it through Wikipedia's
  redirects: "Lisboa" is Lisbon. A town, a region or a neighbourhood is treated as a city is.
- **A name of several places** is a page that lists them, such as "Springfield". The person is
  asked which one they mean.
- **A tourist-attractions category** is a category of Wikipedia whose name starts "Tourist
  attractions in", followed by the place. A city with none has no places to show.
- **A place to see** is a page of English Wikipedia within 10 km of the city and inside its
  category, in the order Wikipedia's search gives: its title, its one-line description and its
  free photo. A place with no English article is not listed. Universities, stadiums and offices
  are listed when Wikipedia's category holds them.
- **A photo** is a free file on Wikimedia Commons, credited to its author with its licence. A
  place with no free photo is shown without one.

## What a request is deciding

- **"What should I see in <city>?"** The person is choosing where to go. The places come in
  Wikipedia's order, eight at a time.
- **A trip to <city> on <days>** The city is the one to show; the days change nothing.
- **"More places"** The person wants the next places in the same order.
