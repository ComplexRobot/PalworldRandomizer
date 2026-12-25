# The user defaults with which WebKit corrects and replaces typed text. With one of them on, a letter typed into a page
# makes the web process wait for the system's spelling check, and until that ends it answers no accessibility call.
TEXT_CHECKS = ("WebAutomaticSpellingCorrectionEnabled", "WebAutomaticTextReplacementEnabled",
    "WebAutomaticQuoteSubstitutionEnabled", "WebAutomaticDashSubstitutionEnabled")

# The arguments that turn the text checks off for one start of the app. macOS reads user defaults from arguments.
TEXT_CHECKS_OFF = tuple(part for name in TEXT_CHECKS for part in (f"-{name}", "NO"))
