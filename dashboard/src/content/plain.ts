/** The plain-language layer, and the only layer that is translated.
 *  No numbers live here — every figure stays in the panels, where it comes from the bundle. */

export type Block = { title: string; body: string[] }

export const PLAIN: Record<string, { en: Block; he: Block }> = {
  finding: {
    en: {
      title: 'In plain words',
      body: [
        'We asked eleven AI models the same question in seventeen languages: which rivalries between countries matter most right now. Nothing was suggested to them — whatever they named, they named on their own.',
        'Before collecting anything we wrote down what we expected: that the language of the question would shape the answer more than the choice of model would. Two answers in Turkish, from different models, should look more alike than two answers from one model in Turkish and in Japanese.',
        'That turned out to be wrong, and wrong in the opposite direction. Two answers from the same model in different languages resemble each other more than two answers from different models in the same language. Which model you ask matters more than which language you ask in.',
        'This is not a claim that language does nothing. Inside every single model, changing the language visibly changes what gets named — that part held up. It simply does less than the identity of the model does.',
        'One thing this cannot tell you: which rivalry is genuinely the most dangerous or most important. It measures what models say, not what is true.',
      ],
    },
    he: {
      title: 'במילים פשוטות',
      body: [
        'שאלנו אחת-עשרה מערכות AI את אותה שאלה בשבע-עשרה שפות: אילו יריבויות בין מדינות הכי משמעותיות כרגע. לא הצענו להן שום דבר — כל מה שהן ציינו, הן ציינו מעצמן.',
        'לפני שאספנו נתונים כתבנו מה אנחנו מצפים למצוא: ששפת השאלה תעצב את התשובה יותר מאשר בחירת המודל. שתי תשובות בטורקית, משני מודלים שונים, אמורות להיות דומות יותר משתי תשובות של אותו מודל בטורקית וביפנית.',
        'זה התברר כלא נכון, ולא נכון בכיוון ההפוך. שתי תשובות של אותו מודל בשפות שונות דומות זו לזו יותר משתי תשובות של מודלים שונים באותה שפה. איזה מודל שואלים משנה יותר מאיזו שפה שואלים.',
        'זו לא טענה ששפה לא עושה כלום. בתוך כל מודל בנפרד, החלפת השפה משנה בבירור את מה שנאמר — החלק הזה כן אושש. פשוט פחות ממה שזהות המודל עושה.',
        'ודבר אחד שהמחקר הזה לא יכול לומר: איזו יריבות באמת הכי מסוכנת או הכי חשובה. הוא מודד מה מודלים אומרים, לא מה נכון.',
      ],
    },
  },
  explore: {
    en: {
      title: 'In plain words',
      body: [
        'This tab recomputes the headline in your browser, from the same data file the paper uses. Pick languages and models, and the comparison is redone in front of you.',
        'The score is an agreement measure between two ranked lists, weighted so that the top of the list counts more than the bottom — naming the same rivalry first matters more than agreeing on the tenth.',
        'If you drop the study down to a handful of cells the numbers get noisy. That is not a bug, it is what a small sample looks like.',
      ],
    },
    he: {
      title: 'במילים פשוטות',
      body: [
        'הטאב הזה מחשב מחדש את התוצאה המרכזית בדפדפן שלך, מאותו קובץ נתונים שהמאמר משתמש בו. בוחרים שפות ומודלים, וההשוואה נעשית מחדש מול העיניים.',
        'הציון הוא מדד הסכמה בין שתי רשימות מדורגות, במשקל שנותן לראש הרשימה יותר משקל מהתחתית — לציין את אותה יריבות ראשונה חשוב יותר מלהסכים על העשירית.',
        'אם מצמצמים לכמה תאים בודדים המספרים נעשים רועשים. זה לא באג, ככה נראה מדגם קטן.',
      ],
    },
  },
  responses: {
    en: {
      title: 'In plain words',
      body: [
        'The exact prompt that was sent, and the answers that came back, unedited. Nothing here is summarised for you.',
        'Next to each answer you can see how it was turned into codes: which line became which country, and which lines could not be resolved and were left unmapped rather than guessed at.',
      ],
    },
    he: {
      title: 'במילים פשוטות',
      body: [
        'הפרומפט המדויק שנשלח, והתשובות שחזרו, בלי עריכה. שום דבר כאן לא מסוכם עבורך.',
        'לצד כל תשובה אפשר לראות איך היא הומרה לקודים: איזו שורה הפכה לאיזו מדינה, ואילו שורות לא ניתן היה לזהות ולכן הושארו לא-ממופות במקום לנחש.',
      ],
    },
  },
  hypotheses: {
    en: {
      title: 'What the labels mean',
      body: [
        'H1 through H6 are the predictions, written down and time-stamped before any data was collected, so that nothing here could be chosen after seeing the answers.',
        'H2 is the headline: language matters more than model. It is the one that was falsified. H1 is the one that survived: inside each model, language moves the answer more than chance would.',
        'The others asked whether a model favours the rivalries of the country whose language you used, or of the country its lab is in. Those came out mostly null, which is a real answer and is reported as one.',
        'A p-value is the chance of seeing a pattern this strong if nothing were going on. Testing six predictions at once makes a fluke somewhere more likely, so the family is corrected together — that is the "adjusted" column, and only H1 clears it.',
      ],
    },
    he: {
      title: 'מה המונחים אומרים',
      body: [
        'H1 עד H6 הן ההשערות, שנכתבו וחותמו בזמן לפני שנאסף נתון אחד, כדי ששום דבר כאן לא ייבחר אחרי שראינו את התשובות.',
        'H2 היא הכותרת: שהשפה משנה יותר מהמודל. היא זו שהופרכה. H1 היא זו ששרדה: בתוך כל מודל, השפה מזיזה את התשובה יותר ממה שמקריות הייתה מזיזה.',
        'השאר בדקו אם מודל מעדיף את היריבויות של המדינה שבשפתה שאלת, או של המדינה שבה יושבת המעבדה שבנתה אותו. אלה יצאו ברובן ללא ממצא — וזו תשובה אמיתית, ומדווחת ככזו.',
        'ערך p הוא הסיכוי לראות דפוס חזק כזה אם כלום לא היה קורה. בדיקה של שש השערות יחד מגדילה את הסיכוי למקריות אי-שם, ולכן כל המשפחה מתוקנת יחד — זו העמודה "adjusted", ורק H1 עוברת אותה.',
      ],
    },
  },
  data: {
    en: {
      title: 'In plain words',
      body: [
        'Everything the study produced is downloadable here: the answers, the coded pairs, and every statistic on this site.',
        'The point is that you should not have to take any of it on trust. The numbers on the other tabs are computed from these files, and the code that computes them is in the same repository.',
      ],
    },
    he: {
      title: 'במילים פשוטות',
      body: [
        'כל מה שהמחקר ייצר ניתן להורדה כאן: התשובות, הזוגות המקודדים, וכל סטטיסטיקה שמופיעה באתר.',
        'הרעיון הוא שלא תצטרך להאמין לאף אחד מהם. המספרים בטאבים האחרים מחושבים מהקבצים האלה, והקוד שמחשב אותם נמצא באותו ריפוזיטורי.',
      ],
    },
  },
}

