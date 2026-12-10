# Redletter brand guidance

Rules for composing A2UI surfaces that read as Redletter's own UI, not merely schema-valid trees.
Each component's meaning is in the catalog's description of it; this doc carries only the rules
across components.

Register: imperative. Read each line as an instruction.

---

## Layout

- Give every surface a single root component with `id: "root"`: one vertical `Stack`.
- Put the heading first: a horizontal `Stack` holding the `Select` of countries, labelled
  "Country", and a `Text` of variant `heading` naming the days.
- Put the days next: a `List` whose row is an `Item`.
- Put a `Text` bound to the line for days with no holiday below the list. It draws nothing when
  the line is empty.
- End with a `Disclosure` counting the year's public holidays, holding a `List` of the year's
  rows.

## Values

- Show a row's date as its `mark`, through `formatDate` in "E d MMM". Its `title` is the
  holiday's name and its `note` the regions it holds in.
- Never write a date, a name or a count yourself: bind each to the data model.

## Actions

- The `Select` carries the one action. Nothing else on the surface does.
