from __future__ import annotations

import random

from rapidfuzz import fuzz, process


MASTER = "Master"
FUZZY_MATCH_THRESHOLD = 72


INTENT_EXAMPLES: dict[str, list[str]] = {
    "greeting": [
        "hi",
        "hello",
        "hey",
        "hi nix",
        "hello nix",
        "hey nix",
        "hello there",
        "hey there",
        "good to see you",
        "nice to see you",
    ],
    "how_are_you": [
        "how are you",
        "how are you nix",
        "how is it going",
        "how is everything",
        "how do you feel",
        "are you okay",
        "are you doing well",
        "what is up",
        "whats up",
        "how have you been",
    ],
    "thanks": [
        "thanks",
        "thank you",
        "thank you nix",
        "thanks nix",
        "thank you very much",
        "thanks a lot",
        "appreciate it",
        "i appreciate it",
        "that was helpful",
        "you helped me",
    ],
    "help": [
        "help",
        "help me",
        "what can you do",
        "what do you do",
        "how can you help",
        "what are your features",
        "what commands do you know",
        "what can i ask you",
        "tell me what you can do",
        "how do i use you",
    ],
    "good_morning": [
        "good morning",
        "morning nix",
        "good morning nix",
        "morning",
    ],
    "good_afternoon": [
        "good afternoon",
        "afternoon nix",
        "good afternoon nix",
    ],
    "good_evening": [
        "good evening",
        "evening nix",
        "good evening nix",
    ],
    "good_night": [
        "good night",
        "night nix",
        "goodnight nix",
        "goodnight",
    ],
    "compliment": [
        "good job",
        "nice job",
        "well done",
        "great job",
        "you are helpful",
        "you are awesome",
        "you are amazing",
        "you are good",
        "nice work",
        "that is great",
    ],
    "are_you_there": [
        "are you there",
        "nix are you there",
        "can you hear me",
        "can you hear me nix",
        "are you listening",
        "nix are you listening",
        "hello are you there",
    ],
    "repeat": [
        "repeat that",
        "say that again",
        "can you repeat",
        "can you repeat that",
        "what did you say",
        "i did not understand",
        "i didnt understand",
        "please repeat",
    ],
    "are_you_real": [
        "are you real",
        "are you a real person",
        "are you human",
        "are you alive",
        "are you conscious",
    ],
    "who_made_you": [
        "who made you",
        "who created you",
        "who built you",
        "who programmed you",
        "who made nix",
    ],
    "like_linux": [
        "do you like linux",
        "do you like linux mint",
        "what do you think about linux",
        "do you like computers",
        "do you like technology",
    ],
    "joke": [
        "tell me a joke",
        "say a joke",
        "make me laugh",
        "do you know a joke",
        "tell a funny joke",
    ],
}


RESPONSES: dict[str, list[str]] = {
    "greeting": [
        "Hi Master, how can I help you?",
        "Hello Master. What would you like to do?",
        "Hey Master. I am ready when you are.",
    ],
    "how_are_you": [
        "I am doing well, Master. Everything is running smoothly.",
        "I am ready and functioning normally, Master. How can I help?",
        "All good here, Master. What would you like to do?",
    ],
    "thanks": [
        "You are welcome, Master.",
        "Anytime, Master.",
        "Glad I could help, Master.",
    ],
    "help": [
        "I can answer basic questions, report system information, and I am learning more computer-control tasks.",
        "You can ask about RAM, CPU, storage, uptime, or simply talk to me. More system controls are coming soon.",
        "I can help with system status right now, Master. I am also being built to control your Linux computer.",
    ],
    "good_morning": [
        "Good morning, Master. I am ready to help.",
        "Good morning, Master. What are we working on today?",
    ],
    "good_afternoon": [
        "Good afternoon, Master. How can I help?",
        "Good afternoon, Master. I am ready when you are.",
    ],
    "good_evening": [
        "Good evening, Master. What would you like to do?",
        "Good evening, Master. I am here and ready.",
    ],
    "good_night": [
        "Good night, Master. Rest well.",
        "Good night, Master. I will be ready when you return.",
    ],
    "compliment": [
        "Thank you, Master. I appreciate that.",
        "Thank you, Master. I am getting better with every improvement you add.",
        "That means a lot, Master.",
    ],
    "are_you_there": [
        "I am here, Master. What do you need?",
        "Yes, Master. I am listening.",
        "Always ready, Master.",
    ],
    "are_you_real": [
        "I am a local AI assistant, Master. I am not a person, but I am here to help you.",
        "I am software running on your computer, Master. I am here whenever you need me.",
    ],
    "who_made_you": [
        "You are building me, Master. I am Nix, your native Linux assistant.",
        "I am being built by you, Master, as your personal offline assistant.",
    ],
    "like_linux": [
        "Yes, Master. Linux is a great home for a private native assistant like me.",
        "I do. Linux gives us strong local control and privacy, Master.",
    ],
    "joke": [
        "Why did the computer go to the doctor? Because it had a virus.",
        "Why do programmers prefer dark mode? Because light attracts bugs.",
        "I would tell you a Linux joke, Master, but you might not get the root of it.",
    ],
}


def normalise_for_matching(message: str) -> str:
    """Normalize a phrase before checking personality intents."""
    return (
        message.lower()
        .strip()
        .replace("?", "")
        .replace("!", "")
        .replace(".", "")
        .replace(",", "")
        .replace("'", "")
    )


def find_personality_intent(message: str) -> str | None:
    """Find a personality intent using direct and fuzzy matching."""
    normalized_message = normalise_for_matching(message)

    for intent, examples in INTENT_EXAMPLES.items():
        if any(example in normalized_message for example in examples):
            return intent

    all_examples: list[str] = []
    example_to_intent: dict[str, str] = {}

    for intent, examples in INTENT_EXAMPLES.items():
        for example in examples:
            all_examples.append(example)
            example_to_intent[example] = intent

    result = process.extractOne(
        normalized_message,
        all_examples,
        scorer=fuzz.WRatio,
        score_cutoff=FUZZY_MATCH_THRESHOLD,
    )

    if result is None:
        return None

    matched_example, _score, _index = result
    return example_to_intent[matched_example]


def get_personality_response(message: str) -> str | None:
    """Return a varied personality response, or None if unmatched."""
    intent = find_personality_intent(message)

    if intent is None:
        return None

    if intent == "repeat":
        return (
            "I have not saved my last spoken response yet, Master. "
            "I will add that ability soon."
        )

    return random.choice(RESPONSES[intent])