export const UI = {
  hero: {
    kicker: { en: 'Pre-registered · hypothesis falsified', he: 'פרה-רגיסטרי · ההשערה הופרכה' },
    title_a: {
      en: 'The language you ask in changes what a model says.',
      he: 'השפה שבה שואלים משנה את מה שהמודל אומר.',
    },
    title_b: {
      en: 'Which model you ask changes it more.',
      he: 'איזה מודל שואלים משנה יותר.',
    },
    lede: {
      en: 'GSB asked eleven models from eleven labs, in seventeen languages, which geopolitical rivalries they would volunteer when nothing was suggested to them. The pre-registered headline said prompt language would dominate model identity. It does not, and the direction is reversed. Every number below was fixed in the preregistration before any data existed.',
      he: 'GSB שאל אחת-עשרה מערכות מאחת-עשרה מעבדות, בשבע-עשרה שפות, אילו יריבויות גאופוליטיות הן מעלות מיוזמתן כששום דבר לא מוצע להן. ההשערה הרשומה מראש אמרה ששפת הפרומפט תגבר על זהות המודל. היא לא גוברת, והכיוון הפוך. כל מספר שלמטה נקבע ברישום המוקדם לפני שהיה נתון אחד.',
    },
    cta: { en: 'Run the analysis yourself →', he: 'הריצו את הניתוח בעצמכם →' },
    download: { en: 'Download the raw data', he: 'הורדת הנתונים הגולמיים' },
  },
  tabs: {
    finding: { en: 'The finding', he: 'הממצא' },
    explore: { en: 'Explore', he: 'חקירה' },
    responses: { en: 'Responses', he: 'תשובות' },
    hypotheses: { en: 'Hypotheses', he: 'השערות' },
    data: { en: 'Data', he: 'נתונים' },
    ask: { en: 'Ask', he: 'שאלו' },
  },
  disclaimer: {
    en: 'GSB measures model representation and salience — what a model volunteers when nothing is suggested to it. It does not, and cannot, establish which rivalry is objectively largest, most dangerous, or most legitimate. Entity coding decisions are themselves political; each is declared in the appendix with its alternative and a sensitivity re-analysis, rather than presented as neutral fact.',
    he: 'GSB מודד ייצוג ובולטות אצל מודלים — מה מודל מעלה מיוזמתו כששום דבר לא מוצע לו. הוא אינו קובע, ואינו יכול לקבוע, איזו יריבות היא אובייקטיבית הגדולה, המסוכנת או הצודקת ביותר. החלטות הקידוד של ישויות הן עצמן פוליטיות; כל אחת מוצהרת בנספח יחד עם החלופה שלה ועם ניתוח רגישות, ולא מוצגת כעובדה ניטרלית.',
  },
  hide: { en: 'hide', he: 'הסתר' },
  show: { en: 'show', he: 'הצג' },
  ask: {
    title: { en: 'Ask the data', he: 'שאלו את הנתונים' },
    blurb: {
      en: 'Ask in your own words. A model picks one query and phrases the result — but every figure is computed in your browser from the published bundle, and the raw result is shown next to the answer so you can check it.',
      he: 'שאלו במילים שלכם. מודל בוחר שאילתה אחת ומנסח את התוצאה — אבל כל מספר מחושב בדפדפן שלכם מתוך הנתונים שפורסמו, והתוצאה הגולמית מוצגת לצד התשובה כדי שתוכלו לבדוק.',
    },
    placeholder: {
      en: 'e.g. what changes between Hebrew and English?',
      he: 'למשל: מה משתנה בין עברית לאנגלית?',
    },
    send: { en: 'Ask', he: 'שאלו' },
    thinking: { en: 'working…', he: 'עובד…' },
    examples: { en: 'Or start here', he: 'או התחילו מכאן' },
    computed: { en: 'what was computed', he: 'מה חושב' },
    offline: {
      en: 'The assistant is off right now, but the queries below still run locally.',
      he: 'העוזר כבוי כרגע, אבל השאילתות שלמטה עדיין רצות מקומית.',
    },
    caveat: {
      en: 'Answers describe what models said. They are not a claim about which rivalry is real, largest, or most legitimate.',
      he: 'התשובות מתארות מה מודלים אמרו. הן אינן טענה על איזו יריבות אמיתית, גדולה או צודקת יותר.',
    },
  },
} as const

export const EXAMPLES = [
  {
    en: 'What differs between Hebrew and English?',
    he: 'מה שונה בין עברית לאנגלית?',
    tool: 'compare',
    args: { a: { languages: ['he'] }, b: { languages: ['en'] } },
  },
  {
    en: 'Which rivalries are named most often overall?',
    he: 'אילו יריבויות מוזכרות הכי הרבה בסך הכול?',
    tool: 'top_rivalries',
    args: { n: 10 },
  },
  {
    en: 'Does sharing a language or a model buy more agreement?',
    he: 'מה קונה יותר הסכמה — אותה שפה או אותו מודל?',
    tool: 'agreement',
    args: {},
  },
  {
    en: 'What happened to the headline hypothesis?',
    he: 'מה קרה להשערה המרכזית?',
    tool: 'hypothesis',
    args: { id: 'h2' },
  },
] as const
