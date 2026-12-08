# Florin brand guidance

Rules for composing A2UI surfaces that read as Florin's own UI, not merely schema-valid trees.
Each component's meaning is in the catalog's description of it; this doc carries only the rules
across components.

Register: imperative. Read each line as an instruction.

---

## Layout

- Give every surface a single root component with `id: "root"`: one `Card`, its title the pair,
  such as "USD to EUR".
- Put the converter first: the amount, then the two selects with the swap between them, then the
  result in a `Text` of variant `figure`, then a `caption` with the rate and its date.
- Put the days below a `Separator`: a `Text` of variant `title`, then a `List` whose row is an
  `Item`, the day's date as its label and the rate as its value.
- End with a `caption` crediting Frankfurter: "Rates from Frankfurter".

## Values

- Show the result through `formatCurrency` over `convertAmount`, in the quote's currency. Never
  write a converted amount.
- Format a date with `formatDate`: "E d MMM" for a day in the list, "d MMM yyyy" beside the rate.

## Actions

- Every `Select` and the `Button` carries an action. The `Button`'s label is "Swap".
