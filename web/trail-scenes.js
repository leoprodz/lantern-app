// Short, source-led scenes for the first Lantern trail.
// New copy stays simple. Source quotes keep the words of each edition.
const trailScenes = Object.freeze({
  coat: {
    art: "coat",
    title: "The Missing Boy",
    setup: "A boy is gone. His dad gets his coat back. There’s blood on it.",
    question: "What would you check first?",
    choices: [
      [
        "Whose blood is it?",
        "His dad knew the coat at once. But whose blood did he see?",
      ],
      [
        "Who sent the coat?",
        "Joseph's brothers sent the coat. His father thought a wild beast killed him.",
      ],
    ],
    truth: "It was goat blood.",
    insight: "The coat was real. The story his dad told himself was wrong.",
    ask: "When can a true clue fool you?",
    books: ["bible", "holmes"],
    sources: [
      {
        label: "Genesis 37:31",
        quote:
          "they took Joseph’s coat, and killed a kid of the goats, and dipped the coat in the blood",
        world: "bible",
        unit: "bible:gen:37:31",
      },
      {
        label: "Genesis 37:33",
        quote: "It is my son’s coat; an evil beast hath devoured him",
        world: "bible",
        unit: "bible:gen:37:33",
      },
    ],
  },

  dog: {
    art: "dog",
    title: "The Quiet Dog",
    setup: "A horse is gone. The dog did not wake the boys in the stable.",
    question: "What did the dog know?",
    choices: [
      [
        "Check the stable",
        "A horse was taken, but the dog did not bark enough to wake the boys.",
      ],
      [
        "Ask who the dog knows",
        "Holmes says the visitor was someone the dog knew well.",
      ],
    ],
    truth: "Holmes thinks the dog knew the guest.",
    insight:
      "A dad knew his son’s coat but guessed wrong about the blood. Holmes had to ask who the dog knew.",
    ask: "When can a true clue fool you?",
    books: ["holmes", "bible"],
    sources: [
      {
        label: "The Memoirs · ¶834.224",
        quote:
          "Obviously the midnight visitor was some one whom the dog knew well",
        world: "holmes",
        unit: "834.224",
      },
      {
        label: "Genesis 37:32",
        quote: "know now whether it be thy son’s coat or no",
        world: "bible",
        unit: "bible:gen:37:32",
      },
    ],
  },

  bird: {
    art: "bird",
    title: "The Blind Pelican",
    setup: "A blind pelican was fat and well fed. Darwin wrote about the case.",
    question: "Did anyone see who fed it?",
    choices: [
      [
        "Check the other birds",
        "One man saw crows feed blind crows. He did not say he saw them feed the pelican.",
      ],
      [
        "Try Frankenstein",
        "In Frankenstein, a guest watches two young people care for a blind man.",
      ],
    ],
    truth: "No one here saw who fed it.",
    insight:
      "Darwin had a clue about the pelican. For the crows, he had a witness.",
    ask: "What makes help feel real?",
    books: ["darwin", "shelley"],
    sources: [
      {
        label: "The Descent of Man · ¶2300.233",
        quote:
          "saw Indian crows feeding two or three of their companions which were blind",
        world: "darwin",
        unit: "2300.233",
      },
      {
        label: "Frankenstein · ¶84.343",
        quote: "The old man, whom I soon perceived to be blind",
        world: "shelley",
        unit: "84.343",
      },
    ],
  },

  ward: {
    art: "ward",
    title: "Thirteen Voices",
    setup: "Thirteen people said a sick man went to church each day.",
    question: "Could they all be wrong?",
    choices: [
      [
        "Trust the crowd",
        "They even agreed on the time. Seven in the morning.",
      ],
      [
        "Check the room",
        "Nightingale knew one thing that the crowd had missed.",
      ],
    ],
    truth: "He never left his bed.",
    insight: "Thirteen voices can make one mistake sound like proof.",
    ask: "What would you check before trusting a crowd?",
    books: ["nightingale", "holmes"],
    sources: [
      {
        label: "Notes on Nursing · ¶12439.629",
        quote:
          "who had never left his bed, went to a distant chapel every morning",
        world: "nightingale",
        unit: "12439.629",
      },
      {
        label: "The Memoirs · ¶834.224",
        quote: "one true inference invariably suggests others",
        world: "holmes",
        unit: "834.224",
      },
    ],
  },
});
