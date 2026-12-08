// Text and settings shared by the components.

export const EXAMPLES = ["पानी", "घरमा", "सरकार", "हिमाल", "river", "school", "mother"];

// confidence label -> [short label, explanation]; rates measured on held-out training words (PROGRESS.md R22)
export const CONFIDENCE = {
  high: ["Confident", "the first answer is right about 7 times in 10."],
  medium: ["Fairly sure", "the first answer is right about half the time; check the others too."],
  low: ["Unsure", "the first answer is usually wrong, but the right word is in this list about half the time."],
};

export const isNepali = (text) => /[ऀ-ॿ]/.test(text);
