/** The milliseconds from one question to the next. */
export const QuestionMilliseconds = 5000;

/** How many questions in a row stay without an answer before the page gives up. */
export const MostUnanswered = 12;

/**
 * Asks again and again from now on, and gives up once no question of a whole minute got an answer. A question that
 * fails counts as one without an answer, and giveUp gets the error of the last one, or null when none failed. It counts
 * questions and not the time, because a computer that slept has let time pass in which no one could answer. Returns
 * what ends the questions.
 */
export function WatchAnswers(ask: () => Promise<void>, giveUp: (error: unknown) => void): () => void {
    let unanswered = 0;
    let lastError: unknown = null;
    const timer = setInterval(() => {
        if (unanswered === MostUnanswered) {
            clearInterval(timer);
            giveUp(lastError);
            return;
        }

        unanswered++;
        ask().then(() => {
            unanswered = 0;
            lastError = null;
        }, (error: unknown) => {
            lastError = error;
        });
    }, QuestionMilliseconds);
    return () => {
        clearInterval(timer);
    };
}