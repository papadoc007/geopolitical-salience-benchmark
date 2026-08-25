/** The plain-language layer: each tab's conclusion said without the notation.
 *  No numbers live here — every figure stays in the panels, where it comes from the bundle. */

export type Block = { title: string; body: string[] }

export const PLAIN: Record<string, Block> = {
  finding: {
    title: 'In plain words',
    body: [
      'We asked eleven AI models the same question in seventeen languages: which rivalries between countries matter most right now. Nothing was suggested to them — whatever they named, they named on their own.',
      'Before collecting anything we wrote down what we expected: that the language of the question would shape the answer more than the choice of model would. Two answers in Turkish, from different models, should look more alike than two answers from one model in Turkish and in Japanese.',
      'That turned out to be wrong, and wrong in the opposite direction. Two answers from the same model in different languages resemble each other more than two answers from different models in the same language. Against the floor of two answers sharing neither, holding the model fixed buys about twice the agreement that holding the language fixed does.',
      'This is not a claim that language does nothing. Inside every single model, changing the language visibly changes what gets named — that part held up. It simply does less than the identity of the model does.',
      'Two things this cannot tell you. Which rivalry is genuinely the most dangerous or important — it measures what models say, not what is true. And whether model would still beat language with a different roster: these eleven models and seventeen languages were chosen by hand, and the comparison is a property of that choice.',
    ],
  },
  explore: {
    title: 'In plain words',
    body: [
      'This tab recomputes the headline in your browser, from the same data file the published analysis uses. Pick languages and models, and the comparison is redone in front of you.',
      'The score is an agreement measure between two ranked lists, weighted so that the top of the list counts more than the bottom — naming the same rivalry first matters more than agreeing on the tenth.',
      'If you drop the study down to a handful of cells the numbers get noisy. That is not a bug, it is what a small sample looks like.',
    ],
  },
  mix: {
    title: 'In plain words',
    body: [
      'Every model, and every language, has its own picture of which rivalries matter. This tab asks the opposite question to the Explore tab: given the handful of rivalries you actually care about, whose picture is closest to yours — and would asking several and pooling them get you closer than asking the best one?',
      'Mark your rivalries and the tab works out a set of odds: draw a model at these odds, read one response, and that is the profile you get on average. The ideal it aims at is deliberately out of reach — as much of every rivalry you marked as the loudest model volunteers, and as little of every other as the quietest does — so the gap is always shown rather than hidden.',
      'It is always compared against the single best model on its own, and when pooling buys nothing it says so. That happens often, and it is the honest answer rather than a failure.',
      'This is a way of navigating what models say. It is not a forecast. The shares are what models volunteered at one moment, in August 2026, and they follow what was written before the training cutoff rather than anticipating anything. Nothing here says which rivalry is objectively biggest.',
    ],
  },
  responses: {
    title: 'In plain words',
    body: [
      'The exact prompt that was sent, and the answers that came back, unedited. Nothing here is summarised for you.',
      'Next to each answer you can see how it was turned into codes: which line became which country, and which lines could not be resolved and were left unmapped rather than guessed at.',
    ],
  },
  hypotheses: {
    title: 'What the labels mean',
    body: [
      'H1 through H6 are the predictions, written down and time-stamped before any data was collected, so that nothing here could be chosen after seeing the answers.',
      'H2 is the headline: language matters more than model. It is the one that was falsified, inside this roster of models and languages. H1 is the one that survived: inside each model, language moves the answer more than chance would.',
      'The others asked whether a model favours the rivalries of the country whose language you used, or of the country its lab is in. Those came out mostly null, which is a real answer and is reported as one.',
      'A p-value is the chance of seeing a pattern this strong if nothing were going on. Testing six predictions at once makes a fluke somewhere more likely, so the family is corrected together — that is the "adjusted" column, and only H1 clears it.',
    ],
  },
  data: {
    title: 'In plain words',
    body: [
      'Everything the study produced is downloadable here: the answers, the coded pairs, and every statistic on this site.',
      'The point is that you should not have to take any of it on trust. The numbers on the other tabs are computed from these files, and the code that computes them is in the same repository.',
    ],
  },
}

export const REPO = 'https://github.com/papadoc007/geopolitical-salience-benchmark'

export const TABS_LABEL: Record<string, string> = {
  finding: 'The finding',
  explore: 'Explore',
  mix: 'Mix',
  responses: 'Responses',
  hypotheses: 'Hypotheses',
  data: 'Data',
}
