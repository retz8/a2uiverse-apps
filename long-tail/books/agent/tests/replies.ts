/** The scripted model's answers, and the turns it plays. */

import type {MockRespondFn} from 'genkit/testing';

/** The list of books by Ursula K. Le Guin, as Claude would write it in the SDK's format. */
export const LIST_ANSWER = `<a2ui>
surface("books_le_guin")
$/books = [{id: "OL59798W", title: "A Wizard of Earthsea", authors: "Ursula K. Le Guin", year: "1968", cover: "https://covers.openlibrary.org/b/id/13617691-M.jpg"}, {id: "OL59800W", title: "The Left Hand of Darkness", authors: "Ursula K. Le Guin", year: "1969", cover: "https://covers.openlibrary.org/b/id/10618463-M.jpg"}]
heading = Text("## Books by Ursula K. Le Guin")
cover = Image($cover, $title, variant="smallFeature")
title = Text($title)
byline = Text($authors, variant="caption")
details = Column([title, byline])
row = Row([cover, details])
book = Button(row, variant="borderless", action=Event("open_book", {id: $id}))
list = List(_template($/books, book))
creditLabel = Text("Books and covers from Open Library")
credit = Button(creditLabel, variant="borderless", action=openUrl("https://openlibrary.org/"))
root = Column([heading, list, credit])
</a2ui>`;

/** One book, opened. */
export const BOOK_ANSWER = `<a2ui>
surface("book_ol59800w")
heading = Text("## The Left Hand of Darkness")
byline = Text("Ursula K. Le Guin, 1969", variant="caption")
cover = Image("https://covers.openlibrary.org/b/id/10618463-L.jpg", "The Left Hand of Darkness", variant="mediumFeature")
description = Text("One of my favorite novels is The Left Hand of Darkness.")
pageLabel = Text("View on Open Library")
page = Button(pageLabel, variant="borderless", action=openUrl("https://openlibrary.org/works/OL59800W"))
creditLabel = Text("Books and covers from Open Library")
credit = Button(creditLabel, variant="borderless", action=openUrl("https://openlibrary.org/"))
root = Column([heading, byline, cover, description, page, credit])
</a2ui>`;

/** The list without its credit. */
export const LIST_WITHOUT_CREDIT = `<a2ui>
surface("books_le_guin")
heading = Text("## Books by Ursula K. Le Guin")
title = Text("A Wizard of Earthsea")
root = Column([heading, title])
</a2ui>`;

/** A block naming a component no catalog has, which the parser rejects. */
export const REJECTED_ANSWER = `<a2ui>
surface("books_le_guin")
root = Bookshelf("A Wizard of Earthsea")
</a2ui>`;

/** A model that answers every turn with `answer`, streamed, and calls no tool. */
export function answers(answer: string): MockRespondFn {
  return (_request, {sendChunk}) => {
    stream(answer, sendChunk);
    return {text: answer};
  };
}

/**
 * A model that calls `tool` with `input` on the person's turn, then streams `answer` once the
 * tool has answered.
 */
export function callsThenAnswers(tool: string, input: unknown, answer: string): MockRespondFn {
  return (request, {sendChunk}) => {
    if (request.messages.at(-1)?.role !== 'tool') return {toolRequests: [{name: tool, input}]};
    stream(answer, sendChunk);
    return {text: answer};
  };
}

/** Sends `text` in pieces of a few dozen characters, as a model streams it. */
function stream(text: string, sendChunk: (chunk: string) => void): void {
  for (let at = 0; at < text.length; at += 40) sendChunk(text.slice(at, at + 40));
}
