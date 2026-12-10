# Gazetteer brand guidance

Rules for composing A2UI surfaces that read as Gazetteer's own UI, not merely schema-valid trees.
Each component's meaning is in the catalog's description of it; this doc carries only the rules
across components.

Register: imperative. Read each line as an instruction.

---

## Layout

- Give every surface a single root component with `id: "root"`: one vertical `Stack` of gap
  `large`.
- Put the city first: a vertical `Stack` of gap `small` holding a `Text` of variant `heading`
  with the city's title and a `Text` of variant `quiet` with Wikipedia's line about it.
- Put the places next: a `List` whose row is a horizontal `Stack` aligned `start`, its photo an
  `Image` and its words a vertical `Stack` of gap `small`.
- In each row, put the place's name first, as a `Link` of variant `name` to its Wikipedia page,
  then its line as a `Text`, then the photo's credit as a `Link` of variant `quiet` to the
  photo's page.
- Put the `Button` that asks for more places under the list, and end with the `Link` of variant
  `quiet` that says the text is from Wikipedia.

## Values

- Never write a name, a line, an address or a credit yourself: bind each to the data model.
- Never shorten or reword Wikipedia's text.
- Give a place's photo an empty description: its name, beside it, says what it shows.

## Actions

- The `Button` carries the one action. A `Link` opens its page in a new tab and asks nothing.
