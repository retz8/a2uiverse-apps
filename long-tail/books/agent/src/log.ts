/** Where Shelfmark writes what happens: the console by default, a recorder in the tests. */

export interface Log {
  info(message: string): void;
  warn(message: string, error?: unknown): void;
}

export const consoleLog: Log = {
  info: message => console.info(`[shelfmark] ${message}`),
  warn: (message, error) =>
    error === undefined
      ? console.warn(`[shelfmark] ${message}`)
      : console.warn(`[shelfmark] ${message}`, error),
};
