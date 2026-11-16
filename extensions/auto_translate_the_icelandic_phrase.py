import sys
import os

def main():
    try:
        # The Icelandic phrase to translate
        icelandic_phrase = "að hætti hann"
        
        # Translation and explanation
        translation = "that he stopped" or "that he ceased"
        explanation = (
            "The Icelandic phrase 'að hætti hann' translates to 'that he stopped' or 'that he ceased' in English. "
            "Here's a breakdown:\n"
            "- 'að' is a conjunction meaning 'that' (used to introduce a subordinate clause).\n"
            "- 'hætti' is the past tense (preterite) of the verb 'hætta', which means 'to stop', 'to cease', or 'to quit'.\n"
            "- 'hann' means 'he'.\n\n"
            "So, the full phrase means 'that he stopped' or 'that he ceased', typically used in a subordinate clause. "
            "For example, in a sentence like 'Ég sá að hann hætti að lesa' (I saw that he stopped reading), "
            "'að hann hætti' would be the clause meaning 'that he stopped'."
        )
        
        # Print the result clearly
        print("=" * 60)
        print("TRANSLATION AND EXPLANATION")
        print("=" * 60)
        print(f"Icelandic phrase: '{icelandic_phrase}'")
        print(f"English translation: {translation}")
        print("-" * 60)
        print("EXPLANATION:")
        print(explanation)
        print("=" * 60)
        
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